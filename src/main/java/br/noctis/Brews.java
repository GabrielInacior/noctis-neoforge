package br.noctis;

import static br.noctis.Noctis.*;

import java.util.*;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Holder;
import net.minecraft.core.component.DataComponents;
import net.minecraft.core.particles.DustParticleOptions;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.core.registries.Registries;
import net.minecraft.network.chat.Component;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.util.RandomSource;
import net.minecraft.world.Container;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.InteractionResult;
import net.minecraft.world.SimpleContainer;
import net.minecraft.world.SimpleMenuProvider;
import net.minecraft.world.effect.*;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.ai.attributes.AttributeModifier;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.inventory.ChestMenu;
import net.minecraft.world.inventory.MenuType;
import net.minecraft.world.item.*;
import net.minecraft.world.item.alchemy.Potion;
import net.minecraft.world.item.alchemy.Potions;
import net.minecraft.world.item.component.ItemContainerContents;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.SoundType;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.StateDefinition;
import net.minecraft.world.level.block.state.properties.IntegerProperty;
import net.minecraft.world.level.BlockGetter;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.BlockHitResult;
import net.minecraft.world.phys.shapes.BooleanOp;
import net.minecraft.world.phys.shapes.CollisionContext;
import net.minecraft.world.phys.shapes.Shapes;
import net.minecraft.world.phys.shapes.VoxelShape;
import net.neoforged.bus.api.IEventBus;
import net.neoforged.neoforge.common.NeoForge;
import net.neoforged.neoforge.event.brewing.RegisterBrewingRecipesEvent;
import net.neoforged.neoforge.event.entity.living.LivingEntityUseItemEvent;
import net.neoforged.neoforge.event.entity.living.LivingHealEvent;
import net.neoforged.neoforge.event.entity.living.LivingIncomingDamageEvent;
import net.neoforged.neoforge.event.entity.player.ItemTooltipEvent;
import net.neoforged.neoforge.event.entity.player.PlayerInteractEvent;
import net.neoforged.neoforge.event.tick.PlayerTickEvent;
import net.neoforged.neoforge.registries.DeferredHolder;
import net.neoforged.neoforge.registries.DeferredRegister;

/**
 * Alchemy, second pass. Five afflictions answer the three pacts' tools (Bleeding, Silver Poison,
 * Garlic Burn, Blood Fever, Moon Madness) and each has a cure that milk does not replace. Adds the
 * brewing stand variants (long and strong potions, tipped arrows and lingering bottles follow from
 * the potions), the garlic and wolfsbane flasks, the three Gehena-tier brews, the Alchemist's
 * Satchel and the Cauldron of Blood. Every drinkable of the three schools has a Blood Level gate
 * (see {@link #GATE}) so the ladder of docs/BALANCE.md also governs the shelf.
 */
final class Brews {
  static final DeferredRegister<MobEffect> EFFECTS = DeferredRegister.create(Registries.MOB_EFFECT, "noctis");
  static final DeferredRegister<Potion> POTIONS = DeferredRegister.create(Registries.POTION, "noctis");
  static final DeferredRegister.Blocks BLOCKS = DeferredRegister.createBlocks("noctis");

  // ------------------------------------------------------------------ afflictions
  static class Affliction extends MobEffect {
    final String id;
    final int interval;

    Affliction(String id, int color, int interval) {
      super(MobEffectCategory.HARMFUL, color);
      this.id = id;
      this.interval = interval;
    }

    @Override
    public boolean shouldApplyEffectTickThisTick(int duration, int amplifier) {
      return duration % interval == 0;
    }

