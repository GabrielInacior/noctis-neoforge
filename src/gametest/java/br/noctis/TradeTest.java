package br.noctis;

import java.util.ArrayList;
import net.minecraft.world.level.block.entity.HopperBlockEntity;
import net.minecraft.world.inventory.ContainerInput;
import net.minecraft.world.inventory.ChestMenu;
import net.minecraft.world.inventory.AbstractContainerMenu;
import net.minecraft.world.SimpleContainer;
import net.minecraft.world.phys.Vec3;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.level.storage.loot.parameters.LootContextParams;
import net.minecraft.world.level.storage.loot.parameters.LootContextParamSets;
import net.minecraft.world.level.storage.loot.LootParams;
import net.minecraft.world.entity.item.ItemEntity;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.EntitySpawnReason;
import net.minecraft.world.InteractionHand;
import net.minecraft.resources.ResourceKey;
import net.minecraft.resources.Identifier;
import net.minecraft.core.registries.Registries;
import net.minecraft.core.BlockPos;
import java.util.HashMap;
import java.util.List;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.network.chat.Component;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;

/** The shops (docs/TRADE.md): no loop of buying, making and selling yields silver, and a counter does what it says. */
final class TradeTest {
  private static int checks;

  private static void ok(GameTestHelper test, boolean value, String what) {
    checks++;
    test.assertTrue(value, "Trade: " + what);
  }

  static void run(GameTestHelper test, ServerPlayer caller) {
    checks = 0;
    catalogue(test);
    loops(test);
    counter(test);
    money(test);
    deeds(test);
    acquire(test);
    departments(test);
    gates(test);
    outsiders(test);
    System.out.println("NOCTIS TRADE checks " + checks);
  }

  private static void catalogue(GameTestHelper test) {
    for (var e : TradeData.VALUES.entrySet()) {
      ok(test, Market.item(e.getKey()) != Items.AIR, "a value for an item that does not exist: " + e.getKey());
      var v = e.getValue();
      ok(test, v.sell() >= 0 && v.sell() <= v.buy() && v.buy() > 0, "an item worth more sold than bought: " + e.getKey());
    }
    for (var shop : TradeData.SHOPS.values())
      for (var w : shop.wares()) ok(test, TradeData.VALUES.containsKey(w.item()) && w.stock() > 0 && w.n() > 0, shop.key() + " sells a ware with no value: " + w.item());
    for (var f : Denizens.FACTIONS)
      for (String role : Denizens.ROLES) ok(test, TradeData.shop(f.id() + "/" + role) != null, "no shop for " + f.id() + "/" + role);
  }

