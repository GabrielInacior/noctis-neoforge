package br.noctis;

import java.util.Set;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.state.BlockState;
import net.neoforged.neoforge.event.entity.player.PlayerInteractEvent;
import net.neoforged.neoforge.event.tick.ServerTickEvent;

/**
 * The Seats of Gehena (docs/PLAN_NEMESIS_CORE.md, Phase 4). Maren's Seat is a manor on the surface; the houses of Gehena have no
 * structure that holds a lair yet (the structures are another worktree's work), so each Elder keeps her Seat in a room of her own, built
 * by code in the Hall's dimension far from the Hall itself and opened by a key made of her House's gem:
 * <ul>
 *   <li>the <b>Cellar Key</b> (veil silver) in the Pale Dynasty's lands opens Baba Rada's cellar;
 *   <li>the <b>Verdant Seal</b> (royal garnet) in the Court of Thorns opens Mother Naamah's scriptorium;
 *   <li>the <b>Unpaid Writ</b> (cinder opal) in the Cinder Pact's lands opens Steinar's barrow hall.
 * </ul>
 * The key is not spent. The room is entered with the same bookkeeping as the Hall (the return stone sends the visitor back where they
 * stood), the Elder is made at the far end of it and goes through {@link Seat#arrive} exactly as Maren does. When nobody is left in the
 * room it is swept: Elder, Court and the vigil's waves are removed, so that nothing waits in a room no one can see.
 */
final class SeatArena {
  private SeatArena() {}

  static final int BASE_X = 3000, STEP = 300, FLOOR = Hall.FLOOR;

  static int index(Seat.Spec s) {
    return s == Seat.RADA ? 0 : s == Seat.NAAMAH ? 1 : 2;
  }

  static int originX(Seat.Spec s) {
    return BASE_X + index(s) * STEP;
  }

  /** Half the length of the room along z, from the middle to the south wall. */
  static int reach(Seat.Spec s) {
    return s == Seat.RADA ? 12 : s == Seat.NAAMAH ? 14 : 16;
  }

  /** Is this x inside the arenas rather than the Hall proper? */
  static boolean at(double x) {
    return x >= BASE_X - 100;
  }

  static boolean inside(net.minecraft.world.entity.Entity e) {
    return e.level().dimension() == Hall.KEY && at(e.getX());
  }

  static Seat.Spec of(double x) {
    for (var s : new Seat.Spec[] {Seat.RADA, Seat.NAAMAH, Seat.STEINAR}) if (Math.abs(x - originX(s)) < 60) return s;
    return null;
  }

  /** The key of an Elder's room, or null for the Elders who have none (Maren has her manor). */
  static String key(Seat.Spec s) {
    return switch (s.slug()) {
      case "rada" -> "cellar_key";
      case "naamah" -> "verdant_seal";
      case "steinar" -> "unpaid_writ";
      default -> null;
    };
  }

  static void init() {
    var bus = net.neoforged.neoforge.common.NeoForge.EVENT_BUS;
    bus.addListener(SeatArena::use);
    bus.addListener(net.neoforged.neoforge.event.tick.ServerTickEvent.Post.class, Perf.w("SeatArena.tick", SeatArena::tick));
  }

  // ------------------------------------------------------------------ the key

  /** A key is turned in the lands of its House. */
  static void use(PlayerInteractEvent.RightClickItem e) {
    if (!(e.getEntity() instanceof ServerPlayer p) || e.getLevel().isClientSide()) return;
    for (var s : new Seat.Spec[] {Seat.RADA, Seat.NAAMAH, Seat.STEINAR}) {
      if (!e.getItemStack().is(Foundry.item(key(s)))) continue;
      e.setCanceled(true);
      e.setCancellationResult(net.minecraft.world.InteractionResult.SUCCESS);
      if (p.level().dimension() != Gehena.KEY || Gehena.house((ServerLevel) p.level(), p.blockPosition()) != s.faction() - 3) {
        Noctis.say(p, T.tr("§7%s turns in no lock here. It belongs to the lands of the %s.", e.getItemStack().getHoverName(), T.tr(Gehena.HOUSES[s.faction() - 3])));
        return;
      }
      if (!Seat.mayWake(p, s) && !p.isCreative()) {
        Noctis.say(p, SeatText.silence(s, Noctis.get(p, "path") != 1 ? 0 : Web.level(p) < s.gate() ? 1 : 2));
        return;
      }
      enter(p, s);
      return;
    }
  }

