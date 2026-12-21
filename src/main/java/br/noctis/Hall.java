package br.noctis;

import static br.noctis.Noctis.*;

import java.util.Set;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.core.registries.Registries;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.resources.Identifier;
import net.minecraft.resources.ResourceKey;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.InteractionResult;
import net.minecraft.world.entity.EntitySpawnReason;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.EquipmentSlot;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.BlockGetter;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.SoundType;
import net.minecraft.world.level.block.state.BlockBehaviour;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.StateDefinition;
import net.minecraft.world.level.block.state.properties.BlockStateProperties;
import net.minecraft.world.level.block.state.properties.EnumProperty;
import net.minecraft.world.level.block.state.properties.Property;
import net.minecraft.world.level.material.PushReaction;
import net.minecraft.world.phys.BlockHitResult;
import net.minecraft.world.phys.shapes.CollisionContext;
import net.minecraft.world.phys.shapes.VoxelShape;
import net.neoforged.neoforge.common.NeoForge;
import net.neoforged.neoforge.event.entity.living.LivingIncomingDamageEvent;
import net.neoforged.neoforge.event.level.BlockEvent;
import net.neoforged.neoforge.event.tick.PlayerTickEvent;
import net.minecraft.core.particles.DustParticleOptions;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.network.chat.Component;
import net.minecraft.network.protocol.game.ClientboundSetSubtitleTextPacket;
import net.minecraft.network.protocol.game.ClientboundSetTitleTextPacket;
import net.minecraft.network.protocol.game.ClientboundSetTitlesAnimationPacket;
import net.minecraft.network.syncher.EntityDataAccessor;
import net.minecraft.network.syncher.EntityDataSerializers;
import net.minecraft.network.syncher.SynchedEntityData;
import net.minecraft.world.entity.MobCategory;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.neoforged.neoforge.event.entity.EntityAttributeCreationEvent;
import net.neoforged.neoforge.registries.DeferredHolder;
import net.neoforged.neoforge.registries.DeferredRegister;

/**
 * The Hall of Oaths: a pocket dimension, one hall per pact, where a bound player chooses a
 * bloodline. The oath altars stand before stained-glass windows, each with a showcase of the
 * bloodline's Eternal armour and signature weapon and the great form of its Elder; using an altar
 * opens a conversation with that Elder ({@link Elders}), and the oath is taken there, as a
 * confirmed answer. Swearing returns the player to the exact place they left once the Elder has
 * spoken. Binding a pact sends the player here at once; the Grimoire and /noctis hall bring a
 * player back, and a sworn player may come back to speak with their own Elder.
 *
 * <p>Safety: the return position is stored per player before leaving; the hall cannot be broken,
 * built in or fallen out of; damage is off inside (and hunger and wounds are mended only for
 * players who have no bloodline yet); only schoolless players of the matching pact can swear, only
 * from a conversation at that bloodline's altar; and a stored position that is gone falls back to
 * the world spawn.
 */
final class Hall {
  static final ResourceKey<Level> KEY = ResourceKey.create(Registries.DIMENSION, Identifier.fromNamespaceAndPath("noctis", "hall"));
  static final int FLOOR = 64;
  /** Where a visitor lands: the crossing, facing the north arm. */
  static final double SPAWN_Z = 4.5;

  static int originX(int pact) {
    return pact * 160;
  }

  // ------------------------------------------------------------------ blocks

  static final EnumProperty<Direction> FACING = BlockStateProperties.HORIZONTAL_FACING;

  static final DeferredRegister<EntityType<?>> TYPES = DeferredRegister.create(Registries.ENTITY_TYPE, "noctis");
  static final DeferredHolder<EntityType<?>, EntityType<Manifest>> MANIFEST =
      TYPES.register("manifestation", () -> EntityType.Builder.of(Manifest::new, MobCategory.MISC).sized(.9f, 2.4f).noSummon().clientTrackingRange(12).updateInterval(20)
          .build(ResourceKey.create(Registries.ENTITY_TYPE, Identifier.fromNamespaceAndPath("noctis", "manifestation"))));

  /**
   * The great form of a bloodline's elder, standing behind its altar in the Hall: no thoughts, no
   * body to hurt, only the model of the clan's stage III form, enlarged, glowing and breathing
   * particles. It never leaves the hall.
   */
  static final class Manifest extends net.minecraft.world.entity.Mob {
    static final EntityDataAccessor<Integer> LINE = SynchedEntityData.defineId(Manifest.class, EntityDataSerializers.INT);

    Manifest(EntityType<? extends net.minecraft.world.entity.Mob> type, Level level) {
      super(type, level);
      setNoAi(true);
      setNoGravity(true);
      setInvulnerable(true);
      setPersistenceRequired();
    }

    @Override
    protected void defineSynchedData(SynchedEntityData.Builder b) {
      super.defineSynchedData(b);
      b.define(LINE, 0);
    }

    int line() {
      return Math.clamp(entityData.get(LINE), 0, Bloodline.LINES.length - 1);
    }

    @Override
    public boolean isPushable() {
      return false;
    }

    @Override
    public boolean hurtServer(ServerLevel level, net.minecraft.world.damagesource.DamageSource source, float amount) {
      return false;
    }

    @Override
    public boolean isPickable() {
      return false;
    }

