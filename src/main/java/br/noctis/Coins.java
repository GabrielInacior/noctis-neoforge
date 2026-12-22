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
import net.neoforged.neoforge.network.PacketDistributor;
import net.neoforged.neoforge.event.tick.PlayerTickEvent;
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
    bus.addListener(Coins::tick);
    bus.addListener((net.neoforged.neoforge.event.entity.player.PlayerEvent.PlayerLoggedInEvent e) -> SENT.remove(e.getEntity().getUUID()));
    bus.addListener((net.neoforged.neoforge.event.entity.player.PlayerEvent.PlayerRespawnEvent e) -> SENT.remove(e.getEntity().getUUID()));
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

  /** One player pays another from the wallet. Never oneself, never more than is held. */
  static boolean give(ServerPlayer from, ServerPlayer to, long amount) {
    if (from == to || amount <= 0 || wallet(to) > MAX - amount || !pay(from, amount)) return false;
    add(to, amount);
    say(from, T.tr("§7You pay %s to %s • wallet: %s", words(amount), to.getDisplayName(), words(wallet(from))));
    say(to, T.tr("§6%s pays you %s • wallet: %s", from.getDisplayName(), words(amount), words(wallet(to))));
    return true;
  }

  /**
   * Coins never stay in the bags: whatever way one arrives (a chest, a command, another mod), it is in the wallet within half a second.
   * Creative players are left alone, so that a map maker can still put coins in a chest.
   */
  private static void tick(PlayerTickEvent.Post e) {
    if (!(e.getEntity() instanceof ServerPlayer p)) return;
    sweep(p);
    // the client only ever reads the sum: send it when it has changed
    if (p.tickCount % 10 == 0 || !SENT.containsKey(p.getUUID())) {
      long now = wallet(p);
      if (!Long.valueOf(now).equals(SENT.put(p.getUUID(), now))) PacketDistributor.sendToPlayer(p, new TradeNet.Wallet(now));
    }
  }

  private static final java.util.Map<java.util.UUID, Long> SENT = new java.util.HashMap<>();

  /** Pays in every coin the player holds: the bags, the armour and off hand, and the one on the cursor of an open window. */
  static void sweep(ServerPlayer p) {
    if (!takes(p)) return;
    long w = deposit(p);
    var menu = p.containerMenu;
    long held = menu == null ? 0 : worth(menu.getCarried());
    if (held > 0) {
      add(p, held);
      menu.setCarried(ItemStack.EMPTY);
      w += held;
    }
    if (w > 0) paidIn(p, w);
  }

  /** Creative players keep coins as items (map makers fill chests with them); the dead and spectators take nothing. */
  static boolean takes(ServerPlayer p) {
    return p.isAlive() && !p.isSpectator() && !p.getAbilities().instabuild;
  }

  private static void paidIn(ServerPlayer p, long w) {
    p.level().playSound(null, p.blockPosition(), SoundEvents.AMETHYST_BLOCK_CHIME, SoundSource.PLAYERS, .5f, 1.6f);
    p.sendSystemMessage(T.tr("§7+%s • wallet: %s", words(w), words(wallet(p))), true);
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
    if (w == 0 || !takes(p) || item.hasPickUpDelay() || item.getTarget() != null && !item.getTarget().equals(p.getUUID())) return;
    add(p, w);
    p.take(item, item.getItem().getCount());
    item.discard();
    e.setCanPickup(net.minecraft.util.TriState.FALSE);
    paidIn(p, w);
  }

  private static void commands(RegisterCommandsEvent e) {
    e.getDispatcher().register(Commands.literal("noctis").then(Commands.literal("money")
        .executes(c -> {
          var p = c.getSource().getPlayerOrException();
          say(p, T.tr("§6Wallet: %s", words(wallet(p))));
          return 1;
        })
        .then(Commands.literal("pay")
            .then(Commands.argument("player", net.minecraft.commands.arguments.EntityArgument.player())
                .then(Commands.argument("pennies", com.mojang.brigadier.arguments.LongArgumentType.longArg(1)).executes(c -> {
                  var p = c.getSource().getPlayerOrException();
                  var to = net.minecraft.commands.arguments.EntityArgument.getPlayer(c, "player");
                  long n = com.mojang.brigadier.arguments.LongArgumentType.getLong(c, "pennies");
                  if (!give(p, to, n)) say(p, T.tr("§cYou cannot pay that."));
                  return 1;
                }))))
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
    public void appendHoverText(ItemStack stack, Item.TooltipContext ctx, net.minecraft.world.item.component.TooltipDisplay display,
        java.util.function.Consumer<Component> out, net.minecraft.world.item.TooltipFlag flag) {
      out.accept(T.tr("§7Goes into your wallet as soon as you carry it."));
    }
  }
}
