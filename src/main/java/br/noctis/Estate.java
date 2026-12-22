package br.noctis;

import static br.noctis.Noctis.*;

import java.util.function.Function;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.core.particles.DustParticleOptions;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.util.RandomSource;
import net.minecraft.world.Container;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.InteractionResult;
import net.minecraft.world.clock.ClockTimeMarkers;
import net.minecraft.world.effect.MobEffects;
import net.minecraft.world.entity.EntitySpawnReason;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.entity.monster.Monster;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.BlockItem;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.level.BlockGetter;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.LevelReader;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.entity.HopperBlockEntity;
import net.minecraft.world.level.block.state.BlockBehaviour;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.StateDefinition;
import net.minecraft.world.level.block.state.properties.BlockStateProperties;
import net.minecraft.world.level.block.state.properties.BooleanProperty;
import net.minecraft.world.level.block.state.properties.IntegerProperty;
import net.minecraft.world.level.levelgen.Heightmap;
import net.minecraft.world.level.redstone.Orientation;
import net.minecraft.world.phys.BlockHitResult;
import net.minecraft.world.phys.shapes.CollisionContext;
import net.minecraft.world.phys.shapes.VoxelShape;
import net.neoforged.neoforge.common.NeoForge;
import net.neoforged.neoforge.event.entity.living.LivingDeathEvent;

/**
 * Working blocks of a pact household. Blood Basins collect from nearby deaths and feed a Blood
 * Press on a redstone pulse, Bloodroses grow in the dark, the Coffin lets vampires sleep through
 * the day, the Howl Stone calls a hunt and the Bounty Board gives hunters contracts.
 */
final class Estate {
  static final IntegerProperty BLOOD = IntegerProperty.create("blood", 0, 4);
  static final BooleanProperty POWERED = BlockStateProperties.POWERED;
  static final IntegerProperty AGE = BlockStateProperties.AGE_3;
  static final String[] BOUNTY = {
    "", T.n("Zombies"), T.n("Skeletons"), T.n("Spiders"), T.n("Creepers"), T.n("Endermen"), T.n("Witches"), T.n("Phantoms"), T.n("Drowned")
  };
  static final String[] BOUNTY_MOB = {"", "minecraft:zombie", "minecraft:skeleton", "minecraft:spider", "minecraft:creeper", "minecraft:enderman", "minecraft:witch", "minecraft:phantom", "minecraft:drowned"};
  static final int[] BOUNTY_COUNT = {0, 8, 8, 6, 4, 3, 2, 4, 6};

  static void init() {
    block("blood_basin", Basin::new, p -> p.strength(2.5f, 6).requiresCorrectToolForDrops().noOcclusion());
    block(
        "bloodrose",
        Rose::new,
        p -> p.noCollision().instabreak().randomTicks().sound(net.minecraft.world.level.block.SoundType.GRASS).noOcclusion());
    block(
        "warding_lantern",
        Lantern::new,
        p -> p.strength(2, 6).lightLevel(s -> 15).noOcclusion());
    block("howl_stone", Howl::new, p -> p.strength(3, 9).requiresCorrectToolForDrops());
    block("bounty_board", Board::new, p -> p.strength(2, 3));
    block("coffin", Coffin::new, p -> p.strength(2, 3).noOcclusion());
    Foundry.items.put("bloodrose_petal", ITEMS.registerSimpleItem("bloodrose_petal", p -> p));
    NeoForge.EVENT_BUS.addListener(Estate::death);
  }

  static <B extends Block> void block(
      String id,
      Function<BlockBehaviour.Properties, B> factory,
      java.util.function.UnaryOperator<BlockBehaviour.Properties> props) {
    var block = Foundry.BLOCKS.registerBlock(id, factory, props);
    if (id.equals("bloodrose"))
      Foundry.items.put(
          "bloodrose_seeds",
          ITEMS.registerItem(
              "bloodrose_seeds", p -> new BlockItem(block.get(), p.useItemDescriptionPrefix())));
    else Foundry.items.put(id, ITEMS.registerSimpleBlockItem(id, block));
  }

  static boolean is(BlockState state, String id) {
    return state.getBlock().asItem() == Foundry.item(id);
  }

