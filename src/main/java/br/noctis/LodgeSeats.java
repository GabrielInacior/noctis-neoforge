package br.noctis;

import java.util.HashSet;
import java.util.Set;
import net.minecraft.core.BlockPos;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.core.registries.Registries;
import net.minecraft.resources.Identifier;
import net.minecraft.resources.ResourceKey;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.entity.EntitySpawnReason;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.decoration.ArmorStand;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.CampfireBlock;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.levelgen.structure.BoundingBox;
import net.neoforged.neoforge.common.NeoForge;
import net.neoforged.neoforge.event.tick.PlayerTickEvent;

/**
 * The Seats that sit in structures written for other uses and carry no lair marker: the three lodges of the Limiar (Phase 5: Oona in
 * the {@code moonhowl_circle}, Dagan in the {@code ashen_warren}, Hesper in the {@code thornhide_grove}) and the three of the hunters in
 * the Overworld (Phase 6: Dorcas in the {@code gunwarden_watchtower}, Quell in the {@code arcanum_observatory}, Lamb in the
 * {@code nightblade_hideout}). The templates belong to other branches, so the marker is placed here at runtime: the first time a bound
 * player stands inside one of the structures, an invisible armour stand tagged {@code noctis_lair_<kind>} is set in the room that matters
 * and {@link Dread#lair} takes it from there, exactly as for the Seats that ship with a marker.
 *
 * <p>Where the marker goes is decided by an <b>anchor block</b> that occurs once in the template (the howl stone on the dais, the pact
 * altar in the hollow trunk, the soul fire in the great den, the enchanting table, the watchtower's top fire, the lectern of the hall): the
 * nearest cell beside it where a body can stand (solid floor, two clear cells above). The first version put the marker at the middle of
 * the bounding box on the world surface, which floats above the canopy of the grove and stands on the roof of the buried warren. If the anchor cannot be found
 * (a template that was rebuilt without it) the floor of the middle column inside the box is used, and a start that failed is not scanned
 * again.
 */
final class LodgeSeats {
  private LodgeSeats() {}

  /** One Seat's home: the structure, the Dread kind that sits in it, the block that marks the room, and the dimension of the structure. */
  record Site(String structure, int kind, String anchor, boolean limiar) {}

  static final Site[] SITES = {
    new Site("moonhowl_circle", 13, "noctis:howl_stone", true),
    new Site("ashen_warren", 14, "minecraft:soul_campfire", true),
    new Site("thornhide_grove", 15, "noctis:pact_altar", true),
    new Site("gunwarden_watchtower", 16, "minecraft:campfire", false),
    new Site("arcanum_observatory", 17, "minecraft:enchanting_table", false),
    new Site("nightblade_hideout", 18, "minecraft:lectern", false),
  };

  /** Starts that gave no marker once (keyed by the box's low corner and the kind): they are not scanned again in this run. */
  private static final Set<Long> FAILED = new HashSet<>();

  static void init() {
    NeoForge.EVENT_BUS.addListener(net.neoforged.neoforge.event.tick.PlayerTickEvent.Post.class, Perf.w("LodgeSeats.tick", LodgeSeats::tick));
  }

  static void tick(PlayerTickEvent.Post e) {
    if (!(e.getEntity() instanceof ServerPlayer p) || p.tickCount % 100 != 37 || !(p.level() instanceof ServerLevel l)) return;
    if (Noctis.get(p, "path") == 0) return;
    boolean limiar = l.dimension() == Noctis.REALM;
    if (!limiar && l.dimension() != net.minecraft.world.level.Level.OVERWORLD) return;
    for (var site : SITES) {
      if (site.limiar() != limiar) continue;
      var key = ResourceKey.create(Registries.STRUCTURE, Identifier.fromNamespaceAndPath("noctis", site.structure()));
      var start = l.structureManager().getStructureWithPieceAt(p.blockPosition(), h -> h.is(key));
      if (!start.isValid()) continue;
      place(l, start.getBoundingBox(), site);
    }
  }

