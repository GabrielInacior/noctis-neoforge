package br.noctis;

import static br.noctis.Noctis.*;

import net.minecraft.client.CameraType;
import net.minecraft.client.Minecraft;
import net.minecraft.world.entity.EntitySpawnReason;
import net.minecraft.world.entity.EntityType;

/**
 * Casts the fifteen innate powers and a handful of arts through the same server paths as the keys and photographs each at its
 * peak, with and without something to aim at. -PnoctisShowcase=spells. One "NOCTIS SPELL" line per shot.
 */
final class SpellShowcase {
  private static final int FIRST = 90, STEP = 64;

  /** pact, slot, frame (ticks after the cast), targets. */
  private static final int[][] POWERS = {
    {1, 0, -1, 1},
    {1, 0, 4, 1}, {1, 1, 3, 1}, {1, 2, 9, 1}, {1, 3, 5, 1}, {1, 4, 17, 1},
    {2, 0, 5, 1}, {2, 1, 24, 1}, {2, 2, 5, 1}, {2, 3, 5, 0}, {2, 4, 13, 1},
    {3, 0, 11, 1}, {3, 1, 3, 0}, {3, 2, 6, 1}, {3, 3, 12, 1}, {3, 4, 19, 1},
    // the same casts with nothing in sight
    {1, 0, 4, 0}, {1, 2, 9, 0}, {1, 4, 17, 0}, {2, 1, 24, 0}, {2, 4, 13, 0}, {3, 0, 11, 0}, {3, 4, 19, 0}
  };
  /** line, id, targets, label, then the frames (ticks after the cast) to photograph: three candidates, the best is picked by eye. */
  private static final String[][] ARTS = {
    {"2", "blood_bolt", "1", "Blood Bolt", "4", "6", "9"}, {"2", "crimson_chain", "1", "Crimson Chain", "4", "7", "11"},
    {"4", "icicle_lance", "1", "Icicle Lance", "3", "6", "10"}, {"10", "chain_lightning", "1", "Chain Lightning", "3", "6", "10"},
    {"2", "hex_of_frailty", "1", "Hex of Frailty", "4", "8", "14"}, {"2", "moon_eclipse", "1", "Moon Eclipse", "4", "8", "14"},
    {"8", "judgment", "1", "Judgment", "8", "14", "20"}, {"9", "deadeye", "1", "Deadeye", "3", "6", "10"},
    {"7", "earthquake", "1", "Earthquake", "4", "8", "14"}, {"5", "stormcaller", "1", "Stormcaller", "4", "8", "14"},
    {"5", "maul", "1", "Maul", "3", "6", "10"}, {"9", "caltrops", "1", "Caltrops", "6", "20", "40"}
  };
  /** NOCTIS_SPELLS=arts skips the fifteen powers (they are photographed by a plain run). */
  private static final boolean ARTS_ONLY = "arts".equals(System.getenv("NOCTIS_SPELLS"));

  private static void stage(net.minecraft.server.level.ServerPlayer p, int pact, int line, boolean targets) {
    var l = p.level();
    put(p, "path", pact);
    put(p, "line", line + 1);
    put(p, "blevel", 100);
    put(p, "wins", 7);
    put(p, "trials", 1);
    put(p, "tree", 0xFFFFF);
    put(p, "power", 4000);
    for (int i = 0; i < 5; i++) data(p).remove("cast" + i);
    data(p).remove("lock");
    p.removeAllEffects();
    p.addEffect(new net.minecraft.world.effect.MobEffectInstance(net.minecraft.world.effect.MobEffects.NIGHT_VISION, 600, 0, false, false));
    p.setHealth(p.getMaxHealth());
    p.teleportTo(l, .5, -60, .5, java.util.Set.of(), 200, 14, true);
    l.getEntitiesOfClass(net.minecraft.world.entity.LivingEntity.class, p.getBoundingBox().inflate(60), e -> e != p).forEach(e -> e.discard());
    l.getEntitiesOfClass(Fx.Prop.class, p.getBoundingBox().inflate(80)).forEach(e -> e.discard());
    SpellKit.clear();
    if (!targets) return;
    var look = p.getLookAngle();
    var side = new net.minecraft.world.phys.Vec3(-look.z, 0, look.x).normalize();
    double[][] spots = {{4.5, 0}, {6.5, 2}, {6.5, -2}, {9, 0}};
    for (var s : spots) {
      var h = EntityType.HUSK.create(l, EntitySpawnReason.TRIGGERED);
      if (h == null) continue;
      h.snapTo(p.getX() + look.x * s[0] * 1 + side.x * s[1], p.getY(), p.getZ() + look.z * s[0] + side.z * s[1], p.getYRot() + 180, 0);
      h.setNoAi(true);
      h.setPersistenceRequired();
      l.addFreshEntity(h);
    }
  }

  static void tick(Minecraft mc, int time) {
    mc.options.hideGui = true;
    Showcase.setup(mc, time);
    // night, lit by the spells themselves
    if (time == 50) Showcase.run(mc, p -> p.level().getServer().getCommands().performPrefixedCommand(p.level().getServer().createCommandSourceStack(), "time set 14500"));
    if (time == 40) Showcase.run(mc, p -> p.level().getServer().getCommands().performPrefixedCommand(p.level().getServer().createCommandSourceStack(), "difficulty easy"));
    if (time < FIRST) return;
    int powers = ARTS_ONLY ? 0 : POWERS.length;
    int k = (time - FIRST) / STEP, t = (time - FIRST) % STEP;
    int total = powers + ARTS.length;
    if (k >= total) {
      mc.stop();
      return;
    }
    if (t == 0) mc.options.setCameraType(CameraType.THIRD_PERSON_BACK);
    // arts are photographed zoomed (narrow field of view) so a bolt, a beam or a chain fills the frame; the pact powers keep the wide view
    if (t == 0) mc.options.fov().set(k < powers ? 70 : 58);
    if (k < powers) {
      var c = POWERS[k];
      String id = "p" + c[0] + "s" + c[1] + (c[3] == 0 ? "_none" : "");
      if (t == 0)
        Showcase.run(mc, p -> {
          stage(p, c[0], Bloodline.linesOf(c[0])[0], c[3] == 1);
          Powers.cast(p, c[1]);
        });
      if (c[2] >= 0 && t == c[2]) {
        System.out.println("NOCTIS SPELL " + id + " frame " + c[2]);
        Showcase.shot(mc, "spells_" + id);
      }
      return;
    }
    var a = ARTS[k - powers];
    int line = Integer.parseInt(a[0]);
    if (t == 0)
      Showcase.run(mc, p -> {
        stage(p, Bloodline.pact(line), line, a[2].equals("1"));
        var spell = Spellcraft.of(a[1]);
        if (spell != null) Spellcraft.cast(p, spell, null);
        else Arts.cast(p, Arts.ALL.get(Arts.index(a[1])));
      });
    // swing the camera a quarter turn once the spell has left, so what flew away from us is seen from the side
    if (t == 2) Showcase.run(mc, p -> p.teleportTo(p.level(), p.getX(), p.getY(), p.getZ(), java.util.Set.of(), 262, 12, true));
    for (int i = 4; i < a.length; i++)
      if (t == Integer.parseInt(a[i])) {
        System.out.println("NOCTIS SPELL art_" + a[1] + " frame " + a[i]);
        Showcase.shot(mc, "spells_art_" + a[1] + "_f" + a[i]);
      }
  }
}