    @Override
    public boolean applyEffectTick(ServerLevel level, LivingEntity e, int amp) {
      switch (id) {
        case "bleeding" -> {
          e.hurtServer(level, level.damageSources().magic(), 1f + amp * .5f);
          level.sendParticles(new DustParticleOptions(0xa01020, 1f), e.getX(), e.getY() + e.getBbHeight() * .6, e.getZ(), 4, .2, .3, .2, 0);
        }
        case "silver_poison" -> {
          if (Alchemy.vampire(e) || Alchemy.werewolf(e)) {
            e.hurtServer(level, level.damageSources().magic(), 1f + amp);
            level.sendParticles(ParticleTypes.WHITE_ASH, e.getX(), e.getY() + 1, e.getZ(), 6, .3, .4, .3, .01);
          }
        }
        case "garlic_burn" -> {
          if (Alchemy.vampire(e)) {
            e.hurtServer(level, level.damageSources().magic(), 1.5f + amp);
            level.sendParticles(ParticleTypes.SMOKE, e.getX(), e.getY() + 1, e.getZ(), 6, .3, .4, .3, .02);
          }
        }
        case "moon_madness" -> {
          if (e.getRandom().nextInt(3) == 0) e.addEffect(new MobEffectInstance(MobEffects.NAUSEA, 80, 0, false, false, false));
        }
        default -> {}
      }
      return true;
    }
  }

  static DeferredHolder<MobEffect, MobEffect> affliction(String id, int color, int interval, java.util.function.UnaryOperator<MobEffect> mods) {
    return EFFECTS.register(id, () -> mods.apply(new Affliction(id, color, interval)));
  }

  static final DeferredHolder<MobEffect, MobEffect> BLEEDING = affliction("bleeding", 0xa01020, 20, e -> e);
  static final DeferredHolder<MobEffect, MobEffect> SILVER_POISON = affliction("silver_poison", 0xc2ccda, 30,
      e -> e.addAttributeModifier(Attributes.ATTACK_DAMAGE, Alchemy.key("effect.silver_poison"), -2, AttributeModifier.Operation.ADD_VALUE)
          .addAttributeModifier(Attributes.MOVEMENT_SPEED, Alchemy.key("effect.silver_poison_slow"), -.1, AttributeModifier.Operation.ADD_MULTIPLIED_TOTAL));
  static final DeferredHolder<MobEffect, MobEffect> GARLIC_BURN = affliction("garlic_burn", 0xe8e0b8, 20, e -> e);
  static final DeferredHolder<MobEffect, MobEffect> BLOOD_FEVER = affliction("blood_fever", 0x7a1830, 100,
      e -> e.addAttributeModifier(Attributes.ATTACK_DAMAGE, Alchemy.key("effect.blood_fever"), -.2, AttributeModifier.Operation.ADD_MULTIPLIED_TOTAL)
          .addAttributeModifier(Attributes.MOVEMENT_SPEED, Alchemy.key("effect.blood_fever_slow"), -.1, AttributeModifier.Operation.ADD_MULTIPLIED_TOTAL));
  static final DeferredHolder<MobEffect, MobEffect> MOON_MADNESS = affliction("moon_madness", 0x8a96d8, 60, e -> e);
  static final String[] AFFLICTIONS = {"bleeding", "silver_poison", "garlic_burn", "blood_fever", "moon_madness"};

  /** Which afflictions a cure item lifts. Milk lifts none of them. */
  static final Map<String, List<Holder<MobEffect>>> CURES = new LinkedHashMap<>();

  static void afflict(LivingEntity target, Holder<MobEffect> effect, int ticks, int amp) {
    var old = target.getEffect(effect);
    if (old != null && old.getAmplifier() >= amp && old.getDuration() > ticks) return;
    target.addEffect(new MobEffectInstance(effect, ticks, amp, false, true, true));
  }

  // ------------------------------------------------------------------ potions
  record Brew(String id, Holder<MobEffect> effect, int ticks, int longTicks, int strongTicks, String ingredient, boolean longer, boolean strong) {}

  static final List<Brew> BREWS = new ArrayList<>();
  static final Map<String, DeferredHolder<Potion, Potion>> POTION = new LinkedHashMap<>();

  static void brew(String id, Holder<MobEffect> effect, int ticks, int longTicks, int strongTicks, boolean longer, boolean strong, String ingredient) {
    BREWS.add(new Brew(id, effect, ticks, longTicks, strongTicks, ingredient, longer, strong));
    POTION.put(id, POTIONS.register(id, () -> new Potion(id, new MobEffectInstance(effect, ticks))));
    if (longer) POTION.put("long_" + id, POTIONS.register("long_" + id, () -> new Potion(id, new MobEffectInstance(effect, longTicks))));
    if (strong) POTION.put("strong_" + id, POTIONS.register("strong_" + id, () -> new Potion(id, new MobEffectInstance(effect, strongTicks, 1))));
  }

