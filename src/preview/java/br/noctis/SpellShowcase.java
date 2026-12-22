package br.noctis;

import static br.noctis.Noctis.*;

import java.util.ArrayList;
import java.util.List;
import net.minecraft.client.CameraType;
import net.minecraft.client.Minecraft;
import net.minecraft.world.entity.EntitySpawnReason;
import net.minecraft.world.entity.EntityType;

/**
 * Casts the fifteen innate powers, the pact arts and the bloodline arts through the same server paths as the keys and photographs each
 * one: a still at its peak, or a sequence of frames at fixed ticks after the cast (stills cannot show a trail). -PnoctisShowcase=spells.
 * One "NOCTIS SPELL" line per shot, files showcase_spells_<id>_f<tick>.png.
 *
 * <p>Environment: NOCTIS_SPELLS is a comma list of groups, default "powers": powers (the fifteen), pact (the pact arts and forms), arts (a curated
 * dozen of bloodline arts), blood (all of the bloodline arts, two frames each). NOCTIS_ONLY keeps the shots whose id contains one of its
 * comma-separated words. NOCTIS_SEQ=0 takes one frame a shot (the peak) instead of the sequence. tools/spell_sheet.py --strip builds the strips.
 */
final class SpellShowcase {
  private static final int FIRST = 90;
  /** The frames of a sequence: ticks after the cast. Close together at the start where a bolt or a rush happens. */
  private static final int[] SEQ = {2, 4, 7, 11, 16, 24};
  private static final boolean SEQUENCE = !"0".equals(System.getenv("NOCTIS_SEQ"));

  /** One thing to cast: kind 0 is an innate power (pact, slot), 1 a bloodline art, 2 a pact art, by id (line, -1 for the pact's first line). {@code eye}: seen from the caster's eyes (what a player sees of a bolt, a beam or a dash); the rest from behind. */
  private record Shot(String id, int kind, int pact, int slot, String art, int line, boolean targets, int[] frames, int fov, boolean eye) {
    int step() {
      int last = 0;
      for (int f : frames) last = Math.max(last, f);
      return last + 36;
    }
  }

  /** pact, slot, still frame, targets: the old stills of the powers (the peak of each). */
  private static final int[][] POWERS = {
    {1, 0, 4, 1}, {1, 1, 3, 1}, {1, 2, 9, 1}, {1, 3, 5, 1}, {1, 4, 17, 1},
    {2, 0, 5, 1}, {2, 1, 24, 1}, {2, 2, 5, 1}, {2, 3, 5, 0}, {2, 4, 13, 1},
    {3, 0, 11, 1}, {3, 1, 3, 0}, {3, 2, 6, 1}, {3, 3, 12, 1}, {3, 4, 19, 1}
  };
  /** line, id, label, still frames: a curated dozen of bloodline arts. */
  private static final String[][] ARTS = {
    {"2", "blood_bolt", "4"}, {"2", "crimson_chain", "7"}, {"4", "icicle_lance", "6"}, {"10", "chain_lightning", "6"},
    {"2", "hex_of_frailty", "8"}, {"2", "moon_eclipse", "8"}, {"8", "judgment", "14"}, {"9", "deadeye", "6"},
    {"7", "earthquake", "8"}, {"5", "stormcaller", "8"}, {"5", "maul", "6"}, {"9", "caltrops", "20"}
  };

  /** Powers seen from the eyes: the ones that fire or rush forward. */
  private static final java.util.Set<String> EYE_POWERS = java.util.Set.of("p1s0", "p1s1", "p2s0", "p2s1", "p3s0", "p3s1", "p3s4");

  /** An attack or control art that goes where the caster looks is photographed from the caster's eyes; self-centred ones (forms, shields, rings) from behind. */
  private static boolean aimed(Arts.Art a) {
    return a.kind() == Arts.Kind.ATTACK || a.kind() == Arts.Kind.CONTROL;
  }

  /** The art of an id and a line (-1: the pact art: a few ids, like maul and stormcaller, exist twice). */
  private static Arts.Art find(String id, int line) {
    for (var a : Arts.ALL) if (a.id().equals(id) && a.line() == line) return a;
    if (line >= 0) return find(id, -1); // an art of the pact (maul, stormcaller) photographed under a bloodline name
    throw new IllegalStateException("no art " + id + " of line " + line);
  }

  private static List<Shot> shots;

