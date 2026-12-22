package br.noctis;

import java.util.ArrayDeque;
import java.util.Deque;
import net.minecraft.core.BlockPos;
import net.minecraft.resources.Identifier;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.levelgen.structure.templatesystem.StructurePlaceSettings;
import net.neoforged.neoforge.common.NeoForge;
import net.neoforged.neoforge.event.server.ServerStartedEvent;
import net.neoforged.neoforge.event.server.ServerStoppedEvent;
import net.neoforged.neoforge.event.tick.ServerTickEvent;

/**
 * Places the Hall of Oaths from its templates (one per 16 x 16 column). The work is spread over server ticks, a few templates
 * within a time budget each, starting when the server starts so that the Hall stands long before anyone can reach it; a visitor who is quicker
 * than that has the rest placed at once ({@link #finish}). A lodestone deep under the crossing marks the Hall as built.
 */
final class HallBuilder {
  private HallBuilder() {}

  private static final BlockPos SEAL = new BlockPos(0, Hall.FLOOR - 3, 0);
  private static final Deque<HallPlan.Piece> QUEUE = new ArrayDeque<>();
  private static ServerLevel level;
  /** A tick takes templates until this much time has gone into them. */
  private static final long BUDGET = 15_000_000;
  /** Time spent placing, in nanoseconds: the worst single tick and the sum, for the log. */
  private static long worst, total;

  static void init() {
    var bus = NeoForge.EVENT_BUS;
    bus.addListener((ServerStartedEvent e) -> {
      var hall = e.getServer().getLevel(Hall.KEY);
      if (hall != null) start(hall);
    });
    bus.addListener((ServerStoppedEvent e) -> {
      QUEUE.clear();
      level = null;
    });
    bus.addListener(ServerTickEvent.Post.class, Perf.w("HallBuilder.tick", (ServerTickEvent.Post e) -> {
      if (level != null) step();
    }));
  }

  static boolean built(ServerLevel l) {
    return l.getBlockState(SEAL).is(Blocks.LODESTONE);
  }

  /** Queues the whole Hall, unless it stands already or is being placed. */
  private static void start(ServerLevel l) {
    if (level == l || built(l)) return;
    QUEUE.clear();
    QUEUE.addAll(HallPlan.get(l.getServer()).pieces());
    level = l;
    worst = total = 0;
  }

  private static void step() {
    long t = System.nanoTime(), spent = 0;
    while (!QUEUE.isEmpty() && spent < BUDGET) {
      place(level, QUEUE.poll());
      spent = System.nanoTime() - t;
    }
    total += spent;
    worst = Math.max(worst, spent);
    if (QUEUE.isEmpty()) {
      level.setBlock(SEAL, Blocks.LODESTONE.defaultBlockState(), Block.UPDATE_CLIENTS);
      HallLife.books(level);
      System.out.printf("NOCTIS HALL built: %d templates, %d ms of placing, worst tick %d ms%n", HallPlan.get(level.getServer()).pieces().size(), total / 1_000_000, worst / 1_000_000);
      level = null;
    }
  }

  private static void place(ServerLevel l, HallPlan.Piece piece) {
    var id = Identifier.fromNamespaceAndPath("noctis", "hall/" + piece.id());
    var template = l.getStructureManager().get(id).orElseThrow(() -> new IllegalStateException("Missing template " + id));
    // shapes are written by the generator: no neighbour updates, so nothing at a template's edge is judged before its neighbour is there
    template.placeInWorld(l, piece.at(), piece.at(), new StructurePlaceSettings().setKnownShape(true), l.getRandom(), Block.UPDATE_CLIENTS | Block.UPDATE_KNOWN_SHAPE);
  }

  /** Makes sure the whole Hall stands now. Costs nothing once it does. */
  static void finish(ServerLevel l) {
    if (built(l)) return;
    start(l);
    while (level != null) step();
  }
}