  static {
    // The four brews of the first pass get long variants; their base potions stay in Alchemy.
    for (var b : new Object[][] {{"garlic_ward", Alchemy.GARLIC_WARD, 9600}, {"bane", Alchemy.BANE, 900}, {"owlsight", Alchemy.OWLSIGHT, 9600}, {"barkskin", Alchemy.BARKSKIN, 7200}}) {
      String id = (String) b[0];
      var effect = (Holder<MobEffect>) b[1];
      int ticks = (int) b[2];
      POTION.put("long_" + id, POTIONS.register("long_" + id, () -> new Potion(id, new MobEffectInstance(effect, ticks))));
    }
    POTION.put("strong_barkskin", POTIONS.register("strong_barkskin", () -> new Potion("barkskin", new MobEffectInstance(Alchemy.BARKSKIN, 3600, 1))));
    brew("moonfury", Alchemy.MOONFURY, 3600, 9600, 1800, true, true, "moonpetal");
    brew("silver_poison", SILVER_POISON, 450, 900, 300, true, true, "silver_ingot");
    brew("bleeding", BLEEDING, 400, 800, 200, true, true, "cursed_bone");
    brew("blood_fever", BLOOD_FEVER, 900, 1800, 900, false, false, "grave_dust");
    brew("moon_madness", MOON_MADNESS, 600, 1200, 600, false, false, "moonpetal");
  }

  static void brewing(RegisterBrewingRecipesEvent e) {
    var b = e.getBuilder();
    b.addMix(Alchemy.P_GARLIC, Items.REDSTONE, POTION.get("long_garlic_ward"));
    b.addMix(Alchemy.P_BANE, Items.REDSTONE, POTION.get("long_bane"));
    b.addMix(Alchemy.P_OWLSIGHT, Items.REDSTONE, POTION.get("long_owlsight"));
    b.addMix(Alchemy.P_BARKSKIN, Items.REDSTONE, POTION.get("long_barkskin"));
    b.addMix(Alchemy.P_BARKSKIN, Items.GLOWSTONE_DUST, POTION.get("strong_barkskin"));
    for (var br : BREWS) {
      var base = POTION.get(br.id);
      if (br.id.equals("moon_madness")) b.addMix(Alchemy.P_BANE, Foundry.item("moonpetal"), base);
      else b.addMix(Potions.AWKWARD, Foundry.item(br.ingredient), base);
      if (br.longer) b.addMix(base, Items.REDSTONE, POTION.get("long_" + br.id));
      if (br.strong) b.addMix(base, Items.GLOWSTONE_DUST, POTION.get("strong_" + br.id));
    }
  }

  // ------------------------------------------------------------------ the ladder
  /** Blood Level that opens each Noctis consumable (docs/BALANCE.md ladder). */
  static final Map<String, Integer> GATE = new HashMap<>();

  static {
    for (String id : new String[] {"vintage_noble", "sigil_mist", "beast_draught", "barkskin_salve", "fetish_wolf", "rootstone", "mender_decoction", "owlsight_decoction", "garlic_decoction", "vampire_oil", "beast_oil", "necrophage_oil", "silver_dust_bomb", "garlic_flask", "wolfsbane_flask"})
      GATE.put(id, 8);
    for (String id : new String[] {"vintage_eclipse", "sigil_bats", "moon_draught", "wildheart_salve", "fetish_stag", "spiritstone", "dancing_star", "moon_dust"}) GATE.put(id, 18);
    for (String id : new String[] {"vintage_mist", "fetish_bear", "stormheart_decoction", "samum"}) GATE.put(id, 28);
    GATE.put("vintage_sire", 40);
    GATE.put("void_oil", 50);
    for (String id : new String[] {"royal_vintage", "elder_draught", "eternal_decoction"}) GATE.put(id, 55);
  }