  /** Opens the room of an Elder for a player: builds it if it is new, stores the way back, and wakes the Elder. */
  static boolean enter(ServerPlayer p, Seat.Spec s) {
    if (s == Seat.MAREN || p.level().dimension() == Hall.KEY || p.isSpectator() || !p.isAlive()) return false;
    if (Hall.fighting(p)) {
      Noctis.say(p, T.tr("§7You cannot step through in the middle of a fight."));
      return false;
    }
    if (p.level().getDifficulty() == net.minecraft.world.Difficulty.PEACEFUL) {
      Noctis.say(p, T.tr("§7Peaceful mode keeps the door shut."));
      return false;
    }
    var hall = p.level().getServer().getLevel(Hall.KEY);
    if (hall == null) {
      Noctis.say(p, T.tr("§7The room does not open in this world."));
      return false;
    }
    build(hall, s);
    var tag = Noctis.data(p);
    tag.putString("hallDim", p.level().dimension().identifier().toString());
    tag.putDouble("hallX", p.getX());
    tag.putDouble("hallY", p.getY());
    tag.putDouble("hallZ", p.getZ());
    tag.putFloat("hallYaw", p.getYRot());
    tag.putFloat("hallPitch", p.getXRot());
    p.stopRiding();
    p.setDeltaMovement(0, 0, 0);
    p.fallDistance = 0;
    p.clearFire();
    if (!p.teleportTo(hall, originX(s) + .5, FLOOR + 1, reach(s) - 2.5, Set.of(), 180, 0, true)) {
      Noctis.say(p, T.tr("§7Something holds you in place. Try again in a moment."));
      return false;
    }
    p.setDeltaMovement(0, 0, 0);
    hall.playSound(null, p.blockPosition(), Sounds.get("hall.enter"), net.minecraft.sounds.SoundSource.PLAYERS, 1, .7f);
    // the Elder, once: a second visitor finds her at home
    var found = hall.getEntitiesOfClass(Dread.Boss.class, new net.minecraft.world.phys.AABB(originX(s) - 40, FLOOR - 4, -40, originX(s) + 40, FLOOR + 20, 40), b -> b.kind() == s.kind());
    if (found.isEmpty()) {
      var boss = Dread.spawn(hall, new BlockPos(originX(s), FLOOR + 1, bossZ(s)), s.kind(), null);
      if (boss != null) Seat.arrive(hall, boss, p);
    } else if (found.getFirst().isAlive() && Seat.waiting(found.getFirst())) Noctis.say(p, T.tr("§7The Elder is already here."));
    return true;
  }

  static int bossZ(Seat.Spec s) {
    return s == Seat.STEINAR ? -12 : s == Seat.NAAMAH ? -4 : -2;
  }

  // ------------------------------------------------------------------ upkeep