  /**
   * The exploit proof. Its own search, not Market.costs: the cheapest silver that gets each item, starting from the best price any shop can
   * ever ask (the floor of the price) and going through every recipe, station and villager trade to a fixed point. Against it, the most any
   * sale, order or contract can ever pay for one of the item. Nothing may be paid more than it can be had for.
   */
  private static void loops(GameTestHelper test) {
    var server = test.getLevel().getServer();
    var cost = new HashMap<String, Double>();
    for (var shop : TradeData.SHOPS.values())
      for (var w : shop.wares()) {
        double unit = Market.buyOne(TradeData.VALUES.get(w.item()), w.n(), Market.BUY_FLOOR, w.stock(), w.stock()) / (double) w.n();
        cost.merge(w.item(), unit, Math::min);
      }
    var crafts = Market.crafts(server);
    ok(test, crafts.size() > 1000, "the recipes were not read: " + crafts.size());
    ok(test, crafts.stream().anyMatch(c -> c.from().startsWith("villager:")), "the villager trades were not read");
    ok(test, crafts.stream().noneMatch(c -> c.from().endsWith("_smithing_trim")), "a trim names a random piece as its result and must not be priced");
    ok(test, crafts.equals(Market.crafts(server)), "the recipes are not read in a stable order");
    var recipes = crafts.stream().filter(c -> !c.from().startsWith("villager:")).toList();
    var villagers = crafts.stream().filter(c -> c.from().startsWith("villager:")).toList();
    int pass = settle(test, server, cost, recipes);
    // one trip to the villagers: bought goods for emeralds, emeralds for their goods, and back to the crafting table
    for (var c : villagers) if (c.result().equals("minecraft:emerald")) relax(server, cost, c);
    for (var c : villagers) if (!c.result().equals("minecraft:emerald")) relax(server, cost, c);
    pass += settle(test, server, cost, recipes);
    var bad = new ArrayList<String>();
    int reachable = 0, clamped = 0;
    for (var e : TradeData.VALUES.entrySet()) {
      String id = e.getKey();
      var v = e.getValue();
      double have = cost.getOrDefault(id, Double.POSITIVE_INFINITY);
      if (have == Double.POSITIVE_INFINITY) continue;
      reachable++;
      double counter = Market.unit(server, v, id, Market.SELL_CEIL, 0, false);
      if (counter < v.sell() * Market.SELL_BASE * Market.SELL_CEIL - 1e-6) clamped++;
      double order = Math.min(Market.ORDER * v.sell(), Market.MARGIN * Market.cost(server, id));
      double most = Math.max(counter, Math.max(order, Market.unit(server, v, id, 1, 0, true)));
      if (most >= have - 1e-9) bad.add(id + " had for " + have + " sold for " + most);
    }
    ok(test, bad.isEmpty(), "profit: " + bad);
    ok(test, reachable > 100, "too few items can be bought or made from bought goods: " + reachable);
    // gather contracts are not held under the recipe ceiling, so they are checked one by one
    for (var goods : Denizens.gatherTargets()) {
      String id = TradeData.full(goods);
      var v = TradeData.VALUES.get(id);
      if (v != null) ok(test, Denizens.contractPay(2, goods, 16, 4) / 16.0 < cost.getOrDefault(id, Double.POSITIVE_INFINITY), "a gather contract pays more than the goods cost: " + id);
    }
    for (var c : crafts) {
      ok(test, Coins.worth(new ItemStack(Market.item(c.result()))) == 0, "a recipe makes coins: " + c.from());
      for (var choice : c.parts()) for (String s : choice) ok(test, !s.startsWith("noctis:silver_penny") && !s.startsWith("noctis:silver_crown") && !s.startsWith("noctis:silver_regal"), "a recipe uses coins: " + c.from());
    }
    // mending then selling: the price of mending always exceeds what the mended part adds to a sale
    for (var e : TradeData.VALUES.entrySet()) {
      var stack = new ItemStack(Market.item(e.getKey()));
      if (stack.isDamageableItem()) ok(test, e.getValue().sell() * Market.SELL_BASE * Market.SELL_CEIL < e.getValue().buy() * Market.REPAIR, "mending pays: " + e.getKey());
    }
    System.out.println("NOCTIS TRADE loops: " + crafts.size() + " crafts, " + reachable + " items obtainable with silver, " + clamped + " held under the recipe ceiling, " + pass + " passes");
  }

  private static int settle(GameTestHelper test, net.minecraft.server.MinecraftServer server, java.util.Map<String, Double> cost, List<Market.Craft> recipes) {
    for (int pass = 1;; pass++) {
      var still = new ArrayList<String>();
      for (var c : recipes) if (relax(server, cost, c) && still.size() < 8) still.add(c.result() + " by " + c.from());
      if (still.isEmpty()) return pass;
      ok(test, pass < 200, "a recipe cycle that keeps getting cheaper (something is made from less than itself): " + still);
    }
  }

  /** One craft: cheaper than what is known? What is left in the grid (a bucket, a bottle) is sold back, so it lowers the cost. */
  private static boolean relax(net.minecraft.server.MinecraftServer server, java.util.Map<String, Double> cost, Market.Craft c) {
    double sum = 0;
    for (var choice : c.parts()) {
      double best = Double.POSITIVE_INFINITY;
      for (String s : choice) {
        double have = cost.getOrDefault(s, Double.POSITIVE_INFINITY);
        if (have == Double.POSITIVE_INFINITY) continue;
        var rest = BuiltInRegistries.ITEM.getValue(net.minecraft.resources.Identifier.parse(s)).getCraftingRemainder();
        if (rest != null) {
          var left = BuiltInRegistries.ITEM.getKey(rest.item().value()).toString();
          var v = TradeData.VALUES.get(left);
          if (v != null) have -= Market.unit(server, v, left, Market.SELL_CEIL, 0, false);
        }
        best = Math.min(best, have);
      }
      if (best == Double.POSITIVE_INFINITY) return false;
      sum += best;
    }
    double each = sum / c.count();
    if (each >= cost.getOrDefault(c.result(), Double.POSITIVE_INFINITY) - 1e-6) return false;
    cost.put(c.result(), each);
    return true;
  }