  static void gate(PlayerInteractEvent.RightClickItem e) {
    if (!(e.getEntity() instanceof ServerPlayer p) || Polish.creative(p)) return;
    var need = GATE.get(Runes.key(e.getItemStack()));
    if (need == null || get(p, "path") == 0 || Web.level(p) >= need) return;
    e.setCanceled(true);
    e.setCancellationResult(InteractionResult.FAIL);
    say(p, T.tr("§7%s answers at Blood Level %s. You are %s.", e.getItemStack().getHoverName(), need, Web.level(p)));
  }

  // ------------------------------------------------------------------ items
  static class Cure extends Item {
    final String id;

    Cure(Properties p, String id) {
      super(p);
      this.id = id;
    }

    @Override
    public InteractionResult use(Level level, Player user, InteractionHand hand) {
      if (!(user instanceof ServerPlayer p)) return InteractionResult.SUCCESS;
      boolean any = false;
      for (var effect : CURES.getOrDefault(id, List.of()))
        if (p.hasEffect(effect)) {
          p.removeEffect(effect);
          any = true;
        }
      if (id.equals("antivenom_vial")) any |= p.removeEffect(MobEffects.POISON);
      if (!any) {
        say(p, T.tr("§7Nothing ails you that this cure answers."));
        return InteractionResult.FAIL;
      }
      p.level().playSound(null, p.blockPosition(), SoundEvents.GENERIC_DRINK.value(), SoundSource.PLAYERS, 1, 1.2f);
      p.level().sendParticles(ParticleTypes.HAPPY_VILLAGER, p.getX(), p.getY() + 1, p.getZ(), 10, .3, .5, .3, 0);
      say(p, T.tr("§a%s • cured", p.getItemInHand(hand).getHoverName()));
      Foundry.consume(p, p.getItemInHand(hand));
      if (!p.isCreative()) Foundry.reward(p, Items.GLASS_BOTTLE);
      Deeds.award(p, "cure");
      return InteractionResult.SUCCESS;
    }
  }

  /** The three Gehena-tier brews. Same toxicity rules as the first pass. */
  static class Elder extends Item {
    final String id;

    Elder(Properties p, String id) {
      super(p);
      this.id = id;
    }

    @Override
    public InteractionResult use(Level level, Player user, InteractionHand hand) {
      if (!(user instanceof ServerPlayer p)) return InteractionResult.SUCCESS;
      int need = switch (id) {
        case "royal_vintage" -> 1;
        case "elder_draught" -> 2;
        default -> 3;
      };
      if (get(p, "path") != need) {
        say(p, T.tr(new String[] {"", T.n("§7Only the dead can stomach a Royal Vintage."), T.n("§7Only a werewolf can hold an Elder Draught."), T.n("§7Only a hunter can bear an Eternal Decoction.")}[need]));
        return InteractionResult.FAIL;
      }
      if (id.equals("eternal_decoction")) {
        int cap = 100 + (Bloodline.is(p, Bloodline.ARCANUM) ? 40 : 0);
        if (get(p, "tox") + 50 > cap) {
          say(p, T.tr("§2Toxicity would exceed your tolerance (%s / %s).", get(p, "tox"), cap));
          return InteractionResult.FAIL;
        }
        put(p, "tox", get(p, "tox") + 50);
      }
      switch (id) {
        case "royal_vintage" -> {
          buff(p, Alchemy.BLOODLUST, 6000, 0);
          buff(p, Alchemy.CRIMSON_VIGOR, 6000, 0);
          buff(p, MobEffects.REGENERATION, 300, 1);
          p.heal(10);
        }
        case "elder_draught" -> {
          buff(p, Alchemy.BEAST_STRENGTH, 6000, 0);
          buff(p, Alchemy.MOONFURY, 6000, 0);
          buff(p, Alchemy.BARKSKIN, 6000, 0);
        }
        default -> {
          buff(p, Alchemy.STORMHEART, 4800, 0);
          buff(p, Alchemy.OWLSIGHT, 4800, 0);
          buff(p, MobEffects.NIGHT_VISION, 4800, 0);
        }
      }
      p.level().playSound(null, p.blockPosition(), SoundEvents.GENERIC_DRINK.value(), SoundSource.PLAYERS, 1, .7f);
      Foundry.consume(p, p.getItemInHand(hand));
      if (!p.isCreative()) Foundry.reward(p, Items.GLASS_BOTTLE);
      Deeds.award(p, "elder_brew");
      return InteractionResult.SUCCESS;
    }
  }