    @Override
    protected void addAdditionalSaveData(net.minecraft.world.level.storage.ValueOutput out) {
      super.addAdditionalSaveData(out);
      out.putInt("Line", line());
    }

    @Override
    protected void readAdditionalSaveData(net.minecraft.world.level.storage.ValueInput in) {
      super.readAdditionalSaveData(in);
      entityData.set(LINE, in.getIntOr("Line", 0));
    }
  }

  static void init(net.neoforged.bus.api.IEventBus bus) {
    TYPES.register(bus);
    bus.addListener((EntityAttributeCreationEvent e) -> e.put(MANIFEST.get(), net.minecraft.world.entity.Mob.createMobAttributes().add(Attributes.MAX_HEALTH, 20).add(Attributes.SCALE, 2.3).build()));
    for (String line : Chandeliers.LINES) {
      String id = line + "_oath_altar";
      var holder = Foundry.BLOCKS.registerBlock(id, Altar::new, p -> p.strength(-1, 3600000).sound(SoundType.STONE).lightLevel(s -> 8).noOcclusion().noLootTable().pushReaction(PushReaction.BLOCK));
      Foundry.items.put(id, ITEMS.registerSimpleBlockItem(id, holder));
    }
    var stone = Foundry.BLOCKS.registerBlock("hall_return_stone", ReturnStone::new, p -> p.strength(-1, 3600000).sound(SoundType.STONE).lightLevel(s -> 10).noOcclusion().noLootTable().pushReaction(PushReaction.BLOCK));
    Foundry.items.put("hall_return_stone", ITEMS.registerSimpleBlockItem("hall_return_stone", stone));
    var events = NeoForge.EVENT_BUS;
    events.addListener(net.neoforged.neoforge.event.tick.PlayerTickEvent.Post.class, Perf.w("Hall.tick", Hall::tick));
    events.addListener(Hall::breaking);
    events.addListener(Hall::placing);
    events.addListener(Hall::hurt);
    SeatArena.init();
    Verdict.init();
    Vault.init();
    Kin.init(); LodgeSeats.init();
  }

  /** An oath altar: faces the hall, and opens the conversation with its bloodline's Elder when used. */
  static final class Altar extends Block {
    static final VoxelShape SHAPE = Block.box(0, 0, 1, 16, 13, 15);

    Altar(BlockBehaviour.Properties p) {
      super(p);
      registerDefaultState(stateDefinition.any().setValue(FACING, Direction.NORTH));
    }

    @Override
    protected void createBlockStateDefinition(StateDefinition.Builder<Block, BlockState> b) {
      b.add(FACING);
    }

    @Override
    protected VoxelShape getShape(BlockState s, BlockGetter l, BlockPos p, CollisionContext c) {
      return SHAPE;
    }

    @Override
    protected InteractionResult useWithoutItem(BlockState state, Level level, BlockPos pos, Player player, BlockHitResult hit) {
      if (!(player instanceof ServerPlayer p)) return InteractionResult.SUCCESS;
      var id = net.minecraft.core.registries.BuiltInRegistries.BLOCK.getKey(this).getPath();
      int line = lineOfAltar(id);
      if (line < 0 || level.dimension() != KEY) return InteractionResult.PASS;
      if (get(p, "path") != Bloodline.pact(line)) {
        say(p, T.tr("§7These altars belong to another pact."));
        return InteractionResult.SUCCESS;
      }
      if (Bloodline.line(p) >= 0 && Bloodline.line(p) != line) {
        say(p, T.tr("§7You are already sworn to %s.", Bloodline.LINES[Bloodline.line(p)].title()));
        return InteractionResult.SUCCESS;
      }
      level.playSound(null, pos, Sounds.get("hall.altar"), net.minecraft.sounds.SoundSource.BLOCKS, 1, 1);
      if (DialogueNet.reachable(p)) Elders.open(p, line, pos);
      return InteractionResult.SUCCESS;
    }
  }

  static int lineOfAltar(String id) {
    for (int i = 0; i < Bloodline.LINES.length; i++) if (id.equals(Bloodline.LINES[i].id() + "_oath_altar")) return i;
    return -1;
  }

  /** The stone that leads back: leaving without choosing keeps the pact schoolless. */
  static final class ReturnStone extends Block {
    static final VoxelShape SHAPE = Block.box(3, 0, 3, 13, 14.5, 13);

    ReturnStone(BlockBehaviour.Properties p) {
      super(p);
    }

    @Override
    protected VoxelShape getShape(BlockState s, BlockGetter l, BlockPos p, CollisionContext c) {
      return SHAPE;
    }

    @Override
    protected InteractionResult useWithoutItem(BlockState state, Level level, BlockPos pos, Player player, BlockHitResult hit) {
      if (player instanceof ServerPlayer p && level.dimension() == KEY) {
        if (Vault.at(p.getX())) {
          say(p, T.tr("§7You step back into the Hall."));
          Vault.leave(p);
          return InteractionResult.SUCCESS;
        }
        if (SeatArena.at(p.getX())) {
          say(p, T.tr("§7You step back through the door."));
        } else if (schoolless(p)) say(p, T.tr("§7You leave the Hall without an oath. Your blood has no school yet; open the Pact Menu or use /noctis hall to return."));
        else say(p, T.tr("§7You leave the Hall."));
        leave(p);
      }
      return InteractionResult.SUCCESS;
    }
  }