  /** Deaths fill basins, count toward bounties and are the source of all farmed blood. */
  static void death(LivingDeathEvent e) {
    var dead = e.getEntity();
    if (!(dead.level() instanceof ServerLevel l) || dead instanceof Player) return;
    if (dead instanceof Mob) {
      var at = dead.blockPosition();
      search:
      for (int y = -2; y <= 1; y++)
        for (int x = -4; x <= 4; x++)
          for (int z = -4; z <= 4; z++) {
            var pos = at.offset(x, y, z);
            var state = l.getBlockState(pos);
            if (state.getBlock() instanceof Basin && state.getValue(BLOOD) < 4) {
              fill(l, pos, state);
              for (int i = 1; i <= 8; i++) {
                var v = dead.position().add(0, .6, 0).lerp(pos.getCenter(), i / 8.);
                l.sendParticles(new DustParticleOptions(0xb0122c, 1), v.x, v.y, v.z, 1, 0, 0, 0, 0);
              }
              break search;
            }
          }
    }
    if (e.getSource().getEntity() instanceof ServerPlayer p && get(p, "bounty") > 0) {
      var type = dead.getType();
      int kind = get(p, "bounty");
      boolean match =
          switch (kind) {
            case 1 -> type == EntityType.ZOMBIE || type == EntityType.HUSK || type == EntityType.ZOMBIE_VILLAGER;
            case 2 -> type == EntityType.SKELETON || type == EntityType.STRAY || type == EntityType.BOGGED;
            case 3 -> type == EntityType.SPIDER || type == EntityType.CAVE_SPIDER;
            case 4 -> type == EntityType.CREEPER;
            case 5 -> type == EntityType.ENDERMAN;
            case 6 -> type == EntityType.WITCH;
            case 7 -> type == EntityType.PHANTOM;
            default -> type == EntityType.DROWNED;
          };
      if (match && get(p, "bountyLeft") > 0) {
        put(p, "bountyLeft", get(p, "bountyLeft") - 1);
        if (get(p, "bountyLeft") == 0) say(p, T.tr("§6Bounty complete • Return to a Bounty Board."));
      }
    }
  }

  static void fill(ServerLevel l, BlockPos pos, BlockState state) {
    l.setBlock(pos, state.setValue(BLOOD, state.getValue(BLOOD) + 1), 3);
    l.playSound(null, pos, Sounds.get("basin.fill"), SoundSource.BLOCKS, .8f, 1);
  }

  static class Basin extends Block {
    Basin(Properties p) {
      super(p);
      registerDefaultState(defaultBlockState().setValue(BLOOD, 0).setValue(POWERED, false));
    }

    @Override
    protected void createBlockStateDefinition(StateDefinition.Builder<Block, BlockState> b) {
      b.add(BLOOD, POWERED);
    }

    @Override
    protected boolean hasAnalogOutputSignal(BlockState state) {
      return true;
    }

    @Override
    protected int getAnalogOutputSignal(BlockState state, Level level, BlockPos pos, Direction d) {
      return state.getValue(BLOOD) * 3;
    }

    @Override
    protected InteractionResult useItemOn(
        ItemStack stack,
        BlockState state,
        Level level,
        BlockPos pos,
        Player player,
        InteractionHand hand,
        BlockHitResult hit) {
      if (!(player instanceof ServerPlayer p)) return InteractionResult.SUCCESS;
      int blood = state.getValue(BLOOD);
      if (stack.is(Items.GLASS_BOTTLE) && blood > 0) {
        Foundry.consume(p, stack);
        Foundry.reward(p, Foundry.item("blood_vial"));
        level.setBlock(pos, state.setValue(BLOOD, blood - 1), 3);
        level.playSound(null, pos, SoundEvents.BOTTLE_FILL, SoundSource.BLOCKS, 1, 1);
        Deeds.award(p, "basin");
      } else if (stack.is(Foundry.item("blood_vial")) && blood < 4) {
        Foundry.consume(p, stack);
        if (!p.isCreative()) Foundry.reward(p, Items.GLASS_BOTTLE);
        fill((ServerLevel) level, pos, state);
      } else say(p, T.tr("§7Blood %s / 4 • Fills from deaths within 4 blocks. Bottle it, or pulse redstone beside a Blood Press.", blood));
      return InteractionResult.SUCCESS;
    }

