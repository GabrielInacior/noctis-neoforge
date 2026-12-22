package br.noctis;

import static br.noctis.Noctis.*;

import java.util.*;
import java.util.function.Predicate;
import java.util.function.Supplier;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Holder;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.core.registries.Registries;
import net.minecraft.network.chat.Component;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.world.Container;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.InteractionResult;
import net.minecraft.world.SimpleContainer;
import net.minecraft.world.SimpleMenuProvider;
import net.minecraft.world.entity.player.Inventory;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.inventory.AbstractContainerMenu;
import net.minecraft.world.inventory.ContainerLevelAccess;
import net.minecraft.world.inventory.DataSlot;
import net.minecraft.world.inventory.MenuType;
import net.minecraft.world.inventory.Slot;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.enchantment.Enchantment;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.SoundType;
import net.neoforged.bus.api.IEventBus;
import net.neoforged.neoforge.common.NeoForge;
import net.neoforged.neoforge.common.extensions.IMenuTypeExtension;
import net.neoforged.neoforge.event.entity.player.PlayerInteractEvent;
import net.neoforged.neoforge.registries.DeferredRegister;

/**
 * The two workstations of the polish pass.
 *
 * <p>The Runeforge (block from the first pass) now opens a real screen: gear, three rune slots and a
 * catalyst slot. Socket, replace, extract and merge each have a button; the screen previews what the
 * button will do and the server validates it again. Rules: one rune of each kind per item; a clan rune
 * only goes into gear of its pact; extracting or replacing costs an Ichor and returns the rune at the
 * quality it had; three runes of one kind and quality merge into one of the next (Cracked to Plain is
 * free, Plain to Flawless costs an Ichor, Flawless to Radiant an Eclipse Shard). Nothing is ever
 * duplicated: every action consumes exactly what it names.
 *
 * <p>The Sanguine Anvil applies a Noctis enchantment for Blood Vials and Ichor, gated by Blood Level
 * (level I 8, II 18, III 28, IV 40, V 50), so enchantments are reachable without luck and books in
 * loot remain the shortcut.
 */
final class Forge {
  static final DeferredRegister<MenuType<?>> MENUS = DeferredRegister.create(Registries.MENU, "noctis");
  static final DeferredRegister.Blocks BLOCKS = DeferredRegister.createBlocks("noctis");
  static final Supplier<MenuType<RuneMenu>> RUNE_MENU = MENUS.register("runeforge", () -> IMenuTypeExtension.create((id, inv, buf) -> new RuneMenu(id, inv, ContainerLevelAccess.NULL)));
  static final Supplier<MenuType<AnvilMenu>> ANVIL_MENU = MENUS.register("sanguine_anvil", () -> IMenuTypeExtension.create((id, inv, buf) -> new AnvilMenu(id, inv, ContainerLevelAccess.NULL)));

  /** Blood Level for an enchantment level (index level - 1). */
  static final int[] GATE = {8, 18, 28, 40, 50};

  record Plan(boolean ok, Component text, Component cost) {
    static Plan no(Component t) {
      return new Plan(false, t, Component.empty());
    }

    static Plan yes(Component t, Component cost) {
      return new Plan(true, t, cost);
    }
  }

  static class FSlot extends Slot {
    final Predicate<ItemStack> ok;

    FSlot(Container c, int i, int x, int y, Predicate<ItemStack> ok) {
      super(c, i, x, y);
      this.ok = ok;
    }

    @Override
    public boolean mayPlace(ItemStack s) {
      return ok.test(s);
    }
  }

  // ------------------------------------------------------------------ runeforge
  static final int GEAR = 0, CATALYST = 4;
  static final int BTN_SOCKET = 0, BTN_EXTRACT = 1, BTN_REPLACE = 4, BTN_MERGE = 7;

  static class RuneMenu extends AbstractContainerMenu {
    final ContainerLevelAccess access;
    final Player player;
    final Container box = new SimpleContainer(5) {
      @Override
      public void setChanged() {
        super.setChanged();
        slotsChanged(this);
      }
    };

    RuneMenu(int id, Inventory inv, ContainerLevelAccess access) {
      super(RUNE_MENU.get(), id);
      this.access = access;
      player = inv.player;
      addSlot(new FSlot(box, 0, 40, 22, s -> Runes.sockets(s) > 0));
      for (int i = 1; i <= 3; i++) addSlot(new FSlot(box, i, 80 + (i - 1) * 22, 22, s -> Runes.rune(s) >= 0));
      addSlot(new FSlot(box, 4, 174, 22, s -> s.is(Foundry.item("ichor")) || s.is(Foundry.item("eclipse_shard"))));
      for (int r = 0; r < 3; r++) for (int c = 0; c < 9; c++) addSlot(new Slot(inv, c + r * 9 + 9, 36 + c * 18, 146 + r * 18));
      for (int c = 0; c < 9; c++) addSlot(new Slot(inv, c, 36 + c * 18, 204));
    }