  // ------------------------------------------------------------------ travel

  static boolean schoolless(ServerPlayer p) {
    return get(p, "path") != 0 && Bloodline.line(p) < 0;
  }

  /** Was the player hurt by something in the last ten seconds? A sworn player may not slip out of a fight into the Hall. */
  static boolean fighting(ServerPlayer p) {
    return p.getLastHurtByMob() != null && p.tickCount - p.getLastHurtByMobTimestamp() < 200;
  }

  /** Sends a bound player to their pact's hall, remembering where they were: to choose an oath, or to speak with their Elder. */
  static boolean enter(ServerPlayer p) {
    if (get(p, "path") == 0 || p.level().dimension() == KEY || p.isSpectator() || !p.isAlive()) return false;
    boolean sworn = !schoolless(p);
    if (sworn && fighting(p)) {
      say(p, T.tr("§7You cannot withdraw to the Hall in the middle of a fight."));
      return false;
    }
    var hall = p.level().getServer().getLevel(KEY);
    if (hall == null) {
      say(p, T.tr("§7The Hall of Oaths is not open in this world."));
      return false;
    }
    int pact = get(p, "path");
    build(hall, pact);
    var tag = data(p);
    tag.putString("hallDim", p.level().dimension().identifier().toString());
    tag.putDouble("hallX", p.getX());
    tag.putDouble("hallY", p.getY());
    tag.putDouble("hallZ", p.getZ());
    tag.putFloat("hallYaw", p.getYRot());
    tag.putFloat("hallPitch", p.getXRot());
    // Anything that would drag the player along or hurt them is dropped first.
    p.stopRiding();
    p.setDeltaMovement(0, 0, 0);
    p.fallDistance = 0;
    p.clearFire();
    boolean ok = p.teleportTo(hall, originX(pact) + .5, FLOOR + 1, SPAWN_Z, Set.of(), 180, 0, true);
    if (!ok) {
      say(p, T.tr("§7Something holds you in place. Try again in a moment."));
      return false;
    }
    p.setDeltaMovement(0, 0, 0);
    p.level().playSound(null, p.blockPosition(), Sounds.get("hall.enter"), net.minecraft.sounds.SoundSource.PLAYERS, 1, 1);
    // A title that rises, holds and fades, so the player knows what to do without a wall of chat.
    p.connection.send(new ClientboundSetTitlesAnimationPacket(20, 100, 40));
    if (sworn) {
      p.connection.send(new ClientboundSetSubtitleTextPacket(T.tr("§7Your Elder is waiting at the altar of your bloodline")));
      p.connection.send(new ClientboundSetTitleTextPacket(T.tr("§d✦ The Hall of Oaths ✦")));
    } else {
      p.connection.send(new ClientboundSetSubtitleTextPacket(T.tr("§7Walk to an altar and use it to speak with the bloodline's Elder")));
      p.connection.send(new ClientboundSetTitleTextPacket(T.tr("§d✦ Choose your Oath ✦")));
      say(p, T.tr("§d✦ The Hall of Oaths §7• Your blood has no school yet."));
    }
    return true;
  }

  /** Returns the player to where they came from, or the world spawn if that place is gone. */
  static void leave(ServerPlayer p) {
    var server = p.level().getServer();
    var tag = data(p);
    ServerLevel dest = null;
    var dim = tag.getStringOr("hallDim", "");
    if (!dim.isEmpty()) {
      var id = Identifier.tryParse(dim);
      if (id != null) dest = server.getLevel(ResourceKey.create(Registries.DIMENSION, id));
    }
    double x = tag.getDoubleOr("hallX", 0), y = tag.getDoubleOr("hallY", 0), z = tag.getDoubleOr("hallZ", 0);
    boolean have = dest != null && tag.contains("hallX") && dest.dimension() != KEY;
    if (!have) {
      dest = server.overworld();
      var spawn = dest.getRespawnData().pos();
      x = spawn.getX() + .5;
      z = spawn.getZ() + .5;
      y = dest.getHeight(net.minecraft.world.level.levelgen.Heightmap.Types.MOTION_BLOCKING, spawn.getX(), spawn.getZ());
    }
    dest.getChunk((int) Math.floor(x) >> 4, (int) Math.floor(z) >> 4);
    // Step up out of any block that grew where the player used to stand.
    int by = (int) Math.floor(y);
    for (int i = 0; i < 12; i++) {
      var feet = new BlockPos((int) Math.floor(x), by + i, (int) Math.floor(z));
      if (dest.getBlockState(feet).getCollisionShape(dest, feet).isEmpty() && dest.getBlockState(feet.above()).getCollisionShape(dest, feet.above()).isEmpty()) {
        y = by + i + (have && i == 0 ? y - by : 0);
        break;
      }
    }
    float yaw = tag.getFloatOr("hallYaw", 0), pitch = tag.getFloatOr("hallPitch", 0);
    p.setDeltaMovement(0, 0, 0);
    p.fallDistance = 0;
    p.teleportTo(dest, x, y, z, Set.of(), yaw, pitch, true);
    p.setDeltaMovement(0, 0, 0);
    p.level().playSound(null, p.blockPosition(), Sounds.get("hall.return"), net.minecraft.sounds.SoundSource.PLAYERS, 1, 1);
    for (String k : new String[] {"hallDim", "hallX", "hallY", "hallZ", "hallYaw", "hallPitch"}) tag.remove(k);
  }