  /** Thrown flasks that fill the air with a ward: garlic against vampires, wolfsbane against werewolves. */
  static class Flask extends Item {
    final String id;

    Flask(Properties p, String id) {
      super(p);
      this.id = id;
    }

    @Override
    public InteractionResult use(Level level, Player user, InteractionHand hand) {
      if (!(user instanceof ServerPlayer p)) return InteractionResult.SUCCESS;
      var stack = p.getItemInHand(hand);
      if (p.getCooldowns().isOnCooldown(stack)) return InteractionResult.FAIL;
      p.getCooldowns().addCooldown(stack, 40);
      var l = p.level();
      var at = Alchemy.aim(p, 12);
      boolean garlic = id.equals("garlic_flask");
      l.playSound(null, BlockPos.containing(at), SoundEvents.SPLASH_POTION_BREAK, SoundSource.PLAYERS, 1, garlic ? 1.1f : .8f);
      l.sendParticles(new DustParticleOptions(garlic ? 0xf0ead0 : 0x6a8aff, 1.6f), at.x, at.y + .6, at.z, 60, 1.6, .7, 1.6, 0);
      l.sendParticles(garlic ? ParticleTypes.CLOUD : ParticleTypes.END_ROD, at.x, at.y + .6, at.z, 24, 1.4, .6, 1.4, .02);
      for (var m : l.getEntitiesOfClass(LivingEntity.class, new AABB(at, at).inflate(4, 2, 4), x -> x != p)) {
        if (garlic && Alchemy.vampire(m)) afflict(m, GARLIC_BURN, 240, 0);
        if (!garlic && Alchemy.werewolf(m)) {
          afflict(m, MOON_MADNESS, 240, 0);
          afflict(m, Alchemy.BANE, 240, 0);
        }
      }
      Foundry.consume(p, stack);
      return InteractionResult.SUCCESS;
    }
  }

  // ------------------------------------------------------------------ satchel
  /** A one-row bag for bottles. Opens with use; the contents live in the item's container component. */
  static class Satchel extends Item {
    Satchel(Properties p) {
      super(p);
    }

    @Override
    public InteractionResult use(Level level, Player user, InteractionHand hand) {
      if (!(user instanceof ServerPlayer p)) return InteractionResult.SUCCESS;
      var stack = p.getItemInHand(hand);
      var bag = new Bag(stack, p, hand);
      p.openMenu(new SimpleMenuProvider((id, inv, pl) -> new ChestMenu(MenuType.GENERIC_9x1, id, inv, bag, 1), stack.getHoverName()));
      return InteractionResult.SUCCESS;
    }
  }

  static class Bag extends SimpleContainer {
    final ItemStack stack;
    final Player owner;
    final InteractionHand hand;

    Bag(ItemStack stack, Player owner, InteractionHand hand) {
      super(9);
      this.stack = stack;
      this.owner = owner;
      this.hand = hand;
      var contents = stack.getOrDefault(DataComponents.CONTAINER, ItemContainerContents.EMPTY);
      contents.copyInto(getItems());
    }

    @Override
    public boolean canPlaceItem(int slot, ItemStack s) {
      return carriable(s);
    }

    @Override
    public void setChanged() {
      super.setChanged();
      stack.set(DataComponents.CONTAINER, ItemContainerContents.fromItems(List.copyOf(getItems())));
    }

    @Override
    public boolean stillValid(Player p) {
      return p == owner && p.getItemInHand(hand) == stack;
    }
  }

  static boolean carriable(ItemStack s) {
    if (s.isEmpty()) return false;
    var item = s.getItem();
    if (item == Items.POTION || item == Items.SPLASH_POTION || item == Items.LINGERING_POTION || item == Items.GLASS_BOTTLE || item == Items.HONEY_BOTTLE) return true;
    String id = Runes.key(s);
    if (id.equals("alchemist_satchel")) return false;
    for (var r : Alchemy.RECIPES) if (r.result().equals(id)) return true;
    return id.equals("blood_vial") || id.equals("ichor") || id.endsWith("_flask") || CURES.containsKey(id) || id.equals("royal_vintage") || id.equals("elder_draught") || id.equals("eternal_decoction");
  }

