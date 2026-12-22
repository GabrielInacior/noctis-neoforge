package br.noctis;

import static br.noctis.Noctis.*;

import net.minecraft.commands.Commands;
import net.minecraft.network.chat.Component;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.InteractionResult;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.Level;
import net.neoforged.neoforge.common.NeoForge;
import net.neoforged.neoforge.event.RegisterCommandsEvent;
import net.neoforged.neoforge.event.entity.player.ItemEntityPickupEvent;

/**
 * The money of Noctis (docs/TRADE.md): silver coins and the wallet they go into. One penny is the unit, a crown is 100 and a regal 10000.
 * There is no recipe for a coin: they come from shops, contracts and chests only. A coin picked up from the ground goes straight into the
 * wallet ({@code noctis.coin}, a long, kept through death with the rest of the player's data); coins in the inventory are paid in with a
 * use, or when a shop is opened.
 */
final class Coins {
  private Coins() {}

  static final String[] ID = {"silver_regal", "silver_crown", "silver_penny"};
  static final long[] WORTH = {10_000, 100, 1};
  static final long MAX = 1_000_000_000_000L;

  /** Treasure: what a use pays into the wallet, least and most, in pennies. */
  static final String[] TREASURE = {"coin_purse", "silver_strongbox", "silver_hoard"};
  static final int[][] HOLDS = {{40, 140}, {300, 700}, {1200, 2400}};

  static void init() {
    for (String id : ID) Foundry.items.put(id, ITEMS.registerItem(id, Coin::new));
    for (int i = 0; i < TREASURE.length; i++) {
      int[] range = HOLDS[i];
      Foundry.items.put(TREASURE[i], ITEMS.registerItem(TREASURE[i], p -> new Treasure(p.stacksTo(16), range)));
    }
    var bus = NeoForge.EVENT_BUS;
    bus.addListener(Coins::pickup);
    bus.addListener(Coins::commands);
  }

  static long wallet(Player p) {
    return data(p).getLongOr("coin", 0L);
  }

  static void add(Player p, long amount) {
    data(p).putLong("coin", Math.clamp(wallet(p) + amount, 0L, MAX));
  }

  /** Takes the amount if the wallet holds it. */
  static boolean pay(Player p, long amount) {
    if (amount < 0 || wallet(p) < amount) return false;
    add(p, -amount);
    return true;
  }

  /** What a stack of coins is worth, or 0 if it is not money. */
  static long worth(ItemStack s) {
    if (s.isEmpty()) return 0;
    for (int i = 0; i < ID.length; i++) if (s.is(Foundry.item(ID[i]))) return WORTH[i] * s.getCount();
    return 0;
  }

  /** Every coin in the main inventory goes into the wallet. Returns what was paid in. */
  static long deposit(ServerPlayer p) {
    long sum = 0;
    var inv = p.getInventory();
    for (int i = 0; i < inv.getContainerSize(); i++) {
      var s = inv.getItem(i);
      long w = worth(s);
      if (w == 0) continue;
      sum += w;
      inv.setItem(i, ItemStack.EMPTY);
    }
    if (sum > 0) add(p, sum);
    return sum;
  }

  /** Takes coins out of the wallet as items (to give, to keep in a chest). {@code amount} is in pennies. */
  static boolean withdraw(ServerPlayer p, long amount) {
    // never more than three full stacks of the largest coin at once
    if (amount <= 0 || amount > 3 * 64 * WORTH[0] || !pay(p, amount)) return false;
    for (var stack : stacks(amount)) if (!p.getInventory().add(stack)) p.drop(stack, false);
    return true;
  }

  /** A sum as stacks of coins, the largest first. */
  static java.util.List<ItemStack> stacks(long amount) {
    var out = new java.util.ArrayList<ItemStack>();
    for (int i = 0; i < ID.length && amount > 0; i++) {
      long n = amount / WORTH[i];
      amount %= WORTH[i];
      while (n > 0) {
        var stack = new ItemStack(Foundry.item(ID[i]), (int) Math.min(64, n));
        n -= stack.getCount();
        out.add(stack);
      }
    }
    return out;
  }

  /** "3 regals 4 crowns 5 pennies", without the parts that are zero. */
  static Component words(long amount) {
    var out = Component.empty();
    long regals = amount / 10_000, crowns = amount / 100 % 100, pennies = amount % 100;
    boolean any = false;
    if (regals > 0) {
      out.append(regals == 1 ? T.tr("1 regal") : T.tr("%s regals", regals));
      any = true;
    }
    if (crowns > 0) {
      if (any) out.append(" ");
      out.append(crowns == 1 ? T.tr("1 crown") : T.tr("%s crowns", crowns));
      any = true;
    }
    if (pennies > 0 || !any) {
      if (any) out.append(" ");
      out.append(pennies == 1 ? T.tr("1 penny") : T.tr("%s pennies", pennies));
    }
    return out;
  }