  private static void counter(GameTestHelper test) {
    var p = NpcBrainTest.survivor(test);
    p.getAbilities().instabuild = false;
    p.getInventory().clearContent();
    p.getPersistentData().remove("noctis");
    Noctis.put(p, "path", 1);
    Noctis.put(p, "blevel", 100);
    var at = p.blockPosition();
    var d = Denizens.spawn(test.getLevel(), at.offset(1, 0, 0), 0, 0, 1);
    d.setNoAi(true);
    d.snapTo(p.getX() + 1, p.getY(), p.getZ(), 0, 0);
    ok(test, Market.willing(p, d), "a stranger is served");

    // coins: whatever is carried goes into the wallet, none is lost
    Coins.add(p, 2_142);
    for (var stack : Coins.stacks(10_203)) p.getInventory().add(stack);
    ok(test, Coins.deposit(p) == 10_203 && Coins.wallet(p) == 12_345, "carried coins are paid in");
    ok(test, !Coins.give(p, p, 5) && Coins.wallet(p) == 12_345, "nobody pays oneself");
    ok(test, !Coins.pay(p, 20_000) && Coins.wallet(p) == 12_345, "no debt");

    d.trade(p);
    ok(test, Market.partner(p) == d, "the counter is open");
    var view = Market.book(test.getLevel().getServer()).view(p, d, Component.empty());
    var row = view.tabs().getFirst().rows().stream().filter(r -> !r.locked() && !r.key().startsWith("lesson:") && r.max() >= 3).findFirst().orElse(null);
    ok(test, row != null, "something is for sale to a stranger");
    var item = row.icon().getItem();

    // a purse that falls short buys nothing at all
    long all = Coins.wallet(p);
    Coins.pay(p, all);
    ok(test, !deal(p, "buy", row.key(), 1) && p.getInventory().countItem(item) == 0, "bought with no money");
    Coins.add(p, all);

    // buying takes exactly the shown total and the stock goes down
    long before = Coins.wallet(p);
    ok(test, deal(p, "buy", row.key(), 2), "buy");
    ok(test, before - Coins.wallet(p) == row.totals().get(1), "the price paid is the price shown: " + (before - Coins.wallet(p)) + " / " + row.totals().get(1));
    ok(test, p.getInventory().countItem(item) == 2 * row.bundle(), "the goods arrived");
    var after = find(test, p, d, "buy", row.key());
    ok(test, after.have() == row.have() - 2 && after.totals().getFirst() >= row.totals().getFirst(), "stock down, price not down");

    // nonsense from a client changes nothing
    long money = Coins.wallet(p);
    for (var bad : new String[][] {{"buy", "w:999"}, {"buy", "w:-1"}, {"sell", "99:minecraft:stone"}, {"fence", "0:x"}, {"black", "b:0"}, {"back", "50"}, {"order", "7"}, {"repair", "0:x"}, {"nope", "x"}})
      deal(p, bad[0], bad[1], 1);
    ok(test, Coins.wallet(p) == money, "a made-up request moved money");

    // selling: saturation, never more than the purchase, and buying back at the same price
    p.getInventory().clearContent();
    var smith = Denizens.spawn(test.getLevel(), at.offset(-1, 0, 0), 0, 1, 1);
    smith.setNoAi(true);
    smith.snapTo(p.getX() - 1, p.getY(), p.getZ(), 0, 0);
    Market.SESSIONS.remove(p.getUUID());
    var sellable = sample(test, p, smith);
    smith.trade(p);
    var sale = Market.book(test.getLevel().getServer()).view(p, smith, Component.empty()).tabs().get(1).rows().getFirst();
    int one = sale.totals().getFirst(), ten = sale.totals().get(9), twenty = sale.totals().get(19);
    ok(test, twenty - ten < ten && ten <= 10 * Math.max(1, one + 1), "selling the same thing pays less and less: " + one + "/" + ten + "/" + twenty);
    money = Coins.wallet(p);
    ok(test, deal(p, "sell", sale.key(), 10), "sell");
    long got = Coins.wallet(p) - money;
    ok(test, got == ten && p.getInventory().countItem(sellable) == 54, "paid what was shown: " + got + "/" + ten);
    var again = Market.book(test.getLevel().getServer()).view(p, smith, Component.empty()).tabs().get(1).rows().getFirst();
    ok(test, again.totals().getFirst() <= one, "the market remembers");
    ok(test, deal(p, "back", "0", 1) && Coins.wallet(p) == money && p.getInventory().countItem(sellable) == 64, "buy back at the same price");

    // too far away, the visit is over
    p.snapTo(p.getX() + 40, p.getY(), p.getZ(), 0, 0);
    ok(test, !deal(p, "buy", "w:0", 1) && !Market.SESSIONS.containsKey(p.getUUID()), "a deal from across the map");
    d.discard();
    smith.discard();
  }