  // ------------------------------------------------------------------ cauldron of blood
  static class BloodCauldron extends Block {
    static final IntegerProperty LEVEL = IntegerProperty.create("level", 0, 3);
    static final VoxelShape INSIDE = Block.box(2, 4, 2, 14, 16, 14);
    static final VoxelShape SHAPE = Shapes.join(Shapes.block(), Shapes.or(Block.box(0, 0, 4, 16, 3, 12), Block.box(4, 0, 0, 12, 3, 16), Block.box(2, 0, 2, 14, 3, 14), INSIDE), BooleanOp.ONLY_FIRST);

    BloodCauldron(Properties p) {
      super(p);
      registerDefaultState(stateDefinition.any().setValue(LEVEL, 0));
    }

    @Override
    protected void createBlockStateDefinition(StateDefinition.Builder<Block, BlockState> b) {
      b.add(LEVEL);
    }

    @Override
    protected VoxelShape getShape(BlockState s, BlockGetter l, BlockPos pos, CollisionContext c) {
      return SHAPE;
    }

    @Override
    protected VoxelShape getInteractionShape(BlockState s, BlockGetter l, BlockPos pos) {
      return INSIDE;
    }

    @Override
    protected InteractionResult useItemOn(ItemStack stack, BlockState state, Level level, BlockPos pos, Player player, InteractionHand hand, BlockHitResult hit) {
      int fill = state.getValue(LEVEL);
      if (stack.is(Foundry.item("blood_vial")) && fill < 3) {
        if (!level.isClientSide()) {
          level.setBlockAndUpdate(pos, state.setValue(LEVEL, fill + 1));
          if (!player.isCreative()) {
            stack.shrink(1);
            player.getInventory().placeItemBackInInventory(new ItemStack(Items.GLASS_BOTTLE));
          }
          level.playSound(null, pos, SoundEvents.BOTTLE_EMPTY, SoundSource.BLOCKS, 1, .7f);
        }
        return InteractionResult.SUCCESS;
      }
      if (stack.is(Items.GLASS_BOTTLE) && fill > 0) {
        if (!level.isClientSide()) {
          level.setBlockAndUpdate(pos, state.setValue(LEVEL, fill - 1));
          if (!player.isCreative()) {
            stack.shrink(1);
            player.getInventory().placeItemBackInInventory(new ItemStack(Foundry.item("blood_vial")));
          }
          level.playSound(null, pos, SoundEvents.BOTTLE_FILL, SoundSource.BLOCKS, 1, .7f);
        }
        return InteractionResult.SUCCESS;
      }
      return InteractionResult.TRY_WITH_EMPTY_HAND;
    }

    @Override
    protected InteractionResult useWithoutItem(BlockState state, Level level, BlockPos pos, Player player, BlockHitResult hit) {
      if (player instanceof ServerPlayer p)
        say(p, T.tr("§4Cauldron of Blood §7• %s / 3 vials. Add Blood Vials, take them back with Glass Bottles.", state.getValue(LEVEL)));
      return InteractionResult.SUCCESS;
    }

    @Override
    protected boolean hasAnalogOutputSignal(BlockState state) {
      return true;
    }

    @Override
    protected int getAnalogOutputSignal(BlockState state, Level level, BlockPos pos, net.minecraft.core.Direction dir) {
      return state.getValue(LEVEL) * 5;
    }

    @Override
    public void animateTick(BlockState state, Level level, BlockPos pos, RandomSource r) {
      if (state.getValue(LEVEL) > 0 && r.nextInt(6) == 0)
        level.addParticle(new DustParticleOptions(0x8a0f22, 1f), pos.getX() + .25 + r.nextDouble() * .5, pos.getY() + .3125 + state.getValue(LEVEL) * .1875, pos.getZ() + .25 + r.nextDouble() * .5, 0, .02, 0);
    }
  }