  /** Every second: whoever fell out of the room is set back at the door, and a room with nobody in it is swept. */
  static void tick(ServerTickEvent.Post e) {
    var server = e.getServer();
    if (server.getTickCount() % 20 != 7) return;
    var hall = server.getLevel(Hall.KEY);
    if (hall == null) return;
    for (var s : new Seat.Spec[] {Seat.RADA, Seat.NAAMAH, Seat.STEINAR}) {
      int ox = originX(s);
      boolean any = false;
      for (var p : hall.players()) {
        if (Math.abs(p.getX() - ox) > 60 || Math.abs(p.getZ()) > 60) continue;
        any = true;
        if (p.getY() < FLOOR - 3) p.teleportTo(hall, ox + .5, FLOOR + 1, reach(s) - 2.5, Set.of(), 180, 0, true);
      }
      if (any || !hall.hasChunkAt(new BlockPos(ox, FLOOR, 0))) continue;
      var box = new net.minecraft.world.phys.AABB(ox - 48, FLOOR - 6, -48, ox + 48, FLOOR + 24, 48);
      for (var m : hall.getEntitiesOfClass(Mob.class, box)) {
        if (m instanceof Dread.Boss) m.discard();
        else if (!m.getPersistentData().getStringOr(Seat.COURT, "").isEmpty() || m.getPersistentData().getIntOr("noctisVigil", 0) == 1) NemesisBody.vanish(hall, m);
      }
    }
  }

  // ------------------------------------------------------------------ building

  private static void fill(ServerLevel l, int x0, int y0, int z0, int x1, int y1, int z1, BlockState s) {
    for (int x = Math.min(x0, x1); x <= Math.max(x0, x1); x++)
      for (int y = Math.min(y0, y1); y <= Math.max(y0, y1); y++)
        for (int z = Math.min(z0, z1); z <= Math.max(z0, z1); z++) l.setBlock(new BlockPos(x, y, z), s, Block.UPDATE_CLIENTS);
  }

  private static void put(ServerLevel l, int x, int y, int z, BlockState s) {
    l.setBlock(new BlockPos(x, y, z), s, Block.UPDATE_CLIENTS);
  }

  private static BlockState with(BlockState s, String name, Comparable<?> value) {
    return Hall.with(s, name, value);
  }

  private static BlockState light(int level) {
    return with(Blocks.LIGHT.defaultBlockState(), "level", level);
  }

  /** Builds an Elder's room once. A lodestone under the middle of the floor marks it as built. */
  static void build(ServerLevel l, Seat.Spec s) {
    int ox = originX(s);
    var mark = new BlockPos(ox, FLOOR - 3, 0);
    for (int cx = (ox - 40) >> 4; cx <= (ox + 40) >> 4; cx++) for (int cz = -3; cz <= 3; cz++) l.getChunk(cx, cz);
    if (l.getBlockState(mark).is(Blocks.LODESTONE)) return;
    switch (s.slug()) {
      case "rada" -> cellar(l, ox);
      case "naamah" -> scriptorium(l, ox);
      default -> barrow(l, ox);
    }
    int z = reach(s);
    // the way out: the Hall's own return stone, in the south wall
    put(l, ox, FLOOR + 1, z - 1, Flora.block("hall_return_stone").defaultBlockState());
    put(l, ox, FLOOR + 2, z - 1, light(10));
    l.setBlock(mark, Blocks.LODESTONE.defaultBlockState(), Block.UPDATE_CLIENTS);
  }