  /** Marks one structure: nothing if a marker stands in it already, else the cell beside the anchor. Returns the marker's cell or null. */
  static BlockPos place(ServerLevel l, BoundingBox box, Site site) {
    var tag = "noctis_lair_" + site.kind();
    var all = new net.minecraft.world.phys.AABB(box.minX(), box.minY(), box.minZ(), box.maxX() + 1, box.maxY() + 1, box.maxZ() + 1).inflate(24);
    if (!l.getEntitiesOfClass(ArmorStand.class, all, a -> a.entityTags().contains(tag)).isEmpty()) return null;
    long id = BlockPos.asLong(box.minX(), box.minY(), box.minZ()) * 31 + site.kind();
    if (FAILED.contains(id)) return null;
    var cell = cellFor(l, box, site);
    if (cell == null) {
      FAILED.add(id);
      return null;
    }
    mark(l, cell, site.kind());
    return cell;
  }

  /** The cell where the Elder stands: beside the anchor if it is found, else the floor of the middle column. */
  static BlockPos cellFor(ServerLevel l, BoundingBox box, Site site) {
    var block = BuiltInRegistries.BLOCK.getValue(Identifier.parse(site.anchor()));
    var at = anchor(l, box, block);
    if (at != null) {
      var stand = beside(l, at);
      if (stand != null) return stand;
    }
    var c = box.getCenter();
    for (int y = box.minY() + 1; y <= box.maxY() - 2; y++) {
      var p = new BlockPos(c.getX(), y, c.getZ());
      if (standable(l, p)) return p;
    }
    return null;
  }

  /** The anchor block inside the box, scanning loaded columns only (the player stands in the structure, so the nearest chunks are there). */
  static BlockPos anchor(ServerLevel l, BoundingBox box, Block block) {
    var pos = new BlockPos.MutableBlockPos();
    for (int x = box.minX(); x <= box.maxX(); x++)
      for (int z = box.minZ(); z <= box.maxZ(); z++) {
        if (!l.hasChunk(x >> 4, z >> 4)) continue;
        for (int y = box.minY(); y <= box.maxY(); y++) {
          pos.set(x, y, z);
          if (l.getBlockState(pos).is(block)) return pos.immutable();
        }
      }
    return null;
  }

  /** The nearest standable cell within four blocks of a point, the same height first, nearer first. */
  static BlockPos beside(ServerLevel l, BlockPos at) {
    BlockPos best = null;
    double bestScore = Double.MAX_VALUE;
    for (int dx = -4; dx <= 4; dx++)
      for (int dz = -4; dz <= 4; dz++)
        for (int dy = -2; dy <= 2; dy++) {
          if (dx == 0 && dz == 0) continue;
          var p = at.offset(dx, dy, dz);
          if (!standable(l, p)) continue;
          double score = dx * dx + dz * dz + Math.abs(dy) * 3.0;
          if (score < bestScore) {
            bestScore = score;
            best = p;
          }
        }
    return best;
  }

  /** A body fits: an open cell and two more above it, on a floor that carries weight and is not a fire. */
  static boolean standable(ServerLevel l, BlockPos p) {
    for (int i = 0; i < 3; i++) {
      BlockState s = l.getBlockState(p.above(i));
      if (!s.getCollisionShape(l, p.above(i)).isEmpty() || !s.getFluidState().isEmpty()) return false;
    }
    var floor = l.getBlockState(p.below());
    return floor.isFaceSturdy(l, p.below(), net.minecraft.core.Direction.UP) && !(floor.getBlock() instanceof CampfireBlock) && !floor.is(net.minecraft.tags.BlockTags.FIRE);
  }

  /** Sets the marker armour stand in a cell. Returns whether one was made. */
  static boolean mark(ServerLevel l, BlockPos cell, int kind) {
    var tag = "noctis_lair_" + kind;
    var stand = EntityType.ARMOR_STAND.create(l, EntitySpawnReason.TRIGGERED);
    if (stand == null) return false;
    stand.snapTo(cell.getX() + .5, cell.getY(), cell.getZ() + .5, 0, 0);
    stand.setInvisible(true);
    stand.setInvulnerable(true);
    stand.setSilent(true);
    stand.setNoGravity(true);
    stand.addTag("noctis_lair");
    stand.addTag(tag);
    l.addFreshEntity(stand);
    return true;
  }
}