  /** A stack of something this smith buys that is worth enough for saturation to show. */
  private static net.minecraft.world.item.Item sample(GameTestHelper test, ServerPlayer p, Denizens.Denizen smith) {
    var shop = TradeData.shop(Denizens.FACTIONS[smith.faction()].id() + "/smith");
    String id = TradeData.VALUES.entrySet().stream()
        .filter(e -> shop.wants().contains(e.getValue().group()) && !shop.taboo().contains(e.getKey()) && e.getValue().sell() >= 12 && Market.item(e.getKey()).getDefaultMaxStackSize() == 64)
        .map(java.util.Map.Entry::getKey).sorted().findFirst().orElse(null);
    ok(test, id != null, "the smith buys nothing stackable");
    p.getInventory().add(new ItemStack(Market.item(id), 64));
    return Market.item(id);
  }

  private static boolean deal(ServerPlayer p, String tab, String key, int qty) {
    return Market.act(p, new TradeNet.Act("deal", List.of(new TradeNet.Line(tab, key, qty))));
  }

  private static TradeNet.Row find(GameTestHelper test, ServerPlayer p, Denizens.Denizen d, String tab, String key) {
    var view = Market.book(test.getLevel().getServer()).view(p, d, Component.empty());
    return view.tabs().stream().filter(t -> t.id().equals(tab)).findFirst().orElseThrow().rows().stream().filter(r -> r.key().equals(key)).findFirst().orElseThrow();
  }

  /** Where money comes from: purses and their farm guard, chests, treasure, and rewards that are paid once. */
  private static void money(GameTestHelper test) {
    var l = test.getLevel();
    var p = RaidTest.player(test, 20);
    ok(test, Purses.share(1, 1) == 1 && Purses.share(60, 1) < .35 && Purses.share(1, 200) < .4 && Purses.share(9999, 9999) > 0, "the farm guard shrinks a purse, never below nothing");
    var at = p.blockPosition();
    var man = EntityType.PILLAGER.spawn(l, at, EntitySpawnReason.TRIGGERED);
    ok(test, man != null && Purses.rank(man) == 0, "a pillager carries a common purse");
    var bred = EntityType.PILLAGER.spawn(l, at, EntitySpawnReason.SPAWNER);
    ok(test, bred != null && Purses.rank(bred) < 0, "nothing born of a spawner carries money");
    var beast = EntityType.COW.spawn(l, at, EntitySpawnReason.TRIGGERED);
    ok(test, beast != null && Purses.rank(beast) < 0, "a beast carries no money");
    for (var it : l.getEntitiesOfClass(ItemEntity.class, man.getBoundingBox().inflate(6))) it.discard();
    man.hurtServer(l, l.damageSources().fellOutOfWorld(), 10000);
    ok(test, lying(test, at) == 0, "a death no player caused drops no coins");
    var second = EntityType.PILLAGER.spawn(l, at, EntitySpawnReason.TRIGGERED);
    second.hurtServer(l, l.damageSources().playerAttack(p), 10000);
    ok(test, lying(test, at) > 0, "a player's kill drops the purse");
    for (var it : l.getEntitiesOfClass(ItemEntity.class, second.getBoundingBox().inflate(6))) it.discard();
    bred.discard();
    beast.discard();

    ok(test, chest(test, "noctis:chests/room_treasury", 40) > 0, "the treasury holds money");
    ok(test, chest(test, "minecraft:chests/simple_dungeon", 80) > 0, "a vanilla chest may hold a few coins");
    ok(test, chest(test, "minecraft:blocks/stone", 40) == 0, "nothing else holds money");

    var held = Coins.wallet(p);
    var box = new ItemStack(Foundry.item("silver_strongbox"));
    p.setItemInHand(InteractionHand.MAIN_HAND, box);
    box.getItem().use(l, p, InteractionHand.MAIN_HAND);
    long got = Coins.wallet(p) - held;
    ok(test, got >= Coins.HOLDS[1][0] && got <= Coins.HOLDS[1][1] && p.getMainHandItem().isEmpty(), "a strongbox empties into the wallet once: " + got);

    held = Coins.wallet(p);
    Rewards.once(p, "test:once", 70, Component.literal("x"));
    Rewards.once(p, "test:once", 70, Component.literal("x"));
    ok(test, Coins.wallet(p) == held + 70, "a one-time reward is paid once");
    long sum = 0;
    for (var stack : Coins.stacks(31_234)) sum += Coins.worth(stack);
    ok(test, sum == 31_234, "stacks of coins add up to the sum");
    test.getLevel().getServer().getPlayerList().remove(p);
  }

  private static long lying(GameTestHelper test, BlockPos at) {
    long sum = 0;
    for (var it : test.getLevel().getEntitiesOfClass(ItemEntity.class, new AABB(at).inflate(8))) sum += Coins.worth(it.getItem());
    return sum;
  }