    ItemStack gear() {
      return box.getItem(GEAR);
    }

    int entryAt(int slot) {
      var s = box.getItem(slot);
      int r = Runes.rune(s);
      return r < 0 ? -1 : Runes.entry(r, Runes.quality(s));
    }

    boolean catalyst(net.minecraft.world.item.Item item) {
      return box.getItem(CATALYST).is(item);
    }

    /** What a button would do right now. Both sides ask; only the server acts. */
    Plan plan(int button) {
      var gear = gear();
      var list = new ArrayList<>(Runes.runes(gear));
      int max = Runes.sockets(gear);
      boolean ichor = catalyst(Foundry.item("ichor"));
      if (button == BTN_MERGE) return merge();
      if (max == 0) return Plan.no(T.tr("§7Put socketed gear in the first slot."));
      if (button == BTN_SOCKET || button >= BTN_REPLACE) {
        int in = entryAt(1);
        if (in < 0) return Plan.no(T.tr("§7Put the rune to set in the first rune slot."));
        int rune = Runes.idOf(in);
        var def = Runes.ALL[rune];
        if ((def.line() >= 0 || def.pact() > 0) && Exclusive.pactOf(gear) != def.pact())
          return Plan.no(T.tr("§cThe rune of %s only goes into %s gear.", T.tr(def.name()), T.tr(Exclusive.NAMES[def.pact()])));
        if (def.line() >= 0 && Bloodline.lineOf(gear) >= 0 && Bloodline.lineOf(gear) != def.line())
          return Plan.no(T.tr("§cThe rune of %s only goes into the gear of %s.", T.tr(def.name()), Bloodline.LINES[def.line()].label()));
        int at = button == BTN_SOCKET ? list.size() : button - BTN_REPLACE;
        if (button == BTN_SOCKET) {
          if (list.size() >= max) return Plan.no(T.tr("§7Every socket is filled. Use Replace."));
        } else {
          if (at >= list.size()) return Plan.no(T.tr("§7That socket is empty."));
          if (!ichor) return Plan.no(T.tr("§7Replacing costs one Ichor in the catalyst slot."));
        }
        for (int i = 0; i < list.size(); i++) if (i != at && Runes.idOf(list.get(i)) == rune) return Plan.no(T.tr("§7Each rune may be set only once per item."));
        var cost = button == BTN_SOCKET ? Component.empty() : T.tr("Costs 1 Ichor, returns %s", Runes.fullName(list.get(at)));
        return Plan.yes(T.tr("Set %s in socket %s of %s", Runes.fullName(in), at + 1, max), cost);
      }
      int at = button - BTN_EXTRACT;
      if (at >= list.size()) return Plan.no(T.tr("§7That socket is empty."));
      if (!ichor) return Plan.no(T.tr("§7Extracting costs one Ichor in the catalyst slot."));
      return Plan.yes(T.tr("Pry %s from socket %s", Runes.fullName(list.get(at)), at + 1), T.tr("Costs 1 Ichor"));
    }

    Plan merge() {
      int a = entryAt(1), b = entryAt(2), c = entryAt(3);
      if (a < 0 || b < 0 || c < 0) return Plan.no(T.tr("§7Merging needs a rune in each of the three rune slots."));
      if (a != b || b != c) return Plan.no(T.tr("§7The three runes must be the same kind and quality."));
      int q = Runes.qualityOf(a), r = Runes.idOf(a);
      if (q == Runes.RADIANT) return Plan.no(T.tr("§7A Radiant rune cannot be improved."));
      int next = q == Runes.CRACKED ? Runes.PLAIN : q == Runes.PLAIN ? Runes.FLAWLESS : Runes.RADIANT;
      var need = q == Runes.CRACKED ? null : q == Runes.PLAIN ? Foundry.item("ichor") : Foundry.item("eclipse_shard");
      if (need != null && !catalyst(need))
        return Plan.no(q == Runes.PLAIN ? T.tr("§7Plain runes merge with one Ichor in the catalyst slot.") : T.tr("§7Flawless runes merge with one Eclipse Shard in the catalyst slot."));
      return Plan.yes(T.tr("Merge three into %s", Runes.fullName(Runes.entry(r, next))),
          need == null ? T.tr("No catalyst") : q == Runes.PLAIN ? T.tr("Costs 1 Ichor") : T.tr("Costs 1 Eclipse Shard"));
    }

