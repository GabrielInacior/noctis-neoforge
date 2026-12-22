package br.noctis;

import java.util.ArrayList;
import java.util.List;
import net.minecraft.core.registries.Registries;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.world.level.levelgen.structure.TerrainAdjustment;

/**
 * Structures that sit on the ground (docs/GENERATION.md, {@link Grounded}): the survey refuses cliffs, coasts and pits, accepts flat and
 * gently sloped ground and places the floor at the median of the ground; and no surface structure of the mod still asks the terrain to
 * rise under it (the beard that hung slabs of dirt in the air). tools/grounding.py --check makes the second check from the JSON.
 */
final class GroundedTest {
  private GroundedTest() {}

  /** Structures that keep a beard on purpose: placed at an absolute height (Nether, End, floating) or on the ocean floor, never on a hill. */
  static final java.util.Set<String> KEPT = java.util.Set.of("basalt_prison", "blood_citadel", "bone_basilica", "cinder_forge", "hunters_last_stand", "nyx_sanctum", "sunken_cathedral", "vesper_blood_shrine", "vharn_citadel", "void_observatory");

  static final Grounded.Rules RULES = new Grounded.Rules(5, 14, 12, 60, 6, 40, 0.5f, "minecraft:stone_bricks", false, false, 0, false, java.util.List.of());

  static void run(GameTestHelper test) {
    List<int[]> site = List.of(new int[] {0, 0, 127, 127, 64});
    int floor0 = 64 + RULES.layer() - 1;
    int sea = 63;

    var flat = Grounded.survey(site, floor0, RULES, (x, z) -> 90, sea);
    test.assertTrue(flat.ok() && flat.shift() == 90 - 1 - floor0 && flat.fillP90() == 0 && flat.cutP90() == 0, "Flat ground: accepted, floor on the ground (" + flat + ")");

    var gentle = Grounded.survey(site, floor0, RULES, (x, z) -> 90 + (x >> 4), sea);
    test.assertTrue(gentle.ok(), "A slope of 1 in 16 is accepted (" + gentle + ")");
    test.assertTrue(gentle.floorY() >= 90 && gentle.floorY() <= 98, "The floor is at the median of the ground (" + gentle + ")");

    var cliff = Grounded.survey(site, floor0, RULES, (x, z) -> x < 64 ? 120 : 70, sea);
    test.assertTrue(!cliff.ok(), "A 50 block cliff under the footprint is refused (" + cliff + ")");

    var coast = Grounded.survey(site, floor0, RULES, (x, z) -> x < 40 ? 70 : 30, sea);
    test.assertTrue(!coast.ok(), "A coast with most of the footprint under deep water is refused (" + coast + ")");
    var beach = Grounded.survey(site, floor0, RULES, (x, z) -> x < 90 ? 66 : 58, sea);
    test.assertTrue(beach.ok(), "A shore with a quarter of the footprint in shallow water is accepted, the fill carries it (" + beach + ")");

    var pit = Grounded.survey(site, floor0, RULES, (x, z) -> (x > 25 && x < 105 && z > 25 && z < 105) ? 60 : 90, sea);
    test.assertTrue(!pit.ok(), "A pit under a third of the footprint is refused (" + pit + ")");

    var gorge = Grounded.survey(site, floor0, RULES, (x, z) -> x > 112 && z > 112 ? 40 : 90, sea);
    test.assertTrue(!gorge.ok(), "A corner over a gorge is refused even when nine tenths are flat (" + gorge + ")");

    var reg = test.getLevel().registryAccess().lookupOrThrow(Registries.STRUCTURE);
    int grounded = 0;
    List<String> bad = new ArrayList<>();
    for (var e : reg.entrySet()) {
      var id = e.getKey().identifier();
      if (!id.getNamespace().equals("noctis")) continue;
      var s = e.getValue();
      if (s instanceof Grounded g) {
        grounded++;
        if (!g.rules.anchor() && s.terrainAdaptation() != TerrainAdjustment.NONE) bad.add(id + " is grounded and still beards the terrain");
        if (g.rules.layer() < 0 || g.rules.maxFill() <= 0) bad.add(id + " has no usable ground rules");
      } else if (!KEPT.contains(id.getPath()) && s.terrainAdaptation() != TerrainAdjustment.NONE) {
        bad.add(id + " stands on the surface with a " + s.terrainAdaptation() + " beard and no grounding");
      }
    }
    test.assertTrue(grounded >= 40, "At least 40 grounded structures are registered (" + grounded + ")");
    test.assertTrue(bad.isEmpty(), "Surface structures are grounded: " + bad);
  }
}