  private static long chest(GameTestHelper test, String table, int rolls) {
    var l = test.getLevel();
    var key = ResourceKey.create(Registries.LOOT_TABLE, Identifier.parse(table));
    var loot = l.getServer().reloadableRegistries().getLootTable(key);
    var params = new LootParams.Builder(l).withParameter(LootContextParams.ORIGIN, Vec3.ZERO).create(LootContextParamSets.CHEST);
    long sum = 0;
    for (int i = 0; i < rolls; i++)
      for (var stack : loot.getRandomItems(params)) sum += Coins.worth(stack);
    return sum;
  }

  /** Every other source of money, each through the code that pays it, and each only as often as it should. */
  private static void deeds(GameTestHelper test) {
    var l = test.getLevel();
    var server = l.getServer();
    var p = RaidTest.player(test, 90);
    Noctis.put(p, "path", 1);
    Noctis.put(p, "line", Bloodline.VESPER + 1);
    Noctis.data(p).remove("paidFor");
    Noctis.data(p).remove("bossPaid");
    var book = Quests.book(Quests.server(p), p);

    // a story thread: each step once, the whole once
    var thread = Story.threads().stream().filter(t -> t.pact().isEmpty() && t.steps().stream().allMatch(s -> s.done().stream().allMatch(c -> c.startsWith("flag:")))
        && t.start().stream().allMatch(c -> c.startsWith("flag:"))).findFirst().orElse(null);
    ok(test, thread != null, "a thread made of flags to pay");
    for (var c : thread.start()) Quests.setFlag(book, c.substring(5).split("[|]")[0]);
    for (var step : thread.steps()) for (var c : step.done()) Quests.setFlag(book, c.substring(5).split("[|]")[0]);
    long held = Coins.wallet(p), worth = (long) Rewards.THREAD_STEP * thread.act() * thread.steps().size() + (long) Rewards.THREAD_DONE * thread.act();
    Story.reward(p);
    ok(test, Coins.wallet(p) >= held + worth, "a finished thread pays its steps and itself: " + (Coins.wallet(p) - held) + " of " + worth);
    held = Coins.wallet(p);
    Story.reward(p);
    ok(test, Coins.wallet(p) == held, "and never again");

    // a chapter of dialogue
    var chapter = DialogueScripts.scripts().values().stream().filter(sc -> Rewards.scene(sc) > 0).sorted(java.util.Comparator.comparing(DialogueScripts.Script::id)).findFirst().orElse(null);
    ok(test, chapter != null, "a paying chapter");
    held = Coins.wallet(p);
    Dialogue.finish(p, chapter);
    Dialogue.finish(p, chapter);
    ok(test, Coins.wallet(p) == held + Rewards.scene(chapter), "a chapter pays once");

    // a realm trial
    var trial = Trials.all().values().stream().filter(t -> !t.id().equals("prologue")).findFirst().orElse(null);
    held = Coins.wallet(p);
    for (int i = 0; i < 2; i++) {
      Trials.start(p, trial, p.blockPosition());
      Trials.win(p, Trials.RUNS.get(p.getUUID()));
    }
    ok(test, Coins.wallet(p) == held + Rewards.TRIAL, "a trial pays once: " + (Coins.wallet(p) - held));

    // a capstone trial
    Noctis.data(p).remove("trialwait");
    held = Coins.wallet(p);
    ok(test, Capstones.start(p), "a capstone trial opens at level 90");
    Capstones.end(Capstones.run(p.getUUID()), true, p);
    ok(test, Coins.wallet(p) == held + Rewards.CAPSTONE[1], "the capstone pays: " + (Coins.wallet(p) - held));

    // a Sovereign: all of it the first time, little and no hoard after
    long now = 1_000_000;
    p.getInventory().clearContent();
    held = Coins.wallet(p);
    Rewards.boss(p, "test", Component.literal("x"), "silver_strongbox", now);
    ok(test, Coins.wallet(p) == held + Rewards.SOVEREIGN && hoards(p) == 1, "the first kill pays in full with its hoard");
    held = Coins.wallet(p);
    Rewards.boss(p, "test", Component.literal("x"), "silver_strongbox", now + 100);
    ok(test, Coins.wallet(p) == held && hoards(p) == 1, "called back at once it pays nothing");
    Rewards.boss(p, "test", Component.literal("x"), "silver_strongbox", now + Rewards.BOSS_WAIT);
    ok(test, Coins.wallet(p) == held + Rewards.SOVEREIGN / 5 && hoards(p) == 1, "after the wait, a fifth and no hoard");
    held = Coins.wallet(p);
    Rewards.boss(p, "test", Component.literal("x"), "silver_strongbox", now + Rewards.BOSS_WAIT * 3);
    ok(test, Coins.wallet(p) == held + Rewards.SOVEREIGN / 10 && hoards(p) == 1, "and a tenth from then on");

    // an Elder
    held = Coins.wallet(p);
    Compact.award(p, 0, Compact.SLAIN);
    Compact.award(p, 0, Compact.SLAIN);
    long elder = Coins.wallet(p) - held;
    ok(test, elder == Rewards.ELDER || elder == 0 && Rewards.paid(p, "elder:0"), "an Elder's purse is paid once: " + elder);

    // a Nemesis
    var d = Nemesis.data(server);
    var at = p.blockPosition();
    var n = Nemesis.create(d, 0, 2, 1000, new java.util.Random(7));
    held = Coins.wallet(p);
    Nemesis.won(server, l, p, n, at, 1000);
    ok(test, Coins.wallet(p) - held >= (long) Rewards.NEMESIS * n.rank, "a Nemesis pays by rank");
    server.getPlayerList().remove(p);
  }