    @Override
    public boolean clickMenuButton(Player pl, int button) {
      if (!(pl instanceof ServerPlayer p) || button < 0 || button > BTN_MERGE) return false;
      var plan = plan(button);
      if (!plan.ok()) {
        say(p, plan.text());
        return false;
      }
      var gear = gear();
      var list = new ArrayList<>(Runes.runes(gear));
      if (button == BTN_MERGE) {
        int a = entryAt(1);
        int q = Runes.qualityOf(a), r = Runes.idOf(a);
        int next = q == Runes.CRACKED ? Runes.PLAIN : q == Runes.PLAIN ? Runes.FLAWLESS : Runes.RADIANT;
        for (int i = 1; i <= 3; i++) box.getItem(i).shrink(1);
        if (q != Runes.CRACKED) box.getItem(CATALYST).shrink(1);
        var out = Runes.stack(r, next);
        if (box.getItem(1).isEmpty()) box.setItem(1, out);
        else if (!p.addItem(out)) p.drop(out, false);
        if (next == Runes.RADIANT) Deeds.award(p, "radiant");
      } else if (button == BTN_SOCKET) {
        list.add(entryAt(1));
        Runes.set(gear, list);
        box.getItem(1).shrink(1);
        Deeds.award(p, "rune");
        if (Runes.qualityOf(list.getLast()) == Runes.RADIANT) Deeds.award(p, "radiant");
      } else if (button >= BTN_REPLACE) {
        int at = button - BTN_REPLACE;
        int old = list.get(at);
        list.set(at, entryAt(1));
        Runes.set(gear, list);
        box.getItem(1).shrink(1);
        box.getItem(CATALYST).shrink(1);
        give(p, Runes.stack(Runes.idOf(old), Runes.qualityOf(old)));
      } else {
        int at = button - BTN_EXTRACT;
        int old = list.remove(at);
        Runes.set(gear, list);
        box.getItem(CATALYST).shrink(1);
        give(p, Runes.stack(Runes.idOf(old), Runes.qualityOf(old)));
      }
      box.setChanged();
      access.execute((level, pos) -> {
        level.playSound(null, pos, SoundEvents.SMITHING_TABLE_USE, SoundSource.BLOCKS, 1, 1.2f);
        if (level instanceof ServerLevel s) s.sendParticles(ParticleTypes.ENCHANT, pos.getX() + .5, pos.getY() + 1.1, pos.getZ() + .5, 30, .4, .4, .4, .6);
      });
      return true;
    }

    static void give(ServerPlayer p, ItemStack s) {
      if (!p.addItem(s)) p.drop(s, false);
    }

    @Override
    public ItemStack quickMoveStack(Player p, int index) {
      var slot = slots.get(index);
      if (!slot.hasItem()) return ItemStack.EMPTY;
      var stack = slot.getItem();
      var copy = stack.copy();
      if (index < 5) {
        if (!moveItemStackTo(stack, 5, 41, true)) return ItemStack.EMPTY;
      } else if (!moveItemStackTo(stack, 0, 5, false)) return ItemStack.EMPTY;
      if (stack.isEmpty()) slot.setByPlayer(ItemStack.EMPTY);
      else slot.setChanged();
      return copy;
    }

    @Override
    public void removed(Player p) {
      super.removed(p);
      access.execute((l, pos) -> clearContainer(p, box));
    }

    @Override
    public boolean stillValid(Player p) {
      return stillValid(access, p, ((net.minecraft.world.item.BlockItem) Foundry.item("runeforge")).getBlock());
    }
  }

  // ------------------------------------------------------------------ sanguine anvil
  record Offer(Holder<Enchantment> holder, int level, int vials, int ichor, int bloodLevel) {}

  /** The Noctis enchantments this stack could take next, in a stable order. */
  static List<Offer> offers(Level level, ItemStack stack) {
    var out = new ArrayList<Offer>();
    if (stack.isEmpty() || level == null) return out;
    var existing = stack.getEnchantments();
    var reg = level.registryAccess().lookupOrThrow(Registries.ENCHANTMENT);
    var all = new ArrayList<Holder.Reference<Enchantment>>();
    reg.listElements().forEach(all::add);
    all.sort(Comparator.comparing(h -> h.key().identifier().getPath()));
    for (var h : all) {
      if (!h.key().identifier().getNamespace().equals("noctis") || !h.value().isSupportedItem(stack)) continue;
      int have = existing.getLevel(h);
      if (have >= h.value().getMaxLevel() || have >= GATE.length) continue;
      boolean clash = false;
      for (var other : existing.keySet()) if (!other.equals(h) && !Enchantment.areCompatible(h, other)) clash = true;
      if (clash) continue;
      int target = have + 1;
      out.add(new Offer(h, target, 2 * target, target, GATE[target - 1]));
    }
    return out;
  }

