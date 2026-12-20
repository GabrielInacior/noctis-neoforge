package br.noctis;

import net.minecraft.client.Minecraft;
import net.minecraft.core.BlockPos;
import net.minecraft.core.registries.Registries;
import net.minecraft.resources.Identifier;
import net.minecraft.resources.ResourceKey;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.level.GameType;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.levelgen.Heightmap;

/**
 * Preview scene {@code lairs} (never shipped): places each of the six {@link LodgeSeats} structures by the operator command in a natural world
 * (-PnoctisNatural -PnoctisNormal), finds a cell inside its box, runs the marker placement, and prints where the marker went against the
 * anchor block, the floor and the two cells above it ("NOCTIS LAIR ..."), then shoots the marker from three blocks away:
 * run/screenshots/showcase_lair_&lt;structure&gt;.png.
 */
final class LairShowcase {
  private LairShowcase() {}

  private static final int SLOT = 260;

  static void tick(Minecraft mc, int time) {
    mc.options.hideGui = true;
    var sites = LodgeSeats.SITES;
    for (int i = 0; i < sites.length; i++) {
      int start = 40 + i * SLOT, k = i;
      if (time == start) Showcase.run(mc, p -> place(p, sites[k], k));
      if (time == start + 140) Showcase.run(mc, p -> look(p, sites[k]));
      if (time == start + 200) Showcase.shot(mc, "lair_" + sites[k].structure());
    }
    if (time == 40 + sites.length * SLOT + 20) mc.stop();
  }

  private static ServerLevel levelOf(net.minecraft.server.level.ServerPlayer p, LodgeSeats.Site s) {
    return p.level().getServer().getLevel(s.limiar() ? Noctis.REALM : Level.OVERWORLD);
  }

  private static void place(net.minecraft.server.level.ServerPlayer p, LodgeSeats.Site site, int k) {
    var l = levelOf(p, site);
    p.setGameMode(GameType.SPECTATOR);
    var reg0 = l.registryAccess().lookupOrThrow(Registries.STRUCTURE);
    var holder = reg0.get(ResourceKey.create(Registries.STRUCTURE, Identifier.fromNamespaceAndPath("noctis", site.structure())));
    if (holder.isEmpty()) {
      System.out.println("NOCTIS LAIR " + site.structure() + " has no structure registered");
      return;
    }
    var found = l.getChunkSource().getGenerator().findNearestMapStructure(l, net.minecraft.core.HolderSet.direct(holder.get()), new BlockPos(k * 2500, 80, 0), 150, false);
    if (found == null) {
      System.out.println("NOCTIS LAIR " + site.structure() + " not found by natural generation within 150 chunks of " + (k * 2500) + ",0");
      return;
    }
    int x = found.getFirst().getX(), z = found.getFirst().getZ();
    System.out.println("NOCTIS LAIR " + site.structure() + " natural start near " + x + "," + z);
    for (int dx = -4; dx <= 4; dx++) for (int dz = -4; dz <= 4; dz++) l.setChunkForced((x >> 4) + dx, (z >> 4) + dz, true);
    for (int dx = -4; dx <= 4; dx++) for (int dz = -4; dz <= 4; dz++) l.getChunk((x >> 4) + dx, (z >> 4) + dz);
    int gy = l.getHeight(Heightmap.Types.WORLD_SURFACE, x, z);
    var reg = l.registryAccess().lookupOrThrow(Registries.STRUCTURE);
    var want = Identifier.fromNamespaceAndPath("noctis", site.structure());
    net.minecraft.world.level.levelgen.structure.StructureStart start = null;
    BlockPos inside = null;
    for (int dx = -4; dx <= 4 && start == null; dx++)
      for (int dz = -4; dz <= 4 && start == null; dz++) {
        var chunk = l.getChunk((x >> 4) + dx, (z >> 4) + dz);
        for (var e : chunk.getAllStarts().entrySet()) {
          if (e.getValue().isValid() && want.equals(reg.getKey(e.getKey()))) {
            start = e.getValue();
            inside = start.getBoundingBox().getCenter();
          }
        }
      }
    if (start == null) {
      System.out.println("NOCTIS LAIR " + site.structure() + " NOT PLACED at " + x + " " + gy + " " + z + " (surface " + gy + ")");
      return;
    }
    var box = start.getBoundingBox();
    var cell = LodgeSeats.place(l, box, site);
    var anchor = LodgeSeats.anchor(l, box, net.minecraft.core.registries.BuiltInRegistries.BLOCK.getValue(Identifier.parse(site.anchor())));
    System.out.println("NOCTIS LAIR " + site.structure() + " dim=" + l.dimension().identifier() + " surface=" + gy + " box=" + box.minX() + "," + box.minY() + "," + box.minZ() + ".." + box.maxX() + "," + box.maxY() + "," + box.maxZ()
        + " anchor=" + anchor + " marker=" + cell + (cell == null ? "" : " floor=" + l.getBlockState(cell.below()).getBlock().getDescriptionId() + " standable=" + LodgeSeats.standable(l, cell)
        + " dist=" + (anchor == null ? "?" : String.format("%.1f", Math.sqrt(anchor.distSqr(cell)))) + " aboveSurface=" + (cell.getY() - gy)));
    System.out.println("NOCTIS LAIR " + site.structure() + " standing at " + inside);
  }

  private static void look(net.minecraft.server.level.ServerPlayer p, LodgeSeats.Site site) {
    var l = levelOf(p, site);
    var tag = "noctis_lair_" + site.kind();
    var all = l.getEntitiesOfClass(net.minecraft.world.entity.decoration.ArmorStand.class, new net.minecraft.world.phys.AABB(-60000, -100, -60000, 60000, 400, 60000), a -> a.entityTags().contains(tag));
    if (all.isEmpty()) {
      System.out.println("NOCTIS LAIR " + site.structure() + " no marker to look at");
      return;
    }
    var m = all.getFirst();
    System.out.println("NOCTIS LAIR " + site.structure() + " marker entity at " + m.blockPosition() + " (" + all.size() + " found)");
    p.teleportTo(l, m.getX() + 3, m.getY() + 2.2, m.getZ() + 3, java.util.Set.of(), 135f, 20f, true);
  }
}