  private static int hoards(ServerPlayer p) {
    int n = 0;
    var box = Foundry.item("silver_strongbox");
    for (int i = 0; i < p.getInventory().getContainerSize(); i++) if (p.getInventory().getItem(i).is(box)) n += p.getInventory().getItem(i).getCount();
    return n;
  }

  /** Every way a coin can reach a player ends in the wallet, once; nothing but a player is ever credited. */
  private static void acquire(GameTestHelper test) {
    var l = test.getLevel();
    var p = RaidTest.player(test, 1);
    p.getAbilities().instabuild = false;
    var inv = p.getInventory();
    inv.clearContent();
    Coins.pay(p, Coins.wallet(p));
    var penny = Foundry.item("silver_penny");

    // given by a command or a mod: straight into the bags, and the off hand
    inv.add(new ItemStack(penny, 30));
    p.setItemInHand(InteractionHand.OFF_HAND, new ItemStack(penny, 12));
    Coins.sweep(p);
    ok(test, Coins.wallet(p) == 42 && coins(p) == 0, "bags and off hand are paid in: " + Coins.wallet(p));
    Coins.sweep(p);
    ok(test, Coins.wallet(p) == 42, "and only once");

    // out of a chest by shift-click, by the cursor, by a hotbar swap and by dragging
    var chest = new SimpleContainer(27);
    var menu = ChestMenu.threeRows(77, inv, chest);
    p.containerMenu = menu;
    chest.setItem(0, new ItemStack(penny, 5));
    ok(test, Coins.wallet(p) == 42 && Coins.worth(chest.getItem(0)) == 5, "coins in a chest are still items");
    menu.clicked(0, 0, ContainerInput.QUICK_MOVE, p);
    Coins.sweep(p);
    ok(test, Coins.wallet(p) == 47 && chest.getItem(0).isEmpty(), "shift-click: " + Coins.wallet(p));
    chest.setItem(1, new ItemStack(penny, 7));
    menu.clicked(1, 0, ContainerInput.PICKUP, p);
    Coins.sweep(p);
    ok(test, Coins.wallet(p) == 54 && menu.getCarried().isEmpty() && chest.getItem(1).isEmpty(), "taken on the cursor: " + Coins.wallet(p));
    chest.setItem(2, new ItemStack(penny, 9));
    menu.clicked(2, 0, ContainerInput.SWAP, p);
    Coins.sweep(p);
    ok(test, Coins.wallet(p) == 63 && chest.getItem(2).isEmpty(), "hotbar swap: " + Coins.wallet(p));
    menu.setCarried(new ItemStack(penny, 10));
    menu.clicked(-999, AbstractContainerMenu.getQuickcraftMask(0, 0), ContainerInput.QUICK_CRAFT, p);
    for (int slot = 27; slot < 30; slot++) menu.clicked(slot, AbstractContainerMenu.getQuickcraftMask(1, 0), ContainerInput.QUICK_CRAFT, p);
    menu.clicked(-999, AbstractContainerMenu.getQuickcraftMask(2, 0), ContainerInput.QUICK_CRAFT, p);
    Coins.sweep(p);
    ok(test, Coins.wallet(p) == 73 && coins(p) == 0 && menu.getCarried().isEmpty(), "a drag over three slots pays exactly once: " + Coins.wallet(p));

    // full bags: a shift-click leaves the coins in the chest; a plain click still takes them
    for (int i = 0; i < 36; i++) inv.setItem(i, new ItemStack(Items.COBBLESTONE, 64));
    chest.setItem(3, new ItemStack(penny, 4));
    menu.clicked(3, 0, ContainerInput.QUICK_MOVE, p);
    Coins.sweep(p);
    ok(test, Coins.wallet(p) == 73 && Coins.worth(chest.getItem(3)) == 4, "no room, nothing moves and nothing is paid");
    menu.clicked(3, 0, ContainerInput.PICKUP, p);
    Coins.sweep(p);
    ok(test, Coins.wallet(p) == 77 && chest.getItem(3).isEmpty(), "a click takes them with full bags: " + Coins.wallet(p));
    p.containerMenu = p.inventoryMenu;

    // off the ground, even with full bags
    var coin = new ItemEntity(l, p.getX(), p.getY(), p.getZ(), new ItemStack(penny, 6));
    coin.setNoPickUpDelay();
    l.addFreshEntity(coin);
    coin.playerTouch(p);
    ok(test, Coins.wallet(p) == 83 && !coin.isAlive(), "picked up with full bags: " + Coins.wallet(p));
    inv.clearContent();

    // a hopper takes the item and nobody is paid
    var lost = new ItemEntity(l, p.getX(), p.getY(), p.getZ(), new ItemStack(penny, 8));
    var hopper = new SimpleContainer(5);
    HopperBlockEntity.addItem(hopper, lost);
    ok(test, Coins.wallet(p) == 83 && Coins.worth(hopper.getItem(0)) == 8, "a hopper keeps the coins as items");

    // creative keeps them
    p.getAbilities().instabuild = true;
    inv.add(new ItemStack(penny, 3));
    Coins.sweep(p);
    ok(test, Coins.wallet(p) == 83 && coins(p) == 3, "creative keeps coins as items");
    inv.clearContent();
    l.getServer().getPlayerList().remove(p);
  }