  static class AnvilMenu extends AbstractContainerMenu {
    static final int PER_PAGE = 6;
    final ContainerLevelAccess access;
    final Player player;
    final DataSlot page = DataSlot.standalone();
    final Container box = new SimpleContainer(3) {
      @Override
      public void setChanged() {
        super.setChanged();
        slotsChanged(this);
      }
    };

    AnvilMenu(int id, Inventory inv, ContainerLevelAccess access) {
      super(ANVIL_MENU.get(), id);
      this.access = access;
      player = inv.player;
      addDataSlot(page);
      addSlot(new FSlot(box, 0, 40, 22, s -> s.isEnchantable() || !s.getEnchantments().isEmpty() || Runes.sockets(s) > 0 || s.getMaxDamage() > 0));
      addSlot(new FSlot(box, 1, 64, 22, s -> s.is(Foundry.item("blood_vial"))));
      addSlot(new FSlot(box, 2, 88, 22, s -> s.is(Foundry.item("ichor"))));
      for (int r = 0; r < 3; r++) for (int c = 0; c < 9; c++) addSlot(new Slot(inv, c + r * 9 + 9, 36 + c * 18, 146 + r * 18));
      for (int c = 0; c < 9; c++) addSlot(new Slot(inv, c, 36 + c * 18, 204));
    }

    List<Offer> offers() {
      return Forge.offers(player.level(), box.getItem(0));
    }

    /** Why this offer cannot be bought now, or null. */
    Component refusal(Offer o) {
      if (!Polish.creative(player)) {
        if (get(player, "path") == 0) return T.tr("§7Only a bound soul can feed the anvil.");
        if (Web.level(player) < o.bloodLevel()) return T.tr("§7Needs Blood Level %s", o.bloodLevel());
        if (box.getItem(1).getCount() < o.vials()) return T.tr("§7Needs %s Blood Vials", o.vials());
        if (box.getItem(2).getCount() < o.ichor()) return T.tr("§7Needs %s Ichor", o.ichor());
      }
      return null;
    }

    @Override
    public boolean clickMenuButton(Player pl, int button) {
      if (!(pl instanceof ServerPlayer p)) return false;
      var offers = offers();
      int pages = Math.max(1, (offers.size() + PER_PAGE - 1) / PER_PAGE);
      if (button == 6 || button == 7) {
        page.set(Math.floorMod(page.get() + (button == 7 ? 1 : -1), pages));
        return true;
      }
      int index = page.get() * PER_PAGE + button;
      if (button < 0 || button >= PER_PAGE || index >= offers.size()) return false;
      var o = offers.get(index);
      var why = refusal(o);
      if (why != null) {
        say(p, why);
        return false;
      }
      if (!Polish.creative(p)) {
        box.getItem(1).shrink(o.vials());
        box.getItem(2).shrink(o.ichor());
      }
      box.getItem(0).enchant(o.holder(), o.level());
      box.setChanged();
      access.execute((level, pos) -> {
        level.playSound(null, pos, SoundEvents.ANVIL_USE, SoundSource.BLOCKS, .8f, .7f);
        if (level instanceof ServerLevel s) s.sendParticles(ParticleTypes.DAMAGE_INDICATOR, pos.getX() + .5, pos.getY() + 1.1, pos.getZ() + .5, 12, .3, .3, .3, .1);
      });
      Deeds.award(p, "anvil");
      return true;
    }

    @Override
    public ItemStack quickMoveStack(Player p, int index) {
      var slot = slots.get(index);
      if (!slot.hasItem()) return ItemStack.EMPTY;
      var stack = slot.getItem();
      var copy = stack.copy();
      if (index < 3) {
        if (!moveItemStackTo(stack, 3, 39, true)) return ItemStack.EMPTY;
      } else if (!moveItemStackTo(stack, 0, 3, false)) return ItemStack.EMPTY;
      if (stack.isEmpty()) slot.setByPlayer(ItemStack.EMPTY);
      else slot.setChanged();
      return copy;
    }