    /** A rising redstone edge moves one measure of blood through an adjacent Blood Press. */
    @Override
    protected void neighborChanged(
        BlockState state, Level level, BlockPos pos, Block block, Orientation o, boolean moved) {
      if (!(level instanceof ServerLevel l)) return;
      boolean power = l.hasNeighborSignal(pos);
      if (power == state.getValue(POWERED)) return;
      int blood = state.getValue(BLOOD);
      BlockPos press = null;
      if (power && blood > 0)
        for (var d : Direction.values())
          if (is(l.getBlockState(pos.relative(d)), "blood_press")) press = pos.relative(d);
      if (press == null) {
        l.setBlock(pos, state.setValue(POWERED, power), 2);
        return;
      }
      l.setBlock(pos, state.setValue(POWERED, true).setValue(BLOOD, blood - 1), 3);
      var out = new ItemStack(Foundry.item("ichor"));
      if (l.getBlockEntity(press.below()) instanceof Container box)
        out = HopperBlockEntity.addItem(null, box, out, Direction.UP);
      if (!out.isEmpty()) Block.popResourceFromFace(l, press, Direction.UP, out);
      l.playSound(null, press, SoundEvents.PISTON_CONTRACT, SoundSource.BLOCKS, .7f, .8f);
      l.sendParticles(
          new DustParticleOptions(0x9a4fe4, 1), press.getX() + .5, press.getY() + 1.1,
          press.getZ() + .5, 10, .25, .1, .25, 0);
    }
  }

  static class Rose extends Block {
    static final VoxelShape SHAPE = Block.box(3, 0, 3, 13, 12, 13);

    Rose(Properties p) {
      super(p);
      registerDefaultState(defaultBlockState().setValue(AGE, 0));
    }

    @Override
    protected void createBlockStateDefinition(StateDefinition.Builder<Block, BlockState> b) {
      b.add(AGE);
    }

    @Override
    protected VoxelShape getShape(BlockState s, BlockGetter l, BlockPos p, CollisionContext c) {
      return SHAPE;
    }

    @Override
    protected boolean canSurvive(BlockState state, LevelReader level, BlockPos pos) {
      var floor = level.getBlockState(pos.below());
      return floor.is(Blocks.FARMLAND)
          || floor.is(Blocks.SOUL_SOIL)
          || floor.is(Blocks.GRASS_BLOCK)
          || floor.is(Blocks.DIRT)
          || is(floor, "dusk_sod");
    }

    @Override
    protected BlockState updateShape(
        BlockState state,
        LevelReader level,
        net.minecraft.world.level.ScheduledTickAccess ticks,
        BlockPos pos,
        Direction dir,
        BlockPos other,
        BlockState otherState,
        RandomSource random) {
      return canSurvive(state, level, pos) ? state : Blocks.AIR.defaultBlockState();
    }

    /** Bloodroses refuse the sun: they only advance in dim light. */
    @Override
    protected void randomTick(BlockState state, ServerLevel level, BlockPos pos, RandomSource r) {
      int age = state.getValue(AGE);
      if (age < 3 && level.getMaxLocalRawBrightness(pos) <= 9 && r.nextInt(3) == 0)
        level.setBlock(pos, state.setValue(AGE, age + 1), 2);
    }

    @Override
    protected InteractionResult useWithoutItem(
        BlockState state, Level level, BlockPos pos, Player player, BlockHitResult hit) {
      if (state.getValue(AGE) < 3) return InteractionResult.PASS;
      if (level instanceof ServerLevel l) {
        Block.popResource(
            l, pos, new ItemStack(Foundry.item("bloodrose_petal"), 1 + l.getRandom().nextInt(3)));
        if (l.getRandom().nextInt(3) == 0)
          Block.popResource(l, pos, new ItemStack(Foundry.item("bloodrose_seeds")));
        l.setBlock(pos, state.setValue(AGE, 1), 2);
        l.playSound(null, pos, SoundEvents.SWEET_BERRY_BUSH_PICK_BERRIES, SoundSource.BLOCKS, 1, .8f);
        if (player instanceof ServerPlayer p) Deeds.award(p, "bloodrose");
      }
      return InteractionResult.SUCCESS;
    }
  }

  /** Burns the dead and rival clan guards that come near. Scheduled every two seconds. */
  static class Lantern extends Block {
    static final VoxelShape SHAPE = Block.box(4, 0, 4, 12, 14, 12);

    Lantern(Properties p) {
      super(p);
    }

