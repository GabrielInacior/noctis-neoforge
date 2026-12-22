package br.noctis;

import java.util.ArrayDeque;
import java.util.HashSet;
import net.minecraft.core.BlockPos;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.resources.Identifier;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.level.block.entity.LecternBlockEntity;

/** The cathedral of the Compact as it was placed: every altar walkable from the door, every plan entry real (docs/HALL.md). */
final class HallTest {
  private HallTest() {}

  /** May a body pass through this cell? */
  private static boolean open(ServerLevel l, BlockPos p) {
    var s = l.getBlockState(p);
    var shape = s.getCollisionShape(l, p);
    return s.getFluidState().isEmpty() && (shape.isEmpty() || shape.max(net.minecraft.core.Direction.Axis.Y) <= .2) || s.getBlock() instanceof net.minecraft.world.level.block.DoorBlock;
  }

  private static boolean stand(ServerLevel l, BlockPos p) {
    var here = l.getBlockState(p).getCollisionShape(l, p);
    if (!here.isEmpty() && here.max(net.minecraft.core.Direction.Axis.Y) <= .6) return open(l, p.above()) && open(l, p.above(2));
    var below = l.getBlockState(p.below()).getCollisionShape(l, p.below());
    return open(l, p) && open(l, p.above()) && !below.isEmpty() && below.max(net.minecraft.core.Direction.Axis.Y) >= .8 && below.max(net.minecraft.core.Direction.Axis.Y) <= 1.0;
  }

  static HashSet<BlockPos> walk(ServerLevel l, BlockPos from) {
    var seen = new HashSet<BlockPos>();
    var queue = new ArrayDeque<BlockPos>();
    seen.add(from);
    queue.add(from);
    while (!queue.isEmpty() && seen.size() < 80000) {
      var at = queue.poll();
      for (var d : net.minecraft.core.Direction.Plane.HORIZONTAL)
        for (int dy = 1; dy >= -2; dy--) {
          var next = at.relative(d).above(dy);
          if (seen.contains(next) || !stand(l, next)) continue;
          if (dy == 1 && !open(l, at.above(2)) && l.getBlockState(at).getCollisionShape(l, at).isEmpty()) continue;
          seen.add(next);
          queue.add(next);
        }
    }
    return seen;
  }

  static void check(GameTestHelper test, ServerLevel hall) {
    var plan = HallPlan.get(hall.getServer());
    test.assertTrue(HallBuilder.built(hall), "The Hall is marked as built");
    test.assertTrue(plan.domains().size() == Bloodline.LINES.length, "Every bloodline has a domain");
    var reached = walk(hall, plan.spawn());
    var rigs = new HashSet<String>();
    for (var d : plan.domains().values()) {
      var line = Bloodline.LINES[d.line()].id();
      test.assertTrue(Hall.lineOfAltar(BuiltInRegistries.BLOCK.getKey(hall.getBlockState(d.altar()).getBlock()).getPath()) == d.line(), "Altar of " + line + " stands where the plan says");
      var front = d.altar().offset(d.front().getX(), 0, d.front().getZ());
      test.assertTrue(reached.contains(front) || reached.contains(front.below()), "Altar of " + line + " can be walked to from the door");
      for (var list : java.util.List.of(d.emitters(), d.sounds(), d.approach(), d.swear()))
        for (var e : list) {
          if (!e.particle().isEmpty()) {
            var spec = e.particle().startsWith("orbit:") ? e.particle().substring(6, e.particle().lastIndexOf(':')) : e.particle();
            test.assertTrue(HallLife.particle(spec) != null, line + ": particle " + spec);
          }
          if (!e.sound().isEmpty()) test.assertTrue(BuiltInRegistries.SOUND_EVENT.containsKey(Identifier.parse(e.sound())), line + ": sound " + e.sound());
        }
      test.assertTrue(!d.emitters().isEmpty() && !d.sounds().isEmpty() && !d.residents().isEmpty() && !d.approach().isEmpty() && !d.swear().isEmpty(), line + " is alive");
      for (var r : d.residents()) rigs.add(r.rig());
    }
    // the organ: each altar stands in its own pact's music, the door and the seal in the great piece, the arenas in none
    for (var d : plan.domains().values())
      test.assertTrue(Hall.musicAt(d.altar().getX(), d.altar().getY(), d.altar().getZ(), 0) == Bloodline.pact(d.line()), "The altar of " + Bloodline.LINES[d.line()].id() + " hears its wing");
    test.assertTrue(Hall.musicAt(plan.spawn().getX(), plan.spawn().getY(), plan.spawn().getZ(), 0) == 0 && Hall.musicAt(0, Hall.FLOOR + 1, 0, 2) == 0, "The arrival and the rotunda hear the great piece");
    test.assertTrue(Hall.musicAt(SeatArena.BASE_X, 0, 0, 0) == -1 && Hall.musicAt(Vault.BASE_X, 0, 0, 0) == -1, "The Seats and the Vault have no organ");
    for (String id : new String[] {"music.hall", "music.hall_hush", "music.hall_vampire", "music.hall_wolf", "music.hall_hunter", "hall.organ_swell", "hall.organ_arrival"}) {
      var path = "/assets/noctis/sounds/organ/" + id.substring(id.indexOf('.') + 1).replace("organ_", "") + ".ogg";
      test.assertTrue(Sounds.ALL.containsKey(id) && HallTest.class.getResource(path) != null, "Organ sound " + id);
    }
    for (var rig : rigs) test.assertTrue(HallTest.class.getResource("/assets/noctis/rigs/" + rig + ".json") != null, "Rig " + rig);
    HallLife.books(hall);
    for (var l : plan.lecterns()) test.assertTrue(hall.getBlockEntity(l.pos()) instanceof LecternBlockEntity be && be.hasBook(), "Lectern " + l.book() + " holds its book");
    test.assertTrue(hall.getBlockState(plan.returnStone()).is(Decor.base("hall_return_stone")), "Exit intact");
    test.assertTrue(hall.getBlockState(new net.minecraft.core.BlockPos(0, Hall.FLOOR + 13, 27)).is(Flora.block("hall_organ_pipe")), "The organ stands over the door");
  }
}