    @Override
    public void removed(Player p) {
      super.removed(p);
      access.execute((l, pos) -> clearContainer(p, box));
    }

    @Override
    public boolean stillValid(Player p) {
      return stillValid(access, p, ANVIL_BLOCK.get());
    }
  }

  static net.neoforged.neoforge.registries.DeferredBlock<net.minecraft.world.level.block.Block> ANVIL_BLOCK;

  /** The block: an anvil-shaped altar that faces away from whoever set it down. */
  static class SanguineAnvil extends net.minecraft.world.level.block.Block {
    static final net.minecraft.world.level.block.state.properties.EnumProperty<net.minecraft.core.Direction> FACING =
        net.minecraft.world.level.block.HorizontalDirectionalBlock.FACING;
    static final net.minecraft.world.phys.shapes.VoxelShape BASE = net.minecraft.world.level.block.Block.box(2, 0, 2, 14, 4, 14);
    static final net.minecraft.world.phys.shapes.VoxelShape X_AXIS = net.minecraft.world.phys.shapes.Shapes.or(BASE,
        net.minecraft.world.level.block.Block.box(3, 4, 4, 13, 5, 12), net.minecraft.world.level.block.Block.box(4, 5, 6, 12, 10, 10),
        net.minecraft.world.level.block.Block.box(0, 10, 3, 16, 16, 13));
    static final net.minecraft.world.phys.shapes.VoxelShape Z_AXIS = net.minecraft.world.phys.shapes.Shapes.or(BASE,
        net.minecraft.world.level.block.Block.box(4, 4, 3, 12, 5, 13), net.minecraft.world.level.block.Block.box(6, 5, 4, 10, 10, 12),
        net.minecraft.world.level.block.Block.box(3, 10, 0, 13, 16, 16));

    SanguineAnvil(Properties p) {
      super(p);
      registerDefaultState(stateDefinition.any().setValue(FACING, net.minecraft.core.Direction.NORTH));
    }

    @Override
    protected void createBlockStateDefinition(net.minecraft.world.level.block.state.StateDefinition.Builder<net.minecraft.world.level.block.Block, net.minecraft.world.level.block.state.BlockState> b) {
      b.add(FACING);
    }

    @Override
    public net.minecraft.world.level.block.state.BlockState getStateForPlacement(net.minecraft.world.item.context.BlockPlaceContext c) {
      return defaultBlockState().setValue(FACING, c.getHorizontalDirection().getClockWise());
    }

    @Override
    protected net.minecraft.world.phys.shapes.VoxelShape getShape(net.minecraft.world.level.block.state.BlockState s, net.minecraft.world.level.BlockGetter l, BlockPos pos, net.minecraft.world.phys.shapes.CollisionContext c) {
      return s.getValue(FACING).getAxis() == net.minecraft.core.Direction.Axis.X ? X_AXIS : Z_AXIS;
    }
  }

  // ------------------------------------------------------------------ blocks and events
  static void use(PlayerInteractEvent.RightClickBlock e) {
    var l = e.getLevel();
    var pos = e.getPos();
    var item = l.getBlockState(pos).getBlock().asItem();
    boolean forge = item == Foundry.item("runeforge"), anvil = item == Foundry.item("sanguine_anvil");
    if (!forge && !anvil) return;
    if (e.getEntity().isShiftKeyDown() || e.getHand() != InteractionHand.MAIN_HAND) return;
    e.setCanceled(true);
    e.setCancellationResult(InteractionResult.SUCCESS);
    if (!(e.getEntity() instanceof ServerPlayer p)) return;
    var access = ContainerLevelAccess.create(l, pos);
    if (forge) p.openMenu(new SimpleMenuProvider((id, inv, pl) -> new RuneMenu(id, inv, access), T.tr("Runeforge")));
    else p.openMenu(new SimpleMenuProvider((id, inv, pl) -> new AnvilMenu(id, inv, access), T.tr("Sanguine Anvil")));
  }

  static void init(IEventBus bus) {
    MENUS.register(bus);
    ANVIL_BLOCK = BLOCKS.registerBlock("sanguine_anvil", SanguineAnvil::new, p -> p.strength(5f, 1200f).requiresCorrectToolForDrops().noOcclusion().sound(SoundType.ANVIL).lightLevel(s -> 6));
    BLOCKS.register(bus);
    Foundry.items.put("sanguine_anvil", Noctis.ITEMS.registerSimpleBlockItem("sanguine_anvil", ANVIL_BLOCK));
    NeoForge.EVENT_BUS.addListener(Forge::use);
  }
}
