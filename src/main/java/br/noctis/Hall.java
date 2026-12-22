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
 * The Hall of Oaths (docs/HALL.md): a pocket dimension holding one cathedral of the Compact, where a bound player chooses a
 * bloodline. A processional nave leads to the rotunda of the broken Corona; three wings open off it, one to a pact, and each oath
 * has a domain of its own with its altar and the great form of its Elder. Using an altar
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
  /** The seal at the middle of the crossing, under the Corona: the door of the Vault. */
  static final BlockPos CENTRE = new BlockPos(0, FLOOR, 0);

  // ------------------------------------------------------------------ blocks

  static final EnumProperty<Direction> FACING = BlockStateProperties.HORIZONTAL_FACING;

  static final DeferredRegister<EntityType<?>> TYPES = DeferredRegister.create(Registries.ENTITY_TYPE, "noctis");
  static final DeferredHolder<EntityType<?>, EntityType<Manifest>> MANIFEST =
      TYPES.register("manifestation", () -> EntityType.Builder.of(Manifest::new, MobCategory.MISC).sized(.9f, 2.4f).noSummon().noSave().clientTrackingRange(12).updateInterval(20)
          .build(ResourceKey.create(Registries.ENTITY_TYPE, Identifier.fromNamespaceAndPath("noctis", "manifestation"))));

  static final DeferredHolder<EntityType<?>, EntityType<HallDweller>> DWELLER =
      TYPES.register("hall_dweller", () -> EntityType.Builder.of(HallDweller::new, MobCategory.MISC).sized(.6f, 1.9f).noSummon().noSave().clientTrackingRange(8).updateInterval(2)
          .build(ResourceKey.create(Registries.ENTITY_TYPE, Identifier.fromNamespaceAndPath("noctis", "hall_dweller"))));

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

    /** Made again whenever somebody comes near its altar ({@link HallLife}). */
    @Override
    public boolean shouldBeSaved() {
      return false;
    }
  }

  static void init(net.neoforged.bus.api.IEventBus bus) {
    TYPES.register(bus);
    bus.addListener((EntityAttributeCreationEvent e) -> e.put(MANIFEST.get(), net.minecraft.world.entity.Mob.createMobAttributes().add(Attributes.MAX_HEALTH, 20).add(Attributes.SCALE, 2.3).build()));
    bus.addListener((EntityAttributeCreationEvent e) -> e.put(DWELLER.get(), net.minecraft.world.entity.Mob.createMobAttributes().add(Attributes.MAX_HEALTH, 20).build()));
    for (String line : Chandeliers.LINES) {
      String id = line + "_oath_altar";
      var holder = Foundry.BLOCKS.registerBlock(id, Altar::new, p -> p.strength(-1, 3600000).sound(SoundType.STONE).lightLevel(s -> 8).noOcclusion().noLootTable().pushReaction(PushReaction.BLOCK));
      Foundry.items.put(id, ITEMS.registerSimpleBlockItem(id, holder));
    }
    // the pipes of the organ over the arrival door (scenery only; models and textures by tools/hall_organ.py)
    for (var pipe : new String[] {"hall_organ_pipe", "hall_organ_mouth"})
      Foundry.BLOCKS.registerBlock(pipe, net.minecraft.world.level.block.Block::new, p -> p.strength(-1, 3600000).sound(SoundType.METAL).noOcclusion().noLootTable().pushReaction(PushReaction.BLOCK));
    var stone = Foundry.BLOCKS.registerBlock("hall_return_stone", ReturnStone::new, p -> p.strength(-1, 3600000).sound(SoundType.STONE).lightLevel(s -> 10).noOcclusion().noLootTable().pushReaction(PushReaction.BLOCK));
    Foundry.items.put("hall_return_stone", ITEMS.registerSimpleBlockItem("hall_return_stone", stone));
    var events = NeoForge.EVENT_BUS;
    events.addListener(net.neoforged.neoforge.event.tick.PlayerTickEvent.Post.class, Perf.w("Hall.tick", Hall::tick));
    events.addListener(Hall::breaking);
    events.addListener(Hall::placing);
    events.addListener(Hall::hurt);
    events.addListener(Hall::using);
    HallBuilder.init();
    HallLife.init();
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

  /**
   * Which music the listener stands in ({@code HallMusic}): 0 the rotunda and the arrival, 1, 2 or 3 the rooms of that pact (west,
   * north, east), -1 outside the Hall itself (the Seats and the Vault share the dimension, far to the east). Read from the plan's
   * compass rather than its blocks, with a little give around {@code last} so that a threshold does not flap.
   */
  static int musicAt(double x, double y, double z, int last) {
    if (Math.abs(x) > 1000 || Math.abs(z) > 1000) return -1;
    // the werewolf den lies under the arrival, on the far side of the compass: only its depth tells it apart
    if (y < FLOOR - 1 && z > (last == 2 ? 14 : 16)) return 2;
    int wing = -z >= Math.abs(x) ? 2 : Math.abs(x) > Math.abs(z) ? x < 0 ? 1 : 3 : 0;
    if (wing == 0) return 0;
    return Math.max(Math.abs(x), -z) > (wing == last ? 14 : 16) ? wing : 0;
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
    build(hall);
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
    var spawn = HallPlan.get(hall.getServer()).spawn();
    boolean ok = p.teleportTo(hall, spawn.getX() + .5, spawn.getY(), spawn.getZ() + .5, Set.of(), 180, 0, true);
    if (!ok) {
      say(p, T.tr("§7Something holds you in place. Try again in a moment."));
      return false;
    }
    p.setDeltaMovement(0, 0, 0);
    p.level().playSound(null, p.blockPosition(), Sounds.get("hall.enter"), net.minecraft.sounds.SoundSource.PLAYERS, 1, 1);
    Sounds.organ(p, "hall.organ_arrival");
    // A title that rises, holds and fades, so the player knows what to do without a wall of chat.
    p.connection.send(new ClientboundSetTitlesAnimationPacket(20, 100, 40));
    if (sworn) {
      p.connection.send(new ClientboundSetSubtitleTextPacket(T.tr("§7Your Elder is waiting at the altar of your bloodline")));
      p.connection.send(new ClientboundSetTitleTextPacket(T.tr("§d✦ The Hall of Oaths ✦")));
    } else {
      p.connection.send(new ClientboundSetSubtitleTextPacket(wing(pact)));
      p.connection.send(new ClientboundSetTitleTextPacket(T.tr("§d✦ Choose your Oath ✦")));
      say(p, T.tr("§d✦ The Hall of Oaths §7• Your blood has no school yet."));
    }
    return true;
  }

  /** Which way a pact's altars lie from the door of arrival. */
  private static Component wing(int pact) {
    return switch (pact) {
      case 1 -> T.tr("§7Your altars stand in the western wing: walk up to one and use it");
      case 2 -> T.tr("§7Your altars stand in the northern wing: walk up to one and use it");
      default -> T.tr("§7Your altars stand in the eastern wing: walk up to one and use it");
    };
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
    Sounds.organ(p, "hall.organ_swell");
    HallLife.swear(p, line);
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
      // Never let anyone fall out of the hall, nor stay in it without a pact.
      if (p.getY() < FLOOR - 16) arrive(p, (ServerLevel) p.level());
      if (get(p, "path") == 0) leave(p);
    }
  }

  static void breaking(net.neoforged.neoforge.event.level.block.BreakBlockEvent e) {
    if (e.getLevel() instanceof Level l && l.dimension() == KEY && !e.getPlayer().isCreative()) e.setCanceled(true);
  }

  static void placing(BlockEvent.EntityPlaceEvent e) {
    if (e.getLevel() instanceof Level l && l.dimension() == KEY && !(e.getEntity() instanceof Player p && p.isCreative())) e.setCanceled(true);
  }

  /** The furnishings are a stage, not a storehouse: only the altars, the way home, the lecterns and doors answer a hand. */
  static void using(net.neoforged.neoforge.event.entity.player.PlayerInteractEvent.RightClickBlock e) {
    if (!(e.getLevel().dimension() == KEY) || e.getEntity().isCreative() || SeatArena.at(e.getPos().getX())) return;
    var block = e.getLevel().getBlockState(e.getPos()).getBlock();
    if (block instanceof Altar || block instanceof ReturnStone || block instanceof net.minecraft.world.level.block.LecternBlock || block instanceof net.minecraft.world.level.block.DoorBlock) return;
    e.setUseBlock(net.minecraft.util.TriState.FALSE);
  }

  static void hurt(LivingIncomingDamageEvent e) {
    if (e.getEntity() instanceof Player p && inHall(p) && !Verdict.lifted(p)) e.setCanceled(true);
  }

  // ------------------------------------------------------------------ building

  /** Sets a property by name when the block has it (facing, lit...), so any mod block fits. */
  @SuppressWarnings({"unchecked", "rawtypes"})
  static BlockState with(BlockState s, String name, Comparable value) {
    for (Property p : s.getProperties()) if (p.getName().equals(name) && p.getValueClass().isInstance(value)) return (BlockState) s.setValue(p, value);
    return s;
  }

  /** The glass colour of each bloodline, used by the chairs of the Vault. */
  static final String[] LIGHT = {"red", "lime", "magenta", "orange", "cyan", "light_blue", "orange", "lime", "yellow", "orange", "cyan", "blue", "orange"};

  /** Makes sure the Hall stands ({@link HallBuilder}), with everyone in it if their chunks are up. */
  static void build(ServerLevel l) {
    HallBuilder.finish(l);
    for (var d : HallPlan.get(l.getServer()).domains().values()) HallLife.populate(l, d);
  }

  /** Where a visitor lands: the foot of the processional nave, looking north at the Corona. */
  static void arrive(ServerPlayer p, ServerLevel hall) {
    var spawn = HallPlan.get(hall.getServer()).spawn();
    p.teleportTo(hall, spawn.getX() + .5, spawn.getY(), spawn.getZ() + .5, Set.of(), 180, 0, true);
  }

  /** The manifestation of a bloodline: its stage III form, enlarged, standing behind the altar. */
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
