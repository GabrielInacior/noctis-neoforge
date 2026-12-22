package br.noctis;

import static br.noctis.Noctis.*;

import java.util.*;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.tags.FluidTags;
import net.minecraft.util.RandomSource;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.InteractionResult;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.effect.MobEffects;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.item.ItemEntity;
import net.minecraft.world.entity.monster.Monster;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.*;
import net.minecraft.world.item.context.BlockPlaceContext;
import net.minecraft.world.level.BlockGetter;
import net.minecraft.world.level.ClipContext;
import net.minecraft.world.level.LevelReader;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.ScheduledTickAccess;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.HorizontalDirectionalBlock;
import net.minecraft.world.level.block.SoundType;
import net.minecraft.world.level.block.state.BlockBehaviour;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.StateDefinition;
import net.minecraft.world.level.block.state.properties.BlockStateProperties;
import net.minecraft.world.level.block.state.properties.BooleanProperty;
import net.minecraft.world.level.material.MapColor;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.HitResult;
import net.minecraft.world.phys.Vec3;
import net.minecraft.world.phys.shapes.CollisionContext;
import net.minecraft.world.phys.shapes.Shapes;
import net.minecraft.world.phys.shapes.VoxelShape;
import net.neoforged.bus.api.IEventBus;
import net.neoforged.neoforge.common.NeoForge;
import net.neoforged.neoforge.event.entity.living.LivingDropsEvent;
import net.neoforged.neoforge.event.entity.player.ItemTooltipEvent;
import net.neoforged.neoforge.event.tick.PlayerTickEvent;

/**
 * Round three of the plain gear layer (docs/GEAR.md section 2.7): the things round two left out because they needed more than a table row.
 *
 * <ul>
 *   <li>The waterskin: three swallows, refilled at still water. The swallows are the stack's own damage, so the vanilla durability bar and an
 *       item model that switches on {@code minecraft:damage} show how full it is; the stack never breaks.
 *   <li>The Moon Farglass: a spyglass that is not the spyglass. {@code Player.isScoping} is hard-coded to {@code Items.SPYGLASS}, so the item extends
 *       {@link SpyglassItem} (arm pose and use time) and the client draws its own zoom and scope ring ({@code FarglassClient}); on the server it
 *       lets the user see what moves in the dark.
 *   <li>Seven boss trophies: plain blocks (no block entity) with a floor shape and a wall shape, dropped by the bosses of their family.
 *   <li>Two armour trim patterns with their smithing templates (data driven: tools/gear3.py writes the pattern, the atlas, the recipes).
 * </ul>
 *
 * <p>The tables are read by tools/gear3.py with regular expressions: keep the shape of the {@code new Trophy} and {@code new Pattern} lines.
 */
final class GearCraft {
  private GearCraft() {}

  // ------------------------------------------------------------------ the waterskin
  /** Swallows in a full skin. */
  static final int SIPS = 3;
  /** Ticks of a swallow, and the reach of the hand that fills the skin. */
  static final int SIP_TICKS = 24;
  static final double FILL_REACH = 4.5;

  static int sipsLeft(ItemStack skin) {
    return Math.max(0, SIPS - skin.getDamageValue());
  }

  static class Waterskin extends Item {
    Waterskin(Properties p) {
      super(p.stacksTo(1).durability(SIPS));
    }

    /** True when the player looks at still water within reach. */
    static boolean atWater(Level level, Player player) {
      var from = player.getEyePosition();
      var to = from.add(player.getLookAngle().scale(FILL_REACH));
      var hit = level.clip(new ClipContext(from, to, ClipContext.Block.OUTLINE, ClipContext.Fluid.SOURCE_ONLY, player));
      return hit.getType() == HitResult.Type.BLOCK && level.getFluidState(hit.getBlockPos()).is(FluidTags.WATER);
    }