  // ------------------------------------------------------------------ events
  /** Afflictions that milk must not wipe: remembered at the sip and restored the next second. */
  static final Map<UUID, List<MobEffectInstance>> KEPT = new HashMap<>();

  static void sip(LivingEntityUseItemEvent.Finish e) {
    if (!(e.getEntity() instanceof ServerPlayer p)) return;
    var item = e.getItem();
    if (item.is(Items.MILK_BUCKET)) {
      var keep = new ArrayList<MobEffectInstance>();
      for (var inst : p.getActiveEffects()) for (String a : AFFLICTIONS) if (inst.getEffect().is(Alchemy.key(a))) keep.add(new MobEffectInstance(inst));
      if (!keep.isEmpty()) KEPT.put(p.getUUID(), keep);
    }
    if (item.is(Items.HONEY_BOTTLE)) p.removeEffect(BLEEDING);
    if (item.is(Foundry.item("garlic")) && get(p, "path") == 1) afflict(p, GARLIC_BURN, 300, 0);
    if (item.is(Foundry.item("nightshade")) && get(p, "path") == 1) afflict(p, BLOOD_FEVER, 600, 0);
  }

  static void tick(PlayerTickEvent.Post e) {
    if (!(e.getEntity() instanceof ServerPlayer p)) return;
    var kept = KEPT.get(p.getUUID());
    if (kept != null && p.tickCount % 5 == 0) {
      for (var inst : kept) if (!p.hasEffect(inst.getEffect())) p.addEffect(inst);
      KEPT.remove(p.getUUID());
    }
  }

  static void heal(LivingHealEvent e) {
    var l = e.getEntity();
    if (l.hasEffect(SILVER_POISON) && (Alchemy.vampire(l) || Alchemy.werewolf(l))) e.setCanceled(true);
    else if (l.hasEffect(BLOOD_FEVER)) e.setAmount(e.getAmount() * .5f);
  }

  /** Silver weapons poison the night folk; the plague mobs give vampires Blood Fever. */
  static void struck(LivingIncomingDamageEvent e) {
    var target = e.getEntity();
    if (target.level().isClientSide()) return;
    var src = e.getSource().getEntity();
    if (src instanceof LivingEntity att) {
      var held = att.getMainHandItem();
      boolean silver = held.is(Foundry.item("silver_brand"));
      if (silver && (Alchemy.vampire(target) || Alchemy.werewolf(target))) afflict(target, SILVER_POISON, 160, 0);
      var type = net.minecraft.core.registries.BuiltInRegistries.ENTITY_TYPE.getKey(att.getType());
      if ("noctis".equals(type.getNamespace()) && Set.of("plague_zombie", "plague_doctor", "plague_hulk", "bloated_corpse").contains(type.getPath())
          && Alchemy.vampire(target) && att.getRandom().nextInt(3) == 0) afflict(target, BLOOD_FEVER, 400, 0);
    }
  }

  static void tooltip(ItemTooltipEvent e) {
    var id = Runes.key(e.getItemStack());
    var tip = e.getToolTip();
    if (CURES.containsKey(id)) {
      tip.add(T.tr(CURE_INFO.get(id)).withColor(0xa8a0b0));
      tip.add(T.tr("Drink to cure • milk does not").withStyle(net.minecraft.ChatFormatting.DARK_GRAY));
    }
    var need = GATE.get(id);
    if (need != null) tip.add(T.tr("Blood Level %s", need).withColor(0x8f8a98));
    if (id.equals("alchemist_satchel")) {
      tip.add(T.tr("Carries nine bottles, brews and vials.").withColor(0xa8a0b0));
      tip.add(T.tr("Use to open").withStyle(net.minecraft.ChatFormatting.DARK_GRAY));
    }
    if (id.equals("garlic_flask")) tip.add(T.tr("Thrown: vampires in the cloud suffer Garlic Burn for 12s.").withColor(0xa8a0b0));
    if (id.equals("wolfsbane_flask")) tip.add(T.tr("Thrown: werewolves in the cloud suffer Moon Madness and Bane for 12s.").withColor(0xa8a0b0));
    if (id.equals("blood_cauldron")) tip.add(T.tr("Stores up to three Blood Vials. Redstone reads the level.").withColor(0xa8a0b0));
  }