  private static void pickup(ItemEntityPickupEvent.Pre e) {
    if (!(e.getPlayer() instanceof ServerPlayer p)) return;
    var item = e.getItemEntity();
    long w = worth(item.getItem());
    if (w == 0 || item.hasPickUpDelay() || item.getTarget() != null && !item.getTarget().equals(p.getUUID())) return;
    add(p, w);
    p.take(item, item.getItem().getCount());
    item.discard();
    e.setCanPickup(net.minecraft.util.TriState.FALSE);
    p.level().playSound(null, p.blockPosition(), SoundEvents.AMETHYST_BLOCK_CHIME, SoundSource.PLAYERS, .5f, 1.6f);
    p.sendSystemMessage(T.tr("§7+%s • wallet: %s", words(w), words(wallet(p))), true);
  }

  private static void commands(RegisterCommandsEvent e) {
    e.getDispatcher().register(Commands.literal("noctis").then(Commands.literal("money")
        .executes(c -> {
          var p = c.getSource().getPlayerOrException();
          say(p, T.tr("§6Wallet: %s", words(wallet(p))));
          return 1;
        })
        .then(Commands.literal("deposit").executes(c -> {
          var p = c.getSource().getPlayerOrException();
          say(p, T.tr("§7+%s • wallet: %s", words(deposit(p)), words(wallet(p))));
          return 1;
        }))
        .then(Commands.literal("withdraw").then(Commands.argument("pennies", com.mojang.brigadier.arguments.LongArgumentType.longArg(1)).executes(c -> {
          var p = c.getSource().getPlayerOrException();
          long n = com.mojang.brigadier.arguments.LongArgumentType.getLong(c, "pennies");
          if (withdraw(p, n)) say(p, T.tr("§7You take %s out • wallet: %s", words(n), words(wallet(p))));
          else say(p, T.tr("§cYour wallet does not hold that much."));
          return 1;
        })))
        .then(Commands.literal("add").requires(s -> s.permissions().hasPermission(net.minecraft.server.permissions.Permissions.COMMANDS_GAMEMASTER))
            .then(Commands.argument("pennies", com.mojang.brigadier.arguments.LongArgumentType.longArg()).executes(c -> {
              var p = c.getSource().getPlayerOrException();
              add(p, com.mojang.brigadier.arguments.LongArgumentType.getLong(c, "pennies"));
              say(p, T.tr("§6Wallet: %s", words(wallet(p))));
              return 1;
            })))));
  }

  /** A purse, a strongbox or a hoard: used, it empties into the wallet. */
  static final class Treasure extends Item {
    private final int[] holds;

    Treasure(Properties p, int[] holds) {
      super(p);
      this.holds = holds;
    }

    @Override
    public InteractionResult use(Level level, Player player, InteractionHand hand) {
      if (player instanceof ServerPlayer p) {
        long w = holds[0] + p.getRandom().nextInt(holds[1] - holds[0] + 1);
        add(p, w);
        p.getItemInHand(hand).shrink(1);
        level.playSound(null, p.blockPosition(), SoundEvents.AMETHYST_BLOCK_CHIME, SoundSource.PLAYERS, 1f, 1.1f);
        p.sendSystemMessage(T.tr("§7+%s • wallet: %s", words(w), words(wallet(p))), true);
      }
      return InteractionResult.SUCCESS;
    }

    @Override
    public void appendHoverText(ItemStack stack, Item.TooltipContext ctx, net.minecraft.world.item.component.TooltipDisplay display,
        java.util.function.Consumer<Component> out, net.minecraft.world.item.TooltipFlag flag) {
      out.accept(T.tr("§7Holds %s to %s. Use to empty it into your wallet.", words(holds[0]), words(holds[1])));
    }
  }

  static final class Coin extends Item {
    Coin(Properties p) {
      super(p);
    }

    @Override
    public InteractionResult use(Level level, Player player, InteractionHand hand) {
      if (player instanceof ServerPlayer p) {
        var stack = p.getItemInHand(hand);
        long w;
        if (p.isShiftKeyDown()) w = deposit(p);
        else {
          w = worth(stack);
          add(p, w);
          stack.setCount(0);
        }
        level.playSound(null, p.blockPosition(), SoundEvents.AMETHYST_BLOCK_CHIME, SoundSource.PLAYERS, .6f, 1.4f);
        p.sendSystemMessage(T.tr("§7+%s • wallet: %s", words(w), words(wallet(p))), true);
      }
      return InteractionResult.SUCCESS;
    }

    @Override
    public void appendHoverText(ItemStack stack, Item.TooltipContext ctx, net.minecraft.world.item.component.TooltipDisplay display,
        java.util.function.Consumer<Component> out, net.minecraft.world.item.TooltipFlag flag) {
      out.accept(T.tr("§7Use to pay into your wallet. Sneak to pay in every coin you carry."));
    }
  }
}