  private static List<Shot> shots() {
    if (shots != null) return shots;
    var groups = java.util.Set.of(System.getenv().getOrDefault("NOCTIS_SPELLS", "powers").split(","));
    var only = System.getenv("NOCTIS_ONLY");
    var out = new ArrayList<Shot>();
    if (groups.contains("powers"))
      for (var c : POWERS)
        out.add(new Shot("p" + c[0] + "s" + c[1], 0, c[0], c[1], null, -1, c[3] == 1, SEQUENCE ? SEQ : new int[] {c[2]}, 70, EYE_POWERS.contains("p" + c[0] + "s" + c[1])));
    if (groups.contains("pact"))
      for (var a : Arts.ALL)
        if (a.line() < 0) out.add(new Shot("pact_" + a.id(), 2, a.pact(), 0, a.id(), Bloodline.linesOf(a.pact())[0], true, SEQUENCE ? SEQ : new int[] {7}, 60, aimed(a)));
    if (groups.contains("arts"))
      for (var a : ARTS) out.add(new Shot("art_" + a[1], 1, Bloodline.pact(Integer.parseInt(a[0])), 0, a[1], Integer.parseInt(a[0]), true, SEQUENCE ? SEQ : new int[] {Integer.parseInt(a[2])}, 60, aimed(find(a[1], Integer.parseInt(a[0])))));
    if (groups.contains("blood"))
      for (var a : Arts.ALL)
        if (a.line() >= 0) out.add(new Shot("art_" + a.id(), 1, a.pact(), 0, a.id(), a.line(), true, new int[] {4, 10}, 60, aimed(a)));
    if (only != null && !only.isBlank()) {
      var words = only.split(",");
      out.removeIf(s -> java.util.Arrays.stream(words).noneMatch(w -> s.id().contains(w.trim())));
    }
    return shots = out;
  }

  static void stage(net.minecraft.server.level.ServerPlayer p, int pact, int line, boolean targets, boolean eye) {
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
    p.teleportTo(l, .5, -60, .5, java.util.Set.of(), 200, eye ? 8 : 14, true);
    l.getEntitiesOfClass(net.minecraft.world.entity.LivingEntity.class, p.getBoundingBox().inflate(60), e -> e != p).forEach(e -> e.discard());
    l.getEntitiesOfClass(Fx.Prop.class, p.getBoundingBox().inflate(80)).forEach(e -> e.discard());
    SpellKit.clear();
    if (!targets) return;
    var look = p.getLookAngle();
    var side = new net.minecraft.world.phys.Vec3(-look.z, 0, look.x).normalize();
    double[][] spots = eye ? new double[][] {{5, 0}, {7.5, 2.2}, {7.5, -2.2}, {10, 0}} : new double[][] {{5.5, 0}, {8, 2.2}, {8, -2.2}, {11, 0}};
    for (var s : spots) {
      var h = EntityType.HUSK.create(l, EntitySpawnReason.TRIGGERED);
      if (h == null) continue;
      h.snapTo(p.getX() + look.x * s[0] + side.x * s[1], p.getY(), p.getZ() + look.z * s[0] + side.z * s[1], p.getYRot() + 180, 0);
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
    var list = shots();
    // the shots have different lengths: find the one this tick belongs to
    int start = FIRST, k = 0;
    while (k < list.size() && time >= start + list.get(k).step()) start += list.get(k++).step();
    if (k >= list.size()) {
      mc.stop();
      return;
    }
    var s = list.get(k);
    int t = time - start;
    if (t == 0) {
      mc.options.setCameraType(CameraType.THIRD_PERSON_BACK);
      mc.options.fov().set(s.fov());
      Showcase.run(mc, p -> {
        stage(p, s.pact(), s.kind() == 0 ? Bloodline.linesOf(s.pact())[0] : s.line(), s.targets(), s.eye());
        if (s.kind() == 0) Powers.cast(p, s.slot());
        else {
          var spell = s.kind() == 1 ? Spellcraft.of(s.art()) : null;
          if (spell != null) Spellcraft.cast(p, spell, null);
          else Arts.cast(p, find(s.art(), s.kind() == 2 ? -1 : s.line()));
        }
      });
    }
    // a beam or a bolt seen along its own axis is a dot: once it has left, the camera swings a quarter turn so it is seen from the side
    if (s.eye() && t == 2) Showcase.run(mc, p -> p.teleportTo(p.level(), p.getX(), p.getY(), p.getZ(), java.util.Set.of(), 262, 10, true));
    for (int f : s.frames())
      if (t == f) {
        System.out.println("NOCTIS SPELL " + s.id() + " frame " + f);
        Showcase.shot(mc, "spells_" + s.id() + "_f" + f);
      }
  }
}