    @Override
    protected VoxelShape getShape(BlockState s, BlockGetter l, BlockPos p, CollisionContext c) {
      return SHAPE;
    }

    @Override
    protected void onPlace(BlockState state, Level level, BlockPos pos, BlockState old, boolean m) {
      level.scheduleTick(pos, this, 40);
    }

    @Override
    protected void tick(BlockState state, ServerLevel l, BlockPos pos, RandomSource random) {
      l.scheduleTick(pos, this, 40);
      if (l.getNearestPlayer(pos.getX(), pos.getY(), pos.getZ(), 32, false) == null) return;
      for (var m : l.getEntitiesOfClass(Monster.class, new net.minecraft.world.phys.AABB(pos).inflate(8))) {
        boolean foe =
            m.is(net.minecraft.tags.EntityTypeTags.UNDEAD)
                || Clans.faction(m) == 1
                || Clans.faction(m) == 2;
        if (!foe || !m.isAlive() || Sovereigns.boss(m) > 0) continue;
        m.hurtServer(l, l.damageSources().magic(), 2);
        m.igniteForSeconds(2);
        buff(m, MobEffects.GLOWING, 60, 0);
        for (int i = 1; i <= 8; i++) {
          var v = pos.getCenter().lerp(m.getEyePosition(), i / 8.);
          l.sendParticles(ParticleTypes.END_ROD, v.x, v.y, v.z, 1, 0, 0, 0, 0);
        }
      }
    }
  }

  static class Howl extends Block {
    Howl(Properties p) {
      super(p);
    }

    @Override
    protected InteractionResult useWithoutItem(
        BlockState state, Level level, BlockPos pos, Player player, BlockHitResult hit) {
      if (!(player instanceof ServerPlayer p) || !(level instanceof ServerLevel l))
        return InteractionResult.SUCCESS;
      if (get(p, "path") != 2) {
        say(p, T.tr("§7The stone answers only to Frostfang blood."));
        return InteractionResult.SUCCESS;
      }
      if (l.getDifficulty() == net.minecraft.world.Difficulty.PEACEFUL
          || l.isBrightOutside() && l.canSeeSky(pos.above())
          || active(p, "howl")
          || get(p, "power") < 20) {
        say(p, T.tr("§7Call the hunt in darkness with 20 Fury. The stone rests 90s between hunts."));
        return InteractionResult.SUCCESS;
      }
      gain(p, -20);
      data(p).putLong("howl", now(p) + 1800);
      int stage = stage(p);
      for (int i = 0; i < 3 + stage; i++) {
        double a = l.getRandom().nextDouble() * Math.PI * 2, r = 7 + l.getRandom().nextInt(5);
        var spot =
            l.getHeightmapPos(
                Heightmap.Types.MOTION_BLOCKING_NO_LEAVES,
                BlockPos.containing(pos.getX() + Math.cos(a) * r, pos.getY(), pos.getZ() + Math.sin(a) * r));
        if (Math.abs(spot.getY() - pos.getY()) > 8) spot = pos.above();
        EntityType<? extends Monster> type =
            switch ((i + stage) % 4) {
              case 0 -> EntityType.ZOMBIE;
              case 1 -> EntityType.SKELETON;
              case 2 -> stage > 1 ? EntityType.STRAY : EntityType.SPIDER;
              default -> stage > 2 ? EntityType.WITHER_SKELETON : EntityType.HUSK;
            };
        var m = type.spawn(l, spot, EntitySpawnReason.EVENT);
        if (m != null) {
          m.setTarget(p);
          buff(m, MobEffects.GLOWING, 400, 0);
          l.sendParticles(ParticleTypes.SOUL, m.getX(), m.getY() + 1, m.getZ(), 12, .3, .5, .3, .02);
        }
      }
      buff(p, MobEffects.STRENGTH, 600, 0);
      buff(p, MobEffects.SPEED, 600, 0);
      l.playSound(null, pos, SoundEvents.RAVAGER_ROAR, SoundSource.BLOCKS, 2, .7f);
      say(p, T.tr("§bThe Hunt answers • Strength and Speed for 30s"));
      Deeds.award(p, "hunt");
      return InteractionResult.SUCCESS;
    }
  }

  static class Board extends Block {
    Board(Properties p) {
      super(p);
    }