  static final Map<String, String> CURE_INFO = new LinkedHashMap<>();

  // ------------------------------------------------------------------ registration
  static void init(IEventBus bus) {
    EFFECTS.register(bus);
    POTIONS.register(bus);
    BLOCKS.register(bus);
    CURES.put("antivenom_vial", List.of(SILVER_POISON, BLEEDING));
    CURES.put("rosewater_vial", List.of(GARLIC_BURN));
    CURES.put("feverfew_tincture", List.of(BLOOD_FEVER, MOON_MADNESS));
    CURE_INFO.put("antivenom_vial", T.n("Cures Silver Poison, Bleeding and Poison."));
    CURE_INFO.put("rosewater_vial", T.n("Cures Garlic Burn."));
    CURE_INFO.put("feverfew_tincture", T.n("Cures Blood Fever and Moon Madness."));
    for (var id : CURES.keySet()) Foundry.items.put(id, ITEMS.registerItem(id, p -> new Cure(p.stacksTo(8), id)));
    for (String id : new String[] {"garlic_flask", "wolfsbane_flask"})
      Foundry.items.put(id, ITEMS.registerItem(id, p -> new Flask(p.stacksTo(16), id)));
    for (String id : new String[] {"royal_vintage", "elder_draught", "eternal_decoction"})
      Foundry.items.put(id, ITEMS.registerItem(id, p -> new Elder(p.stacksTo(4).rarity(Rarity.RARE), id)));
    Foundry.items.put("alchemist_satchel", ITEMS.registerItem("alchemist_satchel", p -> new Satchel(p.stacksTo(1).component(DataComponents.CONTAINER, ItemContainerContents.EMPTY))));
    var cauldron = BLOCKS.registerBlock("blood_cauldron", BloodCauldron::new, p -> p.strength(2f).noOcclusion().sound(SoundType.METAL).requiresCorrectToolForDrops());
    Foundry.items.put("blood_cauldron", ITEMS.registerSimpleBlockItem("blood_cauldron", cauldron));
    // The Gehena brews are station recipes so the Codex and JEI list them with the rest.
    Alchemy.r(Alchemy.Station.HEMOMANCY, "royal_vintage", 1, "Bloodlust, Crimson Vigor and Regeneration for 5 minutes, and 5 hearts of healing. Vampires only. Blood Level 55.", "noctis:ichor", "noctis:blood_vial", "noctis:royal_garnet", "noctis:hemolite");
    Alchemy.r(Alchemy.Station.CAULDRON, "elder_draught", 1, "Beast Strength, Moonfury and Barkskin together for 5 minutes. Werewolves only. Blood Level 55.", "noctis:moonpetal", "noctis:mandrake", "noctis:iolite", "minecraft:water_bucket");
    Alchemy.r(Alchemy.Station.BENCH, "eternal_decoction", 1, "Stormheart, Owlsight and night vision for 4 minutes. Hunters only. Toxicity 50. Blood Level 55.", "noctis:nightshade", "noctis:wolfsbane", "noctis:eclipse_shard", "minecraft:potion");
    Alchemy.r(Alchemy.Station.BENCH, "garlic_flask", 2, "Flask: a garlic cloud that gives vampires Garlic Burn for 12 seconds.", "noctis:garlic", "noctis:garlic", "minecraft:gunpowder", "minecraft:glass_bottle");
    Alchemy.r(Alchemy.Station.BENCH, "wolfsbane_flask", 2, "Flask: a wolfsbane cloud that gives werewolves Moon Madness and Bane for 12 seconds.", "noctis:wolfsbane", "noctis:wolfsbane", "minecraft:gunpowder", "minecraft:glass_bottle");
    var events = NeoForge.EVENT_BUS;
    events.addListener(Brews::brewing);
    events.addListener(Brews::gate);
    events.addListener(Brews::sip);
    events.addListener(net.neoforged.neoforge.event.tick.PlayerTickEvent.Post.class, Perf.w("Brews.tick", Brews::tick));
    events.addListener(Brews::heal);
    events.addListener(Brews::struck);
    events.addListener(Brews::tooltip);
  }
}