  /**
   * Takes the oath of a bloodline in the Hall. Answers only to a confirmed option of a conversation at that bloodline's altar
   * ({@link Elders#swearing}); what swearing does is {@link Bloodline#swear}'s alone. The player goes home when the conversation ends.
   */
  static boolean choose(ServerPlayer p, int line) {
    if (!Elders.swearing(p, line)) return false;
    if (!Bloodline.swear(p, line)) return false;
    p.level().playSound(null, p.blockPosition(), Sounds.get("hall.swear"), net.minecraft.sounds.SoundSource.PLAYERS, 1, 1);
    return true;
  }

  // ------------------------------------------------------------------ rules of the hall

  static boolean inHall(net.minecraft.world.entity.Entity e) {
    return e.level().dimension() == KEY && !SeatArena.at(e.getX());
  }

  static void tick(PlayerTickEvent.Post e) {
    if (!(e.getEntity() instanceof ServerPlayer p) || !inHall(p)) return;
    if (p.tickCount % 6 == 0 && p.level() instanceof ServerLevel l) {
      // Each manifestation breathes the colour of its bloodline: motes rising, glyphs drawn inward.
      for (var m : l.getEntitiesOfClass(Manifest.class, p.getBoundingBox().inflate(48))) {
        int hue = Bloodline.LINES[m.line()].hue();
        double h = m.getBbHeight() * 2.3;
        l.sendParticles(new DustParticleOptions(hue, 1.4f), m.getX(), m.getY() + 1, m.getZ(), 3, 1.1, h * .4, 1.1, 0);
        l.sendParticles(ParticleTypes.ENCHANT, m.getX(), m.getY() + h * .9, m.getZ(), 6, 1.6, .6, 1.6, .4);
        if (p.tickCount % 18 == 0) l.sendParticles(ParticleTypes.END_ROD, m.getX(), m.getY() + .2, m.getZ(), 2, .9, .1, .9, .02);
      }
    }
    if (p.level() instanceof ServerLevel hall) Compact.hall(p, hall);
    if (p.tickCount % 10 == 0) {
      // only the unsworn are looked after: the Hall is not a free infirmary for a sworn visitor
      if (schoolless(p)) {
        p.getFoodData().setFoodLevel(20);
        p.setHealth(p.getMaxHealth());
      }
      int pact = Math.max(1, get(p, "path"));
      // Never let anyone fall out of the hall, nor stay in it without a pact.
      if (p.getY() < FLOOR - 4) p.teleportTo((ServerLevel) p.level(), originX(pact) + .5, FLOOR + 1, SPAWN_Z, Set.of(), 180, 0, true);
      if (get(p, "path") == 0) leave(p);
    }
  }

  static void breaking(net.neoforged.neoforge.event.level.block.BreakBlockEvent e) {
    if (e.getLevel() instanceof Level l && l.dimension() == KEY && !e.getPlayer().isCreative()) e.setCanceled(true);
  }

  static void placing(BlockEvent.EntityPlaceEvent e) {
    if (e.getLevel() instanceof Level l && l.dimension() == KEY && !(e.getEntity() instanceof Player p && p.isCreative())) e.setCanceled(true);
  }

  static void hurt(LivingIncomingDamageEvent e) {
    if (e.getEntity() instanceof Player p && inHall(p) && !Verdict.lifted(p)) e.setCanceled(true);
  }

  // ------------------------------------------------------------------ building

  record Theme(Block floor, Block accent, Block base, Block back, Block pillar, Block carpet, String brazier) {}

  static Theme theme(int pact) {
    return switch (pact) {
      case 1 -> new Theme(Blocks.POLISHED_BLACKSTONE_BRICKS, Blocks.RED_NETHER_BRICKS, Blocks.BLACKSTONE, Blocks.DEEPSLATE_BRICKS, Blocks.POLISHED_BLACKSTONE, Blocks.RED_CARPET, "bloodfire_brazier");
      case 2 -> new Theme(Blocks.SPRUCE_PLANKS, Blocks.STONE_BRICKS, Blocks.SPRUCE_LOG, Blocks.STONE_BRICKS, Blocks.STRIPPED_SPRUCE_LOG, Blocks.GRAY_CARPET, "moonfire_brazier");
      default -> new Theme(Blocks.STONE_BRICKS, Blocks.SMOOTH_QUARTZ, Blocks.STONE, Blocks.STONE_BRICKS, Blocks.QUARTZ_PILLAR, Blocks.YELLOW_CARPET, "hunter_brazier");
    };
  }

  /** Sets a property by name when the block has it (facing, lit...), so any mod block fits. */
  @SuppressWarnings({"unchecked", "rawtypes"})
  static BlockState with(BlockState s, String name, Comparable value) {
    for (Property p : s.getProperties()) if (p.getName().equals(name) && p.getValueClass().isInstance(value)) return (BlockState) s.setValue(p, value);
    return s;
  }

  // The hall is a Greek cross: a crossing and four arms (north, east, south, west), one bloodline
  // to an arm. Positions inside an arm are (u along the arm from the crossing, v across it, y up).
  static final int[][] DIRS = {{0, -1}, {1, 0}, {0, 1}, {-1, 0}};
  static final int ARM = 30;