  /** Baba Rada's cellar: low, wooden-floored over bare earth, roots through the ceiling, a hearth in the middle and a hatch overhead. */
  private static void cellar(ServerLevel l, int ox) {
    int r = 12, h = 7;
    fill(l, ox - r - 1, FLOOR - 2, -r - 1, ox + r + 1, FLOOR + h + 1, r + 1, Blocks.MOSSY_STONE_BRICKS.defaultBlockState());
    fill(l, ox - r, FLOOR - 1, -r, ox + r, FLOOR + h, r, Blocks.AIR.defaultBlockState());
    fill(l, ox - r, FLOOR - 1, -r, ox + r, FLOOR - 1, r, Blocks.COARSE_DIRT.defaultBlockState());
    fill(l, ox - r, FLOOR, -r, ox + r, FLOOR, r, Blocks.SPRUCE_PLANKS.defaultBlockState());
    // the floor is boards where they were laid, and earth where they gave way
    var rng = l.getRandom();
    for (int i = 0; i < 40; i++) {
      int x = ox - r + rng.nextInt(2 * r + 1), z = -r + rng.nextInt(2 * r + 1);
      if (Math.abs(x - ox) < 2 && Math.abs(z) < 2) continue;
      put(l, x, FLOOR, z, rng.nextBoolean() ? Blocks.COARSE_DIRT.defaultBlockState() : Blocks.ROOTED_DIRT.defaultBlockState());
    }
    fill(l, ox - r, FLOOR + h, -r, ox + r, FLOOR + h, r, Blocks.DARK_OAK_PLANKS.defaultBlockState());
    for (int x = ox - r; x <= ox + r; x += 4) fill(l, x, FLOOR + h - 1, -r, x, FLOOR + h - 1, r, Blocks.DARK_OAK_LOG.defaultBlockState());
    // roots through the ceiling, moss on the walls
    for (int i = 0; i < 34; i++) {
      int x = ox - r + rng.nextInt(2 * r + 1), z = -r + rng.nextInt(2 * r + 1);
      if (l.getBlockState(new BlockPos(x, FLOOR + h - 1, z)).isAir()) put(l, x, FLOOR + h - 1, z, Blocks.HANGING_ROOTS.defaultBlockState());
    }
    // a hearth in the middle: the hearthstone she sits on
    fill(l, ox - 1, FLOOR, -1, ox + 1, FLOOR, 1, Blocks.STONE_BRICKS.defaultBlockState());
    put(l, ox, FLOOR + 1, 0, Blocks.CAMPFIRE.defaultBlockState());
    put(l, ox - 2, FLOOR + 1, 0, Blocks.BARREL.defaultBlockState());
    put(l, ox + 2, FLOOR + 1, 0, Blocks.BARREL.defaultBlockState());
    // shelves of jars and barrels along the long walls
    for (int z = -r + 2; z <= r - 3; z += 3) {
      put(l, ox - r, FLOOR + 1, z, Blocks.BARREL.defaultBlockState());
      put(l, ox + r, FLOOR + 1, z, Blocks.BARREL.defaultBlockState());
      put(l, ox - r, FLOOR + 2, z, Blocks.DECORATED_POT.defaultBlockState());
      put(l, ox + r, FLOOR + 2, z + 1, Blocks.DECORATED_POT.defaultBlockState());
    }
    for (int i = 0; i < 16; i++) {
      int x = ox - r + rng.nextInt(2 * r + 1), z = -r + rng.nextInt(2 * r + 1);
      if (l.getBlockState(new BlockPos(x, FLOOR + 1, z)).isAir() && l.getBlockState(new BlockPos(x, FLOOR, z)).is(Blocks.SPRUCE_PLANKS)) put(l, x, FLOOR + 1, z, Blocks.COBWEB.defaultBlockState());
    }
    // the hatch, high in the north wall, from which the vigil's waves come
    fill(l, ox - 1, FLOOR + h - 1, -r, ox + 1, FLOOR + h - 1, -r, Blocks.OAK_TRAPDOOR.defaultBlockState());
    // lanterns on chains at the four corners and a few unseen lights
    for (int sx = -1; sx <= 1; sx += 2)
      for (int sz = -1; sz <= 1; sz += 2) {
        int x = ox + sx * (r - 2), z = sz * (r - 2);
        fill(l, x, FLOOR + 4, z, x, FLOOR + h - 1, z, Blocks.IRON_CHAIN.defaultBlockState());
        put(l, x, FLOOR + 3, z, with(Blocks.SOUL_LANTERN.defaultBlockState(), "hanging", true));
      }
    for (int x = ox - 8; x <= ox + 8; x += 8) for (int z = -8; z <= 8; z += 8) put(l, x, FLOOR + h - 2, z, light(11));
  }