  private static long coins(ServerPlayer p) {
    long sum = 0;
    for (int i = 0; i < p.getInventory().getContainerSize(); i++) sum += Coins.worth(p.getInventory().getItem(i));
    return sum;
  }

  /** Each house has a trade of its own, with far more of it than anybody else; rotating shelves bring every line round. */
  private static void departments(GameTestHelper test) {
    String[][] groups = {{"deco"}, {"hides", "ammo"}, {"gear"}, {"brews", "herbs"}, {"charms", "runes"}, {"ores", "metals", "gems"},
        {"food", "supplies"}, {"seeds"}, {"build"}};
    var factions = Denizens.FACTIONS;
    for (int f = 0; f < factions.length; f++) {
      var mine = count(factions[f].id(), groups[f]);
      // hides and ammunition are only Frostfang's own when marked as its trade
      for (int o = 0; o < factions.length; o++)
        if (o != f) ok(test, mine[1] > 0 && (mine[0] > count(factions[o].id(), groups[f])[0] || count(factions[o].id(), groups[f])[1] == 0),
            factions[f].id() + " is not the first in its own trade against " + factions[o].id() + ": " + mine[0] + " against " + count(factions[o].id(), groups[f])[0]);
    }
    // whatever the turn, a rotating shelf has something of its rotating lines out
    for (var shop : TradeData.SHOPS.values()) {
      if (shop.wares().stream().filter(w -> w.rot() > 0).count() < 8) continue;
      for (int turn = 0; turn < 4; turn++) {
        long day = (long) turn * Market.TURN;
        ok(test, shop.wares().stream().anyMatch(w -> w.rot() > 0 && Market.out(w, day, "somewhere")), shop.key() + " has a turn with none of its rotating lines");
      }
    }
    for (var shop : TradeData.SHOPS.values())
      for (var w : shop.wares()) {
        boolean seen = false;
        for (int turn = 0; turn < 4; turn++) seen |= Market.out(w, (long) turn * Market.TURN, "somewhere");
        ok(test, seen && w.rot() >= 0 && w.rot() <= 4, shop.key() + " never shows " + w.item());
      }
  }

  /** Lines a faction carries in these groups, all of them and those that are its own trade. */
  private static int[] count(String faction, String[] groups) {
    var set = java.util.Set.of(groups);
    int all = 0, own = 0;
    for (String role : Denizens.ROLES)
      for (var w : TradeData.shop(faction + "/" + role).wares())
        if (set.contains(TradeData.VALUES.get(w.item()).group())) {
          all++;
          if (w.spec()) own++;
        }
    return new int[] {all, own};
  }

  /** What only a boss or a realm gives: never on a counter, and not to be made from anything that is. */
  private static final java.util.List<String> GATES = java.util.List.of("primordial_core", "eclipse_shard", "elder_heart", "vesper_heart", "fang_crown",
      "dawn_sigil", "thorn_diadem", "hollow_eye", "ashen_halo", "seraph_feather", "cinder_heart", "void_eye", "gehenite_ingot", "gehenite_nugget",
      "gehenite_ore", "raw_gehenite", "gehenite_block");