  static Direction dir(int dx, int dz) {
    return dx == 0 ? (dz < 0 ? Direction.NORTH : Direction.SOUTH) : (dx > 0 ? Direction.EAST : Direction.WEST);
  }

  /** Builder for one hall: writes blocks in arm coordinates. */
  static final class Site {
    final ServerLevel l;
    final int ox;

    Site(ServerLevel l, int ox) {
      this.l = l;
      this.ox = ox;
    }

    BlockPos at(int k, int u, int v, int y) {
      int dx = DIRS[k][0], dz = DIRS[k][1], px = -dz, pz = dx;
      return new BlockPos(ox + dx * u + px * v, FLOOR + y, dz * u + pz * v);
    }

    void put(int k, int u, int v, int y, BlockState s) {
      l.setBlock(at(k, u, v, y), s, Block.UPDATE_CLIENTS);
    }

    void abs(int x, int y, int z, BlockState s) {
      l.setBlock(new BlockPos(ox + x, FLOOR + y, z), s, Block.UPDATE_CLIENTS);
    }

    /** Direction that points from arm position (u, v) toward the arm's axis, or toward the crossing. */
    Direction toAxis(int k, int side) {
      int dx = DIRS[k][0], dz = DIRS[k][1];
      return dir(-dz * -side, dx * -side);
    }

    Direction toCrossing(int k) {
      return dir(-DIRS[k][0], -DIRS[k][1]);
    }
  }

  // ---- stained-glass murals: a lancet window of 9 x 13 panes per bloodline, in its own glass
  // (A), accent glass (B), light-colour glass (C), black (D) and white (E).

  static final String[] ACCENT = {"yellow", "white", "light_gray", "gray", "white", "light_gray", "orange", "brown", "orange", "white", "yellow", "red", "brown"};
  static final String[] LIGHT = {"red", "lime", "magenta", "orange", "cyan", "light_blue", "orange", "lime", "yellow", "orange", "cyan", "blue", "orange"};

  static final String[][] MOTIF = {
    // vesper: a bat
    {"..D...D..", ".DD...DD.", "DDDD.DDDD", "DDDDDDDDD", "DDDCDCDDD", ".DDDDDDD.", "..DD.DD..", "...D.D...", "....B...."},
    // strigoi: an eye
    {".........", "..CCCCC..", ".CEEEEEC.", "CEEDDDEEC", "CEDDCDDEC", "CEEDDDEEC", ".CEEEEEC.", "..CCCCC..", "........."},
    // lilin: a ringed rune
    {"....B....", "..BBBBB..", ".B..B..B.", ".B.BCB.B.", "BBBCCCBBB", ".B.BCB.B.", ".B..B..B.", "..BBBBB..", "....B...."},
    // draugr: a skull
    {"..EEEEE..", ".EEEEEEE.", "EEEEEEEEE", "EDDEEEDDE", "EDDEEEDDE", "EEEEDEEEE", ".EEEEEEE.", "..EDEDE..", "..EEEEE.."},
    // frost: a snowflake
    {"....E....", ".E..E..E.", "..E.E.E..", "...EEE...", "EEEEBEEEE", "...EEE...", "..E.E.E..", ".E..E..E.", "....E...."},
    // moonhowl: a crescent moon and a star
    {"...EEE...", "..EE.....", ".EE......", ".EE...C..", ".EE......", ".EE......", "..EE.....", "...EEE...", "........."},
    // bloodmaw: three claw marks
    {"C..C..C..", ".C..C..C.", "..C..C..C", "...C..C..", "....C..C.", ".....C..C", "......C..", ".......C.", "........C"},
    // thornhide: antlers on a trunk
    {"..B...B..", "B.B...B.B", ".BB...BB.", "..BB.BB..", "...BBB...", "....B....", "....B....", "...CBC...", "..CCBCC.."},
    // dawn: a sun
    {"....C....", ".C..C..C.", "..CBBBC..", ".CBBEBBC.", "CCBEEEBCC", ".CBBEBBC.", "..CBBBC..", ".C..C..C.", "....C...."},
    // gunwarden: a gear
    {"....B....", ".B.BBB.B.", "..BBBBB..", ".BBBDBBB.", "BBBDDDBBB", ".BBBDBBB.", "..BBBBB..", ".B.BBB.B.", "....B...."},
    // arcanum: an eight-point star
    {"....C....", "....C....", "...CBC...", "C..CBC..C", ".CCBEBCC.", "C..CBC..C", "...CBC...", "....C....", "....C...."},
    // nightblade: crossed daggers
    {"E.......E", ".E.....E.", "..E...E..", "...E.E...", "....B....", "...D.D...", "..D...D..", ".D.....D.", "D.......D"},
    // bjorn: the Algiz rune, the elk's-foot of protection
    {"....C....", ".C..C..C.", "..C.C.C..", "...CCC...", "....C....", "....C....", "....C....", "..B.C.B..", "....C...."},
  };