    @Override
    public InteractionResult use(Level level, Player user, InteractionHand hand) {
      var skin = user.getItemInHand(hand);
      if (skin.getDamageValue() > 0 && atWater(level, user)) {
        if (!level.isClientSide()) {
          skin.setDamageValue(0);
          level.playSound(null, user.blockPosition(), SoundEvents.BOTTLE_FILL, SoundSource.PLAYERS, 1f, 1f);
          if (user instanceof ServerPlayer p) say(p, T.tr("§bThe waterskin is full."));
        }
        return InteractionResult.SUCCESS;
      }
      if (sipsLeft(skin) == 0) {
        if (user instanceof ServerPlayer p) say(p, T.tr("§7The waterskin is empty. Fill it at still water."));
        return InteractionResult.FAIL;
      }
      return ItemUtils.startUsingInstantly(level, user, hand);
    }

    @Override
    public ItemUseAnimation getUseAnimation(ItemStack stack) {
      return ItemUseAnimation.DRINK;
    }

    @Override
    public int getUseDuration(ItemStack stack, LivingEntity user) {
      return SIP_TICKS;
    }

    @Override
    public ItemStack finishUsingItem(ItemStack skin, Level level, LivingEntity user) {
      if (!level.isClientSide() && sipsLeft(skin) > 0) {
        if (!(user instanceof Player p && p.isCreative())) skin.setDamageValue(skin.getDamageValue() + 1);
        swallow(user);
        level.playSound(null, user.blockPosition(), SoundEvents.GENERIC_DRINK.value(), SoundSource.PLAYERS, .8f, 1f);
      }
      return skin;
    }
  }

  /** What a swallow does: puts out a burning drinker, clears Hunger and Nausea, and settles the stomach a little (one point of hunger). */
  static void swallow(LivingEntity user) {
    user.clearFire();
    user.removeEffect(MobEffects.HUNGER);
    user.removeEffect(MobEffects.NAUSEA);
    if (user instanceof Player p) p.getFoodData().eat(1, 0f);
  }

  // ------------------------------------------------------------------ the Moon Farglass
  /** Zoom of the glass (the vanilla spyglass is 0.1), what it picks out, how far, and how wide the cone of the look is (half angle, degrees). */
  static final float FARGLASS_ZOOM = .2f;
  static final double FARGLASS_RANGE = 48, FARGLASS_HALF_ANGLE = 9;

  static class Farglass extends SpyglassItem {
    Farglass(Properties p) {
      super(p.stacksTo(1).rarity(Rarity.UNCOMMON));
    }
  }

  static boolean looking(Player p) {
    return p.isUsingItem() && p.getUseItem().getItem() instanceof Farglass;
  }

  /** Is {@code target} inside the cone of the look (apex at the eye) and within range? */
  static boolean inCone(Vec3 eye, Vec3 look, Vec3 target, double range, double halfAngleDegrees) {
    var d = target.subtract(eye);
    double len = d.length();
    if (len < 1e-6 || len > range) return false;
    return d.dot(look.normalize()) / len >= Math.cos(Math.toRadians(halfAngleDegrees));
  }

  /** Every half second while the glass is at the eye: hostile creatures in the cone glow for a moment, and the dark gives way. */
  static void tick(PlayerTickEvent.Post e) {
    if (!(e.getEntity() instanceof ServerPlayer p) || p.tickCount % 10 != 3 || !looking(p)) return;
    var level = p.level();
    var eye = p.getEyePosition();
    var look = p.getLookAngle();
    for (var m : level.getEntitiesOfClass(Monster.class, new AABB(eye, eye).inflate(FARGLASS_RANGE), x -> x.isAlive()))
      if (inCone(eye, look, m.getBoundingBox().getCenter(), FARGLASS_RANGE, FARGLASS_HALF_ANGLE))
        m.addEffect(new MobEffectInstance(MobEffects.GLOWING, 30, 0, false, false, false));
    if (Gear.night(level, p.blockPosition()) || level.getMaxLocalRawBrightness(p.blockPosition()) < 7)
      p.addEffect(new MobEffectInstance(MobEffects.NIGHT_VISION, 40, 0, true, false, false));
  }

  // ------------------------------------------------------------------ boss trophies
  /** A trophy block, the line of its tooltip and the Dread boss kinds whose death leaves it (docs/GEAR.md 2.7). */
  record Trophy(String id, String line, String kinds) {}

