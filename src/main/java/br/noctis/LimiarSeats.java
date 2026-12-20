package br.noctis;

import net.minecraft.core.BlockPos;
import net.minecraft.core.registries.Registries;
import net.minecraft.resources.Identifier;
import net.minecraft.resources.ResourceKey;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.entity.EntitySpawnReason;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.decoration.ArmorStand;
import net.minecraft.world.level.levelgen.Heightmap;
import net.minecraft.world.level.levelgen.structure.Structure;
import net.neoforged.neoforge.common.NeoForge;
import net.neoforged.neoforge.event.tick.PlayerTickEvent;

/**
 * The Seats of the Limiar's lodges (docs/PLAN_NEMESIS_CORE.md, Phase 5). The structures that hold them are written by the realms branch
 * ({@code moonhowl_circle}, {@code ashen_warren}, {@code thornhide_grove}), whose templates carry no lair marker. Rather than edit them, the
 * marker is placed here: the first time a bound player stands inside one of the three structures, an invisible armour stand tagged
 * {@code noctis_lair_<kind>} is set at the middle of its bounding box, on the surface. {@link Dread#lair} takes it from there, exactly as
 * for the Seats that ship with a marker. One marker per structure, found again by tag within 48 blocks.
 */
final class LimiarSeats {
  private LimiarSeats() {}

  /** Structure name to the Dread kind that sits in it: Oona (13) in her circle, Dagan (14) in the warren, Hesper (15) in the grove. */
  static final String[][] SITES = {{"moonhowl_circle", "13"}, {"ashen_warren", "14"}, {"thornhide_grove", "15"}};

  static void init() {
    NeoForge.EVENT_BUS.addListener(LimiarSeats::tick);
  }

  static void tick(PlayerTickEvent.Post e) {
    if (!(e.getEntity() instanceof ServerPlayer p) || p.tickCount % 100 != 37 || !(p.level() instanceof ServerLevel l)) return;
    if (l.dimension() != Noctis.REALM || Noctis.get(p, "path") == 0) return;
    for (var site : SITES) {
      var key = ResourceKey.create(Registries.STRUCTURE, Identifier.fromNamespaceAndPath("noctis", site[0]));
      var start = l.structureManager().getStructureWithPieceAt(p.blockPosition(), h -> h.is(key));
      if (!start.isValid()) continue;
      var box = start.getBoundingBox();
      var mid = box.getCenter();
      mark(l, mid.getX(), mid.getZ(), Integer.parseInt(site[1]));
    }
  }

  /** Places the marker for a kind at a column unless one stands within 48 blocks. Returns whether a marker was made. */
  static boolean mark(ServerLevel l, int x, int z, int kind) {
    var tag = "noctis_lair_" + kind;
    var probe = new BlockPos(x, l.getHeight(Heightmap.Types.WORLD_SURFACE, x, z), z);
    if (!l.getEntitiesOfClass(ArmorStand.class, new net.minecraft.world.phys.AABB(probe).inflate(48, 128, 48), a -> a.entityTags().contains(tag)).isEmpty())
      return false;
    var stand = EntityType.ARMOR_STAND.create(l, EntitySpawnReason.TRIGGERED);
    if (stand == null) return false;
    stand.snapTo(x + .5, probe.getY(), z + .5, 0, 0);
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