  /** 13 rows (top first) of 9 panes: the lancet mask, the border and the motif. */
  static char[][] mural(int line) {
    char[][] g = new char[13][9];
    int[] half = {0, 1, 2, 3, 4, 4, 4, 4, 4, 4, 4, 4, 4};
    for (int r = 0; r < 13; r++)
      for (int c = 0; c < 9; c++) {
        int x = Math.abs(c - 4);
        if (x > half[r]) g[r][c] = '.';
        else if (x == half[r] || r >= 11) g[r][c] = r >= 12 ? 'B' : (r == 11 ? 'C' : 'B');
        else g[r][c] = 'A';
      }
    // bottom band in the light colour, motif in the 9 rows above it
    for (int c = 0; c < 9; c++) if (g[11][c] != '.') g[11][c] = 'C';
    for (int r = 0; r < 9; r++)
      for (int c = 0; c < 9; c++) {
        char m = MOTIF[line][r].charAt(c);
        int row = 1 + r + 1;  // motif rows 2..10 (top first)
        if (m != '.' && g[row][c] != '.') g[row][c] = m;
      }
    return g;
  }

  static BlockState glass(int line, char c) {
    var reg = net.minecraft.core.registries.BuiltInRegistries.BLOCK;
    String id = Bloodline.LINES[line].id();
    return switch (c) {
      case 'A' -> Flora.block(id + "_stained_glass").defaultBlockState();
      case 'B' -> reg.getValue(Identifier.parse("minecraft:" + ACCENT[line] + "_stained_glass")).defaultBlockState();
      case 'C' -> reg.getValue(Identifier.parse("minecraft:" + LIGHT[line] + "_stained_glass")).defaultBlockState();
      case 'D' -> Blocks.BLACK_STAINED_GLASS.defaultBlockState();
      default -> Blocks.WHITE_STAINED_GLASS.defaultBlockState();
    };
  }

  static final int HW = 6;          // half-width of a nave inside the walls
  static final int WALL = HW + 1;   // wall line
  static final int WH = 15;         // wall height
  static final int REACH = 20;      // arm length from the crossing's edge to the end wall

  /** A concrete of the same colour behind a stained pane, so the window keeps its colour. */
  static BlockState backing(int line, char c) {
    var reg = net.minecraft.core.registries.BuiltInRegistries.BLOCK;
    String color = switch (c) {
      case 'B' -> ACCENT[line];
      case 'C' -> LIGHT[line];
      case 'D' -> "black";
      default -> null;
    };
    return color == null ? Blocks.SEA_LANTERN.defaultBlockState() : reg.getValue(Identifier.parse("minecraft:" + color + "_concrete")).defaultBlockState();
  }

  /** A block of a bloodline's own set (pillar, pew, crest...), or the fallback if the set lacks it. */
  static BlockState piece(String line, String kind, BlockState fallback) {
    var reg = net.minecraft.core.registries.BuiltInRegistries.BLOCK;
    var b = reg.getValue(Identifier.fromNamespaceAndPath("noctis", line + "_" + kind));
    return b == null || b == Blocks.AIR ? fallback : b.defaultBlockState();
  }