  static final Trophy[] TROPHIES = {
    new Trophy("trophy_wolf", T.n("Mounted by those who brought down an Alpha or an Elder of the wolves."), "5,2,9,13,14,15"),
    new Trophy("trophy_fang", T.n("The mark of a Countess, a Mother, a Crone or a Gorged One put down."), "1,4,10,11"),
    new Trophy("trophy_hunter", T.n("Hung by a Grandmaster's, a Witchfinder's or a Marshal's own order."), "3,6,16,17,18"),
    new Trophy("trophy_draugr", T.n("Steinar's unpaid ledger, closed at last."), "12"),
    new Trophy("trophy_cinder", T.n("A cinder from the throne of the Tyrant of the Nether."), "7"),
    new Trophy("trophy_void", T.n("A star the Shepherd of the Void lost."), "8"),
    new Trophy("trophy_seraph", T.n("One broken wing of the Hollow Seraph."), "0"),
  };

  static final Map<Integer, String> TROPHY_OF = new HashMap<>();

  static {
    for (var t : TROPHIES) for (String k : t.kinds().split(",")) TROPHY_OF.put(Integer.parseInt(k), t.id());
  }

  static final BooleanProperty WALL = BooleanProperty.create("wall");

  /** A trophy: stands on a floor, or hangs on a wall when placed against one. No block entity, no inventory, no tick. */
  static class TrophyBlock extends HorizontalDirectionalBlock {
    static final com.mojang.serialization.MapCodec<TrophyBlock> CODEC = com.mojang.serialization.MapCodec.unit(() -> {
      throw new UnsupportedOperationException();
    });
    static final Map<Direction, VoxelShape> WALLS = new EnumMap<>(Direction.class);
    static final VoxelShape FLOOR = Block.box(3, 0, 3, 13, 14, 13);

    static {
      // a plaque 12 wide, 12 tall and 4 deep against the wall: north-facing means the wall is on the south side
      WALLS.put(Direction.NORTH, Block.box(2, 2, 12, 14, 14, 16));
      WALLS.put(Direction.SOUTH, Block.box(2, 2, 0, 14, 14, 4));
      WALLS.put(Direction.WEST, Block.box(12, 2, 2, 16, 14, 14));
      WALLS.put(Direction.EAST, Block.box(0, 2, 2, 4, 14, 14));
    }

    TrophyBlock(BlockBehaviour.Properties p) {
      super(p);
      registerDefaultState(defaultBlockState().setValue(FACING, Direction.NORTH).setValue(WALL, false));
    }

    @Override
    protected com.mojang.serialization.MapCodec<? extends HorizontalDirectionalBlock> codec() {
      return CODEC;
    }

    @Override
    protected void createBlockStateDefinition(StateDefinition.Builder<Block, BlockState> b) {
      b.add(FACING, WALL);
    }

    @Override
    protected VoxelShape getShape(BlockState s, BlockGetter l, BlockPos p, CollisionContext c) {
      return s.getValue(WALL) ? WALLS.get(s.getValue(FACING)) : FLOOR;
    }

    @Override
    protected boolean canSurvive(BlockState s, LevelReader level, BlockPos pos) {
      if (s.getValue(WALL)) {
        var back = pos.relative(s.getValue(FACING).getOpposite());
        return level.getBlockState(back).isFaceSturdy(level, back, s.getValue(FACING));
      }
      var below = pos.below();
      return level.getBlockState(below).isFaceSturdy(level, below, Direction.UP);
    }

    @Override
    public BlockState getStateForPlacement(BlockPlaceContext ctx) {
      var face = ctx.getClickedFace();
      var s = defaultBlockState();
      if (face.getAxis().isHorizontal()) s = s.setValue(WALL, true).setValue(FACING, face);
      else s = s.setValue(WALL, false).setValue(FACING, ctx.getHorizontalDirection().getOpposite());
      return s.canSurvive(ctx.getLevel(), ctx.getClickedPos()) ? s : null;
    }