  /** Mother Naamah's scriptorium: a round room of shelves and glass, lecterns, and a ring of amethyst in the floor where the sentences are laid. */
  private static void scriptorium(ServerLevel l, int ox) {
    int r = 14, h = 12;
    for (int x = -r - 1; x <= r + 1; x++)
      for (int z = -r - 1; z <= r + 1; z++) {
        double d = Math.sqrt(x * x + z * z);
        if (d > r + 1.6) continue;
        for (int y = FLOOR - 2; y <= FLOOR + h + 1; y++) put(l, ox + x, y, z, Blocks.AIR.defaultBlockState());
        if (d <= r + .5) {
          put(l, ox + x, FLOOR - 1, z, Blocks.DEEPSLATE_TILES.defaultBlockState());
          boolean ring = d >= 7.5 && d < 9.2, spoke = (Math.abs(x) <= 0 || Math.abs(z) <= 0) && d < 7.5, rim = d >= r - 1;
          put(l, ox + x, FLOOR, z, ring ? Blocks.AMETHYST_BLOCK.defaultBlockState() : spoke ? Blocks.CRYING_OBSIDIAN.defaultBlockState() : rim ? Blocks.DEEPSLATE_TILES.defaultBlockState() : Blocks.POLISHED_DEEPSLATE.defaultBlockState());
          put(l, ox + x, FLOOR + h, z, d >= r - 1.5 ? Blocks.DEEPSLATE_TILES.defaultBlockState() : Blocks.PURPLE_STAINED_GLASS.defaultBlockState());
        } else {
          for (int y = FLOOR - 1; y <= FLOOR + h; y++) {
            boolean shelf = y > FLOOR && y < FLOOR + 8 && ((x + z) % 4 != 0 || d > r + 1.1);
            put(l, ox + x, y, z, shelf && y < FLOOR + 7 ? Blocks.BOOKSHELF.defaultBlockState() : Blocks.DEEPSLATE_TILES.defaultBlockState());
          }
        }
      }
    // lecterns on the rim and candles on the shelves' ledge
    for (int i = 0; i < 12; i++) {
      double a = i * Math.PI / 6 + .26;
      int x = ox + (int) Math.round(Math.cos(a) * (r - 1.8)), z = (int) Math.round(Math.sin(a) * (r - 1.8));
      if (z > r - 4 && Math.abs(x - ox) < 3) continue;
      put(l, x, FLOOR + 1, z, Blocks.LECTERN.defaultBlockState());
      put(l, x, FLOOR + 2, z, with(Blocks.PURPLE_CANDLE.defaultBlockState(), "lit", true));
    }
    // hanging lanterns around the ring and a field of unseen light
    for (int i = 0; i < 8; i++) {
      double a = i * Math.PI / 4;
      int x = ox + (int) Math.round(Math.cos(a) * 9), z = (int) Math.round(Math.sin(a) * 9);
      put(l, x, FLOOR + h, z, Blocks.DEEPSLATE_TILES.defaultBlockState());
      fill(l, x, FLOOR + 8, z, x, FLOOR + h - 1, z, Blocks.IRON_CHAIN.defaultBlockState());
      put(l, x, FLOOR + 7, z, with(Blocks.SOUL_LANTERN.defaultBlockState(), "hanging", true));
    }
    for (int x = -9; x <= 9; x += 6) for (int z = -9; z <= 9; z += 6) put(l, ox + x, FLOOR + 6, z, light(12));
    // the writing desk: she writes at the north of the ring
    fill(l, ox - 2, FLOOR + 1, -9, ox + 2, FLOOR + 1, -9, Blocks.DARK_OAK_SLAB.defaultBlockState());
    put(l, ox, FLOOR + 2, -9, Blocks.LECTERN.defaultBlockState());
  }

