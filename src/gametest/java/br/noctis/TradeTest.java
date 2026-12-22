package br.noctis;

import java.util.ArrayList;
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

    // coins: paid in, paid out, never lost
    Coins.add(p, 12_345);
    ok(test, Coins.wallet(p) == 12_345, "wallet");
    ok(test, Coins.withdraw(p, 10_203) && Coins.wallet(p) == 2_142, "withdraw");
    ok(test, Coins.deposit(p) == 10_203 && Coins.wallet(p) == 12_345, "deposit");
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
}