    @Override
    protected InteractionResult useWithoutItem(
        BlockState state, Level level, BlockPos pos, Player player, BlockHitResult hit) {
      if (!(player instanceof ServerPlayer p)) return InteractionResult.SUCCESS;
      if (get(p, "path") != 3) {
        say(p, T.tr("§7Contracts are written for the Dawn Order."));
        return InteractionResult.SUCCESS;
      }
      int kind = get(p, "bounty");
      if (kind == 0) {
        kind = 1 + p.getRandom().nextInt(BOUNTY.length - 1);
        put(p, "bounty", kind);
        put(p, "bountyLeft", BOUNTY_COUNT[kind]);
        say(p, T.tr("§6Contract • Slay %s %s.", BOUNTY_COUNT[kind], T.tr(BOUNTY[kind])));
        say(p, T.tr("Open search. %s", Hunt.vanilla(BOUNTY_MOB[kind])));
        say(p, T.tr("§7It pays %s.", Coins.words(Rewards.BOUNTY_BOARD)));
      } else if (get(p, "bountyLeft") > 0)
      {
        say(p, T.tr("§7Contract • %s %s remain.", get(p, "bountyLeft"), T.tr(BOUNTY[kind])));
        say(p, T.tr("Open search. %s", Hunt.vanilla(BOUNTY_MOB[kind])));
      }
      else {
        put(p, "bounty", 0);
        put(p, "bounties", get(p, "bounties") + 1);
        put(p, "xp", get(p, "xp") + 3);
        gain(p, 40);
        Coins.add(p, Rewards.BOUNTY_BOARD);
        Foundry.reward(p, Foundry.item("ichor"));
        if (get(p, "bounties") % 3 == 0) Foundry.reward(p, Foundry.item("blank_rune"));
        level.playSound(null, pos, SoundEvents.PLAYER_LEVELUP, SoundSource.BLOCKS, .8f, 1.2f);
        say(p, T.tr("§6Contract paid • +3 Blood XP, 40 Focus, %s and Ichor", Coins.words(Rewards.BOUNTY_BOARD)));
        Deeds.award(p, "bounty");
      }
      return InteractionResult.SUCCESS;
    }
  }

  static class Coffin extends Block {
    static final VoxelShape SHAPE = Block.box(1, 0, 0, 15, 10, 16);

    Coffin(Properties p) {
      super(p);
    }

    @Override
    protected VoxelShape getShape(BlockState s, BlockGetter l, BlockPos p, CollisionContext c) {
      return SHAPE;
    }

    @Override
    protected InteractionResult useWithoutItem(
        BlockState state, Level level, BlockPos pos, Player player, BlockHitResult hit) {
      if (!(player instanceof ServerPlayer p) || !(level instanceof ServerLevel l))
        return InteractionResult.SUCCESS;
      if (get(p, "path") != 1) {
        say(p, T.tr("§7Only the dead rest here."));
        return InteractionResult.SUCCESS;
      }
      p.setRespawnPosition(
          new ServerPlayer.RespawnConfig(
              net.minecraft.world.level.storage.LevelData.RespawnData.of(l.dimension(), pos, p.getYRot(), 0),
              false),
          true);
      if (active(p, "torpor")) {
        say(p, T.tr("§7You have rested. The coffin keeps your place."));
        return InteractionResult.SUCCESS;
      }
      if (!l.getEntitiesOfClass(Monster.class, new net.minecraft.world.phys.AABB(pos).inflate(8)).isEmpty()) {
        say(p, T.tr("§7You cannot rest with monsters nearby."));
        return InteractionResult.SUCCESS;
      }
      data(p).putLong("torpor", now(p) + 6000);
      p.heal(p.getMaxHealth());
      buff(p, MobEffects.BLINDNESS, 60, 0);
      Veil.calm(p, 10);
      if (l.isBrightOutside() && l.players().size() == 1)
        l.dimensionType()
            .defaultClock()
            .ifPresent(c -> l.getServer().clockManager().moveToTimeMarker(c, ClockTimeMarkers.NIGHT));
      l.playSound(null, pos, SoundEvents.CHEST_CLOSE, SoundSource.BLOCKS, 1, .6f);
      say(p, l.players().size() == 1 ? T.tr("§cTorpor • You wake restored as night falls.") : T.tr("§cTorpor • You wake restored."));
      Deeds.award(p, "coffin");
      return InteractionResult.SUCCESS;
    }
  }
}