  /** Steinar's barrow hall: a long timbered hall of dark brick under a turf roof, a dais at the north end and a bench along each wall for the Court. */
  private static void barrow(ServerLevel l, int ox) {
    int hw = 9, r = 16, h = 9;
    fill(l, ox - hw - 1, FLOOR - 2, -r - 1, ox + hw + 1, FLOOR + h + 1, r + 1, Blocks.DEEPSLATE_BRICKS.defaultBlockState());
    fill(l, ox - hw, FLOOR - 1, -r, ox + hw, FLOOR + h, r, Blocks.AIR.defaultBlockState());
    fill(l, ox - hw, FLOOR - 1, -r, ox + hw, FLOOR - 1, r, Blocks.DEEPSLATE_BRICKS.defaultBlockState());
    fill(l, ox - hw, FLOOR, -r, ox + hw, FLOOR, r, Blocks.STONE_BRICKS.defaultBlockState());
    fill(l, ox - 1, FLOOR, -r, ox + 1, FLOOR, r, Blocks.POLISHED_BLACKSTONE_BRICKS.defaultBlockState());
    fill(l, ox - hw, FLOOR + h, -r, ox + hw, FLOOR + h, r, Blocks.SPRUCE_PLANKS.defaultBlockState());
    // beams, and the timber of the walls
    for (int z = -r + 2; z <= r - 2; z += 4) {
      fill(l, ox - hw, FLOOR + h - 1, z, ox + hw, FLOOR + h - 1, z, Blocks.SPRUCE_LOG.defaultBlockState());
      for (int sx = -1; sx <= 1; sx += 2) fill(l, ox + sx * hw, FLOOR + 1, z, ox + sx * hw, FLOOR + h - 2, z, Blocks.STRIPPED_SPRUCE_LOG.defaultBlockState());
    }
    // the dais, and on it the bench of the court
    fill(l, ox - 5, FLOOR + 1, -r, ox + 5, FLOOR + 1, -r + 4, Blocks.POLISHED_BLACKSTONE.defaultBlockState());
    fill(l, ox - 3, FLOOR + 2, -r, ox + 3, FLOOR + 2, -r, Blocks.POLISHED_BLACKSTONE_BRICK_SLAB.defaultBlockState());
    for (int x = -2; x <= 2; x++) put(l, ox + x, FLOOR + 2, -r + 1, with(Blocks.POLISHED_BLACKSTONE_BRICK_STAIRS.defaultBlockState(), "facing", Direction.SOUTH));
    put(l, ox, FLOOR + 2, -r + 1, Blocks.DARK_OAK_PLANKS.defaultBlockState());
    // benches along the long walls
    for (int z = -r + 6; z <= r - 5; z += 2) {
      put(l, ox - hw + 1, FLOOR + 1, z, with(Blocks.SPRUCE_STAIRS.defaultBlockState(), "facing", Direction.EAST));
      put(l, ox + hw - 1, FLOOR + 1, z, with(Blocks.SPRUCE_STAIRS.defaultBlockState(), "facing", Direction.WEST));
    }
    // chains hang from the beams: the writ is a thing you can see
    for (int z = -r + 6; z <= r - 4; z += 4)
      for (int x = -5; x <= 5; x += 5) {
        int len = 2 + (Math.abs(x + z) % 3);
        fill(l, ox + x, FLOOR + h - len - 1, z, ox + x, FLOOR + h - 2, z, Blocks.IRON_CHAIN.defaultBlockState());
      }
    for (int z = -r + 6; z <= r - 6; z += 4)
      for (int sx = -1; sx <= 1; sx += 2) {
        int x = ox + sx * (hw - 1);
        fill(l, x, FLOOR + h - 3, z, x, FLOOR + h - 2, z, Blocks.IRON_CHAIN.defaultBlockState());
        put(l, x, FLOOR + h - 4, z, with(Blocks.SOUL_LANTERN.defaultBlockState(), "hanging", true));
      }
    for (int z = -12; z <= 12; z += 8) for (int x = -5; x <= 5; x += 5) put(l, ox + x, FLOOR + 6, z, light(11));
    put(l, ox, FLOOR + 1, 0, Blocks.SOUL_CAMPFIRE.defaultBlockState());
  }
}