    @Override
    protected BlockState updateShape(BlockState s, LevelReader level, ScheduledTickAccess ticks, BlockPos pos, Direction dir, BlockPos npos, BlockState nstate, RandomSource random) {
      Direction support = s.getValue(WALL) ? s.getValue(FACING).getOpposite() : Direction.DOWN;
      return dir == support && !s.canSurvive(level, pos) ? net.minecraft.world.level.block.Blocks.AIR.defaultBlockState() : s;
    }
  }

  /** The trophy a boss of Dread kind {@code kind} leaves, or null. */
  static String trophyFor(int kind) {
    return TROPHY_OF.get(kind);
  }

  /** Every kill of a boss leaves the trophy of its family at its feet, once per fight, on top of its loot. */
  static void bossTrophy(LivingDropsEvent e) {
    var dead = e.getEntity();
    if (!(dead.level() instanceof ServerLevel l) || !(dead instanceof Dread.Boss boss)) return;
    String id = trophyFor(boss.kind());
    if (id == null) return;
    e.getDrops().add(new ItemEntity(l, dead.getX(), dead.getY() + .5, dead.getZ(), new ItemStack(Foundry.item(id))));
  }

  // ------------------------------------------------------------------ armour trims: two patterns, two templates
  /** A trim pattern: its id (also the asset), the template item that carries it, and the sets it was drawn for (told in the Guide). */
  record Pattern(String id, String template) {}

  static final Pattern[] PATTERNS = {
    new Pattern("crescent", "crescent_armor_trim_smithing_template"),
    new Pattern("talon", "talon_armor_trim_smithing_template"),
  };

  // ------------------------------------------------------------------ registration, tooltips, creative tab
  static void init(IEventBus bus) {
    Foundry.items.put("waterskin", ITEMS.registerItem("waterskin", Waterskin::new));
    Foundry.items.put("moon_farglass", ITEMS.registerItem("moon_farglass", Farglass::new));
    for (var t : TROPHIES) {
      var holder = Foundry.BLOCKS.registerBlock(t.id(), TrophyBlock::new,
          p -> p.mapColor(MapColor.STONE).strength(1.5f, 6).sound(SoundType.DEEPSLATE).noOcclusion().pushReaction(net.minecraft.world.level.material.PushReaction.DESTROY));
      Foundry.items.put(t.id(), ITEMS.registerSimpleBlockItem(t.id(), holder, p -> p.rarity(Rarity.RARE)));
    }
    for (var p : PATTERNS)
      Foundry.items.put(p.template(), ITEMS.registerItem(p.template(), SmithingTemplateItem::createArmorTrimTemplate, props -> props.rarity(Rarity.UNCOMMON)));
    var events = NeoForge.EVENT_BUS;
    events.addListener(GearCraft::bossTrophy);
    events.addListener(GearCraft::tooltip);
    events.addListener(PlayerTickEvent.Post.class, Perf.w("GearCraft.tick", GearCraft::tick));
  }

  static void tooltip(ItemTooltipEvent e) {
    var stack = e.getItemStack();
    var tip = e.getToolTip();
    var gray = net.minecraft.ChatFormatting.GRAY;
    int at = Math.min(1, tip.size());
    if (stack.getItem() instanceof Waterskin)
      tip.add(at, T.tr("%s of %s swallows left. Use at still water to fill it; a swallow puts out fire and clears Hunger and Nausea.", sipsLeft(stack), SIPS).withStyle(gray));
    else if (stack.getItem() instanceof Farglass)
      tip.add(at, T.tr("Hold use to look through it: a fivefold zoom. Hostile creatures in the line of sight glow, and the dark gives way at night.").withStyle(gray));
    else {
      String id = BuiltInRegistries.ITEM.getKey(stack.getItem()).getPath();
      for (var t : TROPHIES) if (t.id().equals(id)) tip.add(at, T.tr(t.line()).withStyle(gray));
    }
  }

  /** Creative-tab kind of the new items, or null when the generic rules decide. */
  static CreativeTabs.Kind kind(String path) {
    if (path.equals("moon_farglass")) return CreativeTabs.Kind.ARSENAL;
    if (path.equals("waterskin")) return CreativeTabs.Kind.ALCHEMY;
    return null;
  }
}