  private static void gates(GameTestHelper test) {
    for (var shop : TradeData.SHOPS.values())
      for (var w : shop.wares()) {
        boolean gate = GATES.contains(w.item()) || w.item().startsWith("eternal_");
        ok(test, !gate, shop.key() + " sells a progression item: " + w.item());
        // a thing forged of a realm's metal is sold only against that metal or the boss's core
        ok(test, !w.item().startsWith("gehenite_") || w.cost() != null && GATES.contains(w.cost()), shop.key() + " sells Gehenite work for coins alone: " + w.item());
      }
    var costs = Market.costs(test.getLevel().getServer());
    for (var id : GATES) ok(test, !costs.containsKey(id), "coins reach a progression item through some recipe: " + id);

    var p = NpcBrainTest.survivor(test);
    p.getAbilities().instabuild = false;
    p.getPersistentData().remove("noctis");
    Noctis.put(p, "path", 1);
    Noctis.put(p, "blevel", 100);
    var d = Denizens.spawn(test.getLevel(), p.blockPosition().offset(1, 0, 0), 0, 0, 1);
    d.setNoAi(true);
    var c = Market.ctx(p, d);
    for (var id : java.util.List.of("spirit_pearl", "mirror_silver", "spirit_quartz", "minecraft:blaze_powder", "minecraft:netherite_scrap")) {
      var w = new TradeData.Ware(id, 1, 1, 1, 1, 1, 1, null, 0, 0, 0, false);
      String before = Market.lock(c, w).getString();
      ok(test, !before.isEmpty(), id + " is sold to somebody who never crossed over");
      Market.visit(p, Noctis.REALM);
      Market.visit(p, net.minecraft.world.level.Level.NETHER);
      ok(test, Market.lock(c, w).getString().isEmpty(), id + " stays locked after the crossing: " + Market.lock(c, w).getString());
      p.getPersistentData().remove("noctis");
      Noctis.put(p, "path", 1);
      Noctis.put(p, "blevel", 100);
    }
    d.discard();
  }

  /** Every house's specialty can be reached by a rival, dearer and without rank goods; open enmity closes the counter. */
  private static void outsiders(GameTestHelper test) {
    var p = NpcBrainTest.survivor(test);
    p.getAbilities().instabuild = false;
    for (int f = 0; f < Denizens.FACTIONS.length; f++) {
      p.getPersistentData().remove("noctis");
      // the customer is sworn to another pact, so every house of the two others starts below standing
      Noctis.put(p, "path", Denizens.FACTIONS[f].clan() % 3 + 1);
      Noctis.put(p, "blevel", 100);
      int line = OathStanding.PATRONS[f];
      Noctis.put(p, "oath_" + Bloodline.LINES[line].id(), -20 - OathStanding.standing(p, line));
      String name = Denizens.FACTIONS[f].id();
      ok(test, Market.outsider(p, f), name + ": the customer is not a stranger");
      for (int role = 0; role < Denizens.ROLES.length; role++) {
        var d = Denizens.spawn(test.getLevel(), p.blockPosition().offset(1, 0, 0), f, role, 3);
        d.setNoAi(true);
        boolean keeper = role == Market.SPECIALIST[f];
        ok(test, Market.serves(p, d) == keeper, name + ": a stranger is " + (keeper ? "refused by the specialist" : "served by " + Denizens.ROLES[role]));
        if (keeper) {
          var view = Market.book(test.getLevel().getServer()).view(p, d, Component.empty());
          var tabs = view.tabs().stream().map(tab -> tab.id()).toList();
          ok(test, !tabs.contains("order") && !tabs.contains("repair") && !tabs.contains("black"), name + ": a stranger is given more than buying and selling: " + tabs);
          long open = view.tabs().getFirst().rows().stream().filter(r -> !r.locked()).count();
          ok(test, open >= 8, name + ": only " + open + " goods open to a stranger");
          var c = Market.ctx(p, d);
          var ranked = new TradeData.Ware("silver_ingot", 1, 1, 1, 1, 2, 1, null, 0, 0, 0, false);
          ok(test, !Market.lock(c, ranked).getString().isEmpty(), name + ": a stranger is sold rank goods");
          // open enmity
          Noctis.put(p, "oath_" + Bloodline.LINES[line].id(), -100);
          ok(test, !Market.serves(p, d), name + ": an open enemy is served");
          Noctis.put(p, "oath_" + Bloodline.LINES[line].id(), 0);
          Noctis.put(p, "oath_" + Bloodline.LINES[line].id(), -20 - OathStanding.standing(p, line));
        }
        d.discard();
      }
    }
    p.getPersistentData().remove("noctis");
  }
}