  /** Builds the hall of a pact once; later visits find it standing. */
  static void build(ServerLevel l, int pact) {
    int ox = originX(pact);
    var seal = new BlockPos(ox, FLOOR - 2, 0);
    if (l.getBlockState(seal).is(Blocks.LODESTONE)) return;
    if (pact == 2) {
      // Five bloodlines: the werewolves' hall is a five-pointed star, not a cross.
      StarHall.build(l, ox);
      l.setBlock(seal, Blocks.LODESTONE.defaultBlockState(), Block.UPDATE_CLIENTS);
      return;
    }
    if (!l.getBlockState(new BlockPos(ox, FLOOR, 0)).isAir()) {
      new OathVault(new Site(l,ox),pact).build();
      l.setBlock(seal,Blocks.LODESTONE.defaultBlockState(),Block.UPDATE_CLIENTS);
      return;
    }
    var t = theme(pact);
    for (int cx = (ox - 48) >> 4; cx <= (ox + 48) >> 4; cx++) for (int cz = -3; cz <= 2; cz++) l.getChunk(cx, cz);
    var s = new Site(l, ox);
    var floor = t.floor.defaultBlockState();
    var accent = t.accent.defaultBlockState();
    var base = t.base.defaultBlockState();
    var back = t.back.defaultBlockState();
    var pillar = t.pillar.defaultBlockState();
    var brazier = with(Flora.block(t.brazier).defaultBlockState(), "lit", true);
    var chain = Blocks.IRON_CHAIN.defaultBlockState();
    var glow = with(Blocks.LIGHT.defaultBlockState(), "level", 13);
    int c0 = WALL;          // the crossing spans -c0..c0
    int u0 = c0 + 1;        // arms start here
    String lead = Bloodline.LINES[(pact - 1) * 4].id();

    // --- the crossing: a plated square with an inlaid rose of the pact's first bloodline
    var inlay = piece(lead, "inlay", accent);
    for (int x = -c0; x <= c0; x++)
      for (int z = -c0; z <= c0; z++) {
        double d = Math.sqrt(x * x + z * z);
        s.abs(x, -1, z, base);
        s.abs(x, 0, z, d < 2.4 ? inlay : (d > 3.6 && d < 4.4) || (d > 5.6 && d < 6.2) ? accent : floor);
      }
    // --- the four arms
    for (int k = 0; k < 4; k++) {
      int line = (pact - 1) * 4 + k;
      String id = Bloodline.LINES[line].id();
      var clanGlass = Flora.block(id + "_stained_glass").defaultBlockState();
      var bricks = piece(id, "bricks", back);
      var plinth = piece(id, "plinth", pillar);
      var shaft = piece(id, "pillar", pillar);
      var capital = piece(id, "capital", accent);
      var corbel = piece(id, "corbel", accent);
      var runner = piece(id, "runner", t.carpet.defaultBlockState());
      var armInlay = piece(id, "inlay", accent);
      int end = u0 + REACH;
      for (int u = u0; u <= end; u++)
        for (int v = -WALL; v <= WALL; v++) {
          s.put(k, u, v, -1, base);
          boolean aisle = Math.abs(v) >= 4;
          s.put(k, u, v, 0, Math.abs(v) == WALL ? accent : aisle ? (u % 4 == 1 && Math.abs(v) == 5 ? armInlay : bricks) : (u + v) % 6 == 0 ? armInlay : floor);
        }
      // walls of the clan's own masonry, windows between the buttresses
      for (int u = u0; u <= end; u++)
        for (int side : new int[] {-WALL, WALL}) {
          int m = (u - u0) % 4;
          boolean window = m >= 1 && m <= 2 && u > u0 + 1 && u < end - 2;
          for (int y = 1; y <= WH; y++) {
            BlockState b = bricks;
            if (window && y >= 6 && y <= 12) b = (y == 9 && m == 1) ? glass(line, 'C') : clanGlass;
            else if (window && y == 13 && m == 1) b = glass(line, 'B');
            s.put(k, u, side, y, b);
          }
        }
      // colonnades: plinth, fluted shaft, capital and a corbel carrying the beams
      for (int u = u0 + 2; u <= end - 3; u += 4)
        for (int side : new int[] {-4, 4}) {
          s.put(k, u, side, 1, plinth);
          for (int y = 2; y <= 10; y++) s.put(k, u, side, y, shaft);
          s.put(k, u, side, 11, capital);
          s.put(k, u, side, 12, corbel);
          s.put(k, u, side, 13, accent);
          s.put(k, u, side > 0 ? side + 1 : side - 1, 5, with(piece(id, "sconce", Blocks.LANTERN.defaultBlockState()), "facing", s.toAxis(k, side > 0 ? 1 : -1)));
        }
      // beams across the nave between the colonnades, with the clan's lantern and chandelier
      for (int u = u0 + 2; u <= end - 3; u += 4) for (int v = -4; v <= 4; v++) s.put(k, u, v, 13, shaft);
      for (int u = u0 + 4; u <= end - 5; u += 4) {
        for (int v = -4; v <= 4; v++) s.put(k, u, v, 14, shaft);
        for (int y = 11; y <= 13; y++) s.put(k, u, 0, y, chain);
        s.put(k, u, 0, 10, Flora.block(id + "_grand_chandelier").defaultBlockState());
      }
      // furniture in the aisles: chairs, desks and hutches against the walls, votives, rugs
      String[] pieces = {"armchair", "desk", "hutch", "armchair", "settle"};
      int n = 0;
      for (int u = u0 + 3; u <= end - 5; u += 3, n++)
        for (int side : new int[] {-1, 1}) {
          var b = piece(id, pieces[(n + (side > 0 ? 1 : 0)) % pieces.length], bricks);
          s.put(k, u, side * (WALL - 1), 1, with(b, "facing", s.toAxis(k, side)));
          if (n % 2 == 0) s.put(k, u + 1, side * (WALL - 1), 1, with(piece(id, "votives", Blocks.CANDLE.defaultBlockState()), "facing", s.toAxis(k, side)));
          s.put(k, u, side * WALL, 5, with(piece(id, "crest", bricks), "facing", s.toAxis(k, side)));
          s.put(k, u + 1, side * WALL, 7, with(Flora.block(id + "_banner").defaultBlockState(), "facing", s.toAxis(k, side)));
        }
      // pews down the nave, facing the altar, with a clan runner between them
      for (int u = u0 + 3; u <= end - 9; u += 3) {
        s.put(k, u, -3, 1, with(piece(id, "pew_left", floor), "facing", s.toCrossing(k).getOpposite()));
        s.put(k, u, -2, 1, with(piece(id, "pew_middle", floor), "facing", s.toCrossing(k).getOpposite()));
        s.put(k, u, 2, 1, with(piece(id, "pew_middle", floor), "facing", s.toCrossing(k).getOpposite()));
        s.put(k, u, 3, 1, with(piece(id, "pew_right", floor), "facing", s.toCrossing(k).getOpposite()));
      }
      for (int u = u0; u <= end - 1; u++) for (int v = -1; v <= 1; v++) s.put(k, u, v, u >= end - 8 ? 2 : 1, runner);
      for (int u = u0 + 3; u <= end - 5; u += 4) s.put(k, u, 0, 9, glow);
      // the apse: a stepped dais, the altar, braziers and votives, and the manifestation behind
      int d0 = end - 8;
      for (int u = d0; u < end; u++) for (int v = -HW; v <= HW; v++) s.put(k, u, v, 1, u == d0 ? accent : floor);
      for (int u = d0 + 2; u < end; u++) for (int v = -HW + 1; v <= HW - 1; v++) s.put(k, u, v, 2, u == d0 + 2 ? accent : floor);
      for (int u = end - 5; u < end; u++) for (int v = -3; v <= 3; v++) s.put(k, u, v, 3, u == end - 5 || Math.abs(v) == 3 ? accent : armInlay);
      s.put(k, d0 + 3, 0, 3, with(Flora.block(id + "_oath_altar").defaultBlockState(), "facing", s.toCrossing(k)));
      for (int side : new int[] {-3, 3}) {
        s.put(k, d0 + 3, side, 3, brazier);
        s.put(k, d0 + 4, side * 2 / 3 * 2, 3, with(piece(id, "votives", Blocks.CANDLE.defaultBlockState()), "facing", s.toCrossing(k)));
      }
      var at = s.at(k, end - 3, 0, 4);
      manifest(l, at.getX() + .5, at.getY(), at.getZ() + .5, line, k);
      // the end wall: a gable with the great window, lit from behind, and a cross at its peak
      for (int v = -WALL; v <= WALL; v++) for (int y = 1; y <= 30 - Math.abs(v) * 2; y++) s.put(k, end, v, y, bricks);
      char[][] mural = mural(line);
      for (int r = 0; r < 13; r++)
        for (int c = 0; c < 9; c++) {
          if (mural[r][c] == '.') continue;
          int v = c - 4, y = 6 + (12 - r);
          s.put(k, end, v, y, glass(line, mural[r][c]));
          s.put(k, end + 1, v, y, backing(line, mural[r][c]));
        }
      s.put(k, end, 0, 31, piece(id, "roof_cross", accent));
      for (int side : new int[] {-WALL, WALL}) s.put(k, end, side, 24 - Math.abs(side), piece(id, "pinnacle", accent));
    }
    // --- four great piers at the corners of the crossing, with pinnacles and fire
    int p0 = c0 + 1;
    for (int sx : new int[] {-1, 1})
      for (int sz : new int[] {-1, 1}) {
        String id = Bloodline.LINES[(pact - 1) * 4 + (sx > 0 ? 0 : 1) + (sz > 0 ? 0 : 2)].id();
        var shaft = piece(id, "pillar", pillar);
        for (int dx = p0; dx <= p0 + 1; dx++)
          for (int dz = p0; dz <= p0 + 1; dz++) {
            for (int y = -1; y <= 22; y++) s.abs(sx * dx, y, sz * dz, y == 0 ? floor : (y == -1 ? base : y == 1 ? piece(id, "plinth", pillar) : y == 21 ? piece(id, "capital", accent) : shaft));
          }
        s.abs(sx * p0, 23, sz * p0, piece(id, "pinnacle", accent));
        s.abs(sx * (p0 + 1), 23, sz * (p0 + 1), brazier);
      }
    // --- the crossing beams and the centre chandelier
    for (int x = -(p0 + 1); x <= p0 + 1; x++) s.abs(x, 19, 0, pillar);
    for (int z = -(p0 + 1); z <= p0 + 1; z++) s.abs(0, 19, z, pillar);
    for (int y = 13; y <= 18; y++) s.abs(0, y, 0, chain);
    s.abs(0, 12, 0, Flora.block(lead + "_grand_chandelier").defaultBlockState());
    s.abs(0, 4, 0, glow);
    for (int x : new int[] {-4, 4}) for (int z : new int[] {-4, 4}) s.abs(x, 8, z, glow);
    // --- the way out: the return stone in a corner of the crossing, between two braziers
    s.abs(5, 1, 5, Flora.block("hall_return_stone").defaultBlockState());
    s.abs(4, 1, 5, brazier);
    s.abs(6, 1, 5, brazier);
    // --- the underside: the cross tapers to a point, so the hall floats
    int span = u0 + REACH + 2;
    for (int d = 1; d <= 16; d++) {
      int reach = span + 6 - Math.round(d * 1.9f);
      if (reach < 1) break;
      for (int x = -span; x <= span; x++)
        for (int z = -span; z <= span; z++) {
          int arm = Math.max(0, WALL + 3 - d / 2);
          if ((Math.abs(x) <= arm || Math.abs(z) <= arm) && Math.abs(x) + Math.abs(z) <= reach)
            s.abs(x, -1 - d, z, (x + z + d) % 5 == 0 ? accent : base);
        }
    }
    new OathVault(s,pact).build();
    l.setBlock(seal,Blocks.LODESTONE.defaultBlockState(),Block.UPDATE_CLIENTS);
  }

  /** The manifestation of a bloodline: its stage III form, enlarged, standing behind the altar. */
  static void manifest(ServerLevel l, double x, double y, double z, int line, int arm) {
    manifest(l, x, y, z, line, new float[] {0, 90, 180, 270}[arm]);
  }

  /** The same, facing any direction (the star hall's naves are turned 72 degrees apart). */
  static void manifest(ServerLevel l, double x, double y, double z, int line, float yaw) {
    var m = MANIFEST.get().create(l, EntitySpawnReason.TRIGGERED);
    if (m == null) return;
    m.snapTo(x, y, z, yaw, 0);
    m.setYHeadRot(yaw);
    m.setYBodyRot(yaw);
    m.getEntityData().set(Manifest.LINE, line);
    m.addTag("noctis_hall");
    l.addFreshEntity(m);
  }
}
