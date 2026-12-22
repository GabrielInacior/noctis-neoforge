package br.noctis;

import static br.noctis.Noctis.*;

import br.noctis.TradeData.Shop;
import br.noctis.TradeData.Value;
import br.noctis.TradeData.Ware;
import com.mojang.serialization.Codec;
import java.util.ArrayList;
import java.util.Collections;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.Random;
import java.util.UUID;
import net.minecraft.core.component.DataComponents;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.nbt.ListTag;
import net.minecraft.nbt.NbtOps;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.Identifier;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.sounds.SoundSource;
import net.minecraft.world.entity.ExperienceOrb;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.component.BundleContents;
import net.minecraft.world.item.component.ItemContainerContents;
import net.minecraft.world.item.crafting.Ingredient;
import net.minecraft.world.item.crafting.display.SlotDisplayContext;
import net.minecraft.world.level.saveddata.SavedData;
import net.minecraft.world.level.saveddata.SavedDataType;
import net.neoforged.neoforge.common.NeoForge;
import net.neoforged.neoforge.event.entity.player.PlayerEvent;

/**
 * The shops (docs/TRADE.md). Every price is worked out here, on the server, from the catalogue ({@link TradeData}), the standing of the
 * customer and the living world ({@link Realm}); the client only draws what it is told ({@link TradeNet}).
 *
 * <p>Why no loop of buying and selling makes money: a shop never asks less than {@link #BUY_FLOOR} of an item's buy value and never pays
 * more than {@link #SELL_BASE} x {@link #SELL_CEIL} of its sell value (which is never above the buy value); orders pay {@link #ORDER} of the
 * sell value and gather contracts {@link #CONTRACT}; and on top of that no sale pays more than {@link #MARGIN} of what the thing costs to
 * make from bought goods ({@link #cost}, worked out from the recipes actually loaded).
 */
final class Market extends SavedData {
  static final double BUY_FLOOR = .8, BUY_CEIL = 2.5, SELL_BASE = .5, SELL_FLOOR = .5, SELL_CEIL = 1.25, FENCE = .3, ORDER = .7, CONTRACT = .65,
      MARGIN = .9, REPAIR = .9;
  static final int DAY = 24000, BACK_MAX = 10, HISTORY = 7, BLACK_LEVEL = 14, REACH = 8;

  // ------------------------------------------------------------------ the world's side: stock and the price memory

  /** Bundles left and the day the count was last moved; for a price memory, yesterday's and today's multiplier in thousandths. */
  final Map<String, int[]> stock = new HashMap<>();

  static final Codec<Market> CODEC = CompoundTag.CODEC.xmap(Market::fromTag, Market::toTag);
  static final SavedDataType<Market> TYPE = new SavedDataType<>(Identifier.fromNamespaceAndPath("noctis", "market"), () -> new Market(), CODEC);

  static Market book(MinecraftServer s) {
    return s.getDataStorage().computeIfAbsent(TYPE);
  }

  private static Market fromTag(CompoundTag t) {
    var m = new Market();
    for (String k : t.keySet()) m.stock.put(k, t.getIntArray(k).orElse(new int[2]).clone());
    return m;
  }

  private CompoundTag toTag() {
    var t = new CompoundTag();
    for (var e : stock.entrySet()) if (e.getValue().length >= 2) t.putIntArray(e.getKey(), e.getValue().clone());
    return t;
  }

  // ------------------------------------------------------------------ who is dealing with whom

  /** A visit: the shop of one resident, for one player. */
  record Session(UUID npc) {}

  static final Map<UUID, Session> SESSIONS = new HashMap<>();

  /** Everything a price depends on. */
  record Ctx(ServerPlayer p, Denizens.Denizen d, int faction, String shop, WorldBrain.Settlement town, long day, boolean night) {
    String townKey() {
      return town == null ? "wild" : town.id.toString();
    }
  }

  static Ctx ctx(ServerPlayer p, Denizens.Denizen d) {
    var l = (ServerLevel) p.level();
    var b = WorldBrain.get(l);
    var town = b.within(l.dimension().identifier(), d.blockPosition().getX(), d.blockPosition().getZ(), 40, -1);
    return new Ctx(p, d, d.faction(), Denizens.FACTIONS[d.faction()].id() + "/" + Denizens.ROLES[d.role()], town, l.getGameTime() / DAY, NpcBrain.night(l));
  }

  static void init() {
    NeoForge.EVENT_BUS.addListener((PlayerEvent.PlayerChangedDimensionEvent e) -> {
      if (e.getEntity() instanceof ServerPlayer p) visit(p, e.getTo());
    });
    NeoForge.EVENT_BUS.addListener((PlayerEvent.PlayerLoggedOutEvent e) -> SESSIONS.remove(e.getEntity().getUUID()));
    NeoForge.EVENT_BUS.addListener((net.neoforged.neoforge.event.server.ServerStoppedEvent e) -> {
      SESSIONS.clear();
      costs = null;
    });
    NeoForge.EVENT_BUS.addListener((net.neoforged.neoforge.event.OnDatapackSyncEvent e) -> costs = null);
  }

  /** The resident a player is dealing with, if the visit is still good: alive, in the same world, close enough and still willing. */
  static Denizens.Denizen partner(ServerPlayer p) {
    var s = SESSIONS.get(p.getUUID());
    if (s == null) return null;
    if (!(((ServerLevel) p.level()).getEntity(s.npc()) instanceof Denizens.Denizen d) || !d.isAlive() || d.distanceToSqr(p) > REACH * REACH || !willing(p, d)) return null;
    return d;
  }

  /** The resident of each house who keeps its specialty, as an index of {@link Denizens#ROLES}, in the order of the factions. */
  static final int[] SPECIALIST = {3, 0, 1, 2, 4, 1, 0, 0, 0};
  /** Standing at or below which a house is openly hostile and not even its specialist sells. */
  static final int HOSTILE = -50;
  /** What a customer below standing pays on top at a specialist's counter. */
  static final int OUTSIDER_MARKUP = 25;

  /** Below standing with this house: served by its specialist alone, at a markup, with no rank goods. */
  static boolean outsider(ServerPlayer p, int faction) {
    return Denizens.tier(p, faction) < 0;
  }

  /** As far as standing goes, does this resident sell to this player? */
  static boolean serves(ServerPlayer p, Denizens.Denizen d) {
    if (!outsider(p, d.faction())) return true;
    return d.role() == SPECIALIST[d.faction()] && OathStanding.standing(p, OathStanding.PATRONS[d.faction()]) > HOSTILE;
  }

  /** Does this resident still deal with this player? The same walls as a conversation, without saying anything. */
  static boolean willing(ServerPlayer p, Denizens.Denizen d) {
    var l = (ServerLevel) p.level();
    var b = WorldBrain.get(l);
    if (!serves(p, d)) return false;
    if (Peace.effectiveRung(l, p, d.faction(), b.rung(p.getUUID(), d.faction()), l.getGameTime()) >= 3) return false;
    return !(NpcBrain.inForm(p) && NpcBrain.formReaction(d.bloc(), get(p, "path")) == 2);
  }

  static Denizens.Denizen trading(Denizens.Denizen d) {
    for (var e : SESSIONS.values()) if (e.npc().equals(d.getUUID())) return d;
    return null;
  }

  /** The player who is at this resident's counter, so they stand and face them. */
  static ServerPlayer customer(Denizens.Denizen d) {
    for (var e : SESSIONS.entrySet())
      if (e.getValue().npc().equals(d.getUUID()) && d.level().getServer().getPlayerList().getPlayer(e.getKey()) instanceof ServerPlayer p
          && p.level() == d.level() && p.distanceToSqr(d) <= REACH * REACH) return p;
    return null;
  }

  static void open(ServerPlayer p, Denizens.Denizen d) {
    if (!willing(p, d)) return;
    long paid = Coins.deposit(p);
    SESSIONS.put(p.getUUID(), new Session(d.getUUID()));
    send(p, d, paid > 0 ? T.tr("§7%s paid into your wallet.", Coins.words(paid)) : Component.empty());
    d.playSound(d.getNotifyTradeSound(), .8f, 1);
  }

  // ------------------------------------------------------------------ items

  static Item item(String id) {
    return BuiltInRegistries.ITEM.getValue(Identifier.parse(id));
  }

  static String id(ItemStack s) {
    return BuiltInRegistries.ITEM.getKey(s.getItem()).toString();
  }

  static Value value(ItemStack s) {
    return s.isEmpty() ? null : TradeData.VALUES.get(id(s));
  }

  /** The realm's good an item is made of, or -1: a town short of it pays and asks more. */
  static int good(String id, Value v) {
    if (id.endsWith(":blood_vial") || id.endsWith(":ichor")) return Realm.BLOOD;
    return switch (v.group()) {
      case "food", "herbs", "seeds" -> Realm.FOOD;
      case "metals" -> id.contains("silver") ? Realm.SILVER : Realm.STEEL;
      case "gear", "ammo" -> Realm.STEEL;
      case "relics", "gems" -> Realm.RELICS;
      default -> -1;
    };
  }

  // ------------------------------------------------------------------ what things cost to make

  static Map<String, Double> costs;

  /** The cheapest a thing can be had for money: bought, or made from bought things. Infinite when some part of it cannot be bought. */
  static double cost(MinecraftServer server, String id) {
    if (costs == null) costs = costs(server);
    return costs.getOrDefault(id, Double.POSITIVE_INFINITY);
  }

  /** Every recipe the game knows: the loaded recipes, the alchemy stations and the blood press, as (ingredient choices, result, count). */
  record Craft(List<List<String>> parts, String result, int count, String from) {}

  static List<Craft> crafts(MinecraftServer server) {
    var out = new ArrayList<Craft>();
    var context = SlotDisplayContext.fromLevel(server.overworld());
    for (var holder : server.getRecipeManager().getRecipes()) {
      var r = holder.value();
      // a trim gives back the armour it was given; its display names one of them at random, which would price that one as free
      if (r instanceof net.minecraft.world.item.crafting.SmithingTrimRecipe) continue;
      var displays = r.display();
      if (displays.isEmpty()) continue;
      var result = displays.getFirst().result().resolveForFirstStack(context);
      if (result.isEmpty()) continue;
      var parts = new ArrayList<List<String>>();
      for (Ingredient ing : r.placementInfo().ingredients())
        parts.add(ing.items().map(h -> BuiltInRegistries.ITEM.getKey(h.value()).toString()).toList());
      if (!parts.isEmpty()) out.add(new Craft(parts, id(result), result.getCount(), holder.id().identifier().toString()));
    }
    for (var r : Alchemy.RECIPES) {
      var parts = new ArrayList<List<String>>();
      for (String in : r.ingredients()) parts.add(List.of(in));
      out.add(new Craft(parts, "noctis:" + r.result(), r.count(), "station:" + r.result()));
    }
    out.add(new Craft(List.of(List.of("noctis:blood_vial")), "noctis:ichor", 1, "blood_press"));
    villagers(server, out);
    // the same order on every run: what a price comes to must not depend on how a registry happens to be walked
    out.sort(java.util.Comparator.comparing(Craft::from).thenComparing(Craft::result));
    return out;
  }

  /**
   * The vanilla villagers stay vanilla, but goods bought here can be carried to them, so their trades count as recipes too: what they give
   * costs what they ask (at the listed count; their discounts for cured villagers are vanilla's own business).
   */
  private static void villagers(MinecraftServer server, List<Craft> out) {
    var access = server.registryAccess();
    var ops = access.createSerializationContext(com.mojang.serialization.JsonOps.INSTANCE);
    access.lookupOrThrow(net.minecraft.core.registries.Registries.VILLAGER_TRADE).listElements().forEach(holder -> {
      var json = net.minecraft.world.item.trading.VillagerTrade.CODEC.encodeStart(ops, holder.value()).result().orElse(null);
      if (json == null || !json.isJsonObject()) return;
      var o = json.getAsJsonObject();
      var parts = new ArrayList<List<String>>();
      for (String side : new String[] {"wants", "additional_wants"}) {
        if (!o.has(side)) continue;
        var want = o.getAsJsonObject(side);
        for (int i = 0; i < atLeast(want.get("count")); i++) parts.add(List.of(want.get("id").getAsString()));
      }
      var gives = o.getAsJsonObject("gives");
      if (!parts.isEmpty()) out.add(new Craft(parts, gives.get("id").getAsString(), gives.has("count") ? gives.get("count").getAsInt() : 1, "villager:" + holder.key().identifier()));
    });
  }

  /** The smallest a number provider can be. */
  private static int atLeast(com.google.gson.JsonElement n) {
    if (n == null) return 1;
    if (n.isJsonPrimitive()) return Math.max(1, (int) n.getAsDouble());
    var o = n.getAsJsonObject();
    return o.has("min") ? atLeast(o.get("min")) : o.has("value") ? atLeast(o.get("value")) : 1;
  }

  /** The cheapest price in coins of every item that any shop sells, then of everything that can be made from those. */
  static Map<String, Double> costs(MinecraftServer server) {
    var out = new HashMap<String, Double>();
    for (var shop : TradeData.SHOPS.values())
      for (var w : shop.wares()) {
        var v = TradeData.VALUES.get(w.item());
        if (v != null) out.put(w.item(), v.buy() * BUY_FLOOR);
      }
    var crafts = crafts(server);
    var recipes = crafts.stream().filter(c -> !c.from().startsWith("villager:")).toList();
    var villagers = crafts.stream().filter(c -> c.from().startsWith("villager:")).toList();
    settle(out, recipes);
    // one round through the villagers: bought goods to emeralds, then emeralds to their goods. Never round again: their own prices
    // loop on themselves (logs to sticks to emeralds to logs), which is vanilla's business and would make everything look free.
    for (var c : villagers) if (c.result().equals("minecraft:emerald")) relax(out, c);
    for (var c : villagers) if (!c.result().equals("minecraft:emerald")) relax(out, c);
    settle(out, recipes);
    return out;
  }

  private static void settle(Map<String, Double> cost, List<Craft> recipes) {
    for (int pass = 0; pass < 24; pass++) {
      boolean moved = false;
      for (var c : recipes) moved |= relax(cost, c);
      if (!moved) return;
    }
  }

  private static boolean relax(Map<String, Double> cost, Craft c) {
    double sum = 0;
    for (var choice : c.parts()) {
      double best = Double.POSITIVE_INFINITY;
      for (String s : choice) best = Math.min(best, cost.getOrDefault(s, Double.POSITIVE_INFINITY));
      sum += best;
      if (sum == Double.POSITIVE_INFINITY) return false;
    }
    double each = sum / c.count();
    if (each >= cost.getOrDefault(c.result(), Double.POSITIVE_INFINITY) - 1e-6) return false;
    cost.put(c.result(), each);
    return true;
  }

  // ------------------------------------------------------------------ the price

  record Mod(Component label, int pct) {}

  record Price(double mult, List<Component> reasons) {}

  private static Price price(List<Mod> mods, double floor, double ceil) {
    double m = 1;
    var reasons = new ArrayList<Component>();
    for (var x : mods) {
      if (x.pct == 0) continue;
      m *= 1 + x.pct / 100.0;
      reasons.add(T.tr("%s %s%%", x.label, (x.pct > 0 ? "+" : "") + x.pct));
    }
    return new Price(Math.clamp(m, floor, ceil), reasons);
  }

  /** How short (positive) or how full (negative) of this good the town is, in percent. */
  static int scarcity(Ctx c, int good) {
    if (good < 0) return 0;
    var server = c.p.level().getServer();
    var r = Realm.book(server);
    var h = c.town == null ? null : r.holds.get(c.town.id);
    if (h != null) {
      float cons = Economy.CONS[WorldBrain.bloc(c.faction)][good] * c.town.tier;
      if (cons > 0) {
        float days = h.stock[good] / cons;
        return days < .5f ? 35 : days < 1.5f ? 15 : days > 5 ? -10 : 0;
      }
    }
    var fc = r.fac[c.faction];
    return (fc.need & (1 << good)) != 0 ? 20 : (fc.surplus & (1 << good)) != 0 ? -10 : 0;
  }

  /** How much of an attack the town is still paying for, as percent on its prices (Assaults). */
  static int raided(Ctx c) {
    return Assaults.surcharge(Realm.book(c.p.level().getServer()), c.town);
  }

  static int standingPct(Ctx c) {
    var b = WorldBrain.get((ServerLevel) c.p.level());
    return Ladder.pricePct(b.esteem(c.p.getUUID(), c.faction), b.rung(c.p.getUUID(), c.faction));
  }

  /** What the player's past choices are worth at this counter: good regard is a discount (Echoes). */
  static int pastPct(Ctx c) {
    return -Echoes.regard(c.p, c.faction) * Echoes.STEP;
  }

  static int worldPct(Ctx c) {
    return Economy.priceShift(Realm.book(c.p.level().getServer()), c.faction);
  }

  /** Days a turn of a rotating shelf lasts. */
  static final int TURN = 2;

  /** What each house is known for, in the order of {@link Denizens#FACTIONS} (tools/trade_catalog.py holds the same table). */
  static final String[] KNOWN_FOR = {T.n("furniture"), T.n("furs and the hunt"), T.n("arms and armor"), T.n("brews and herbs"),
      T.n("relics and curios"), T.n("ores and metals"), T.n("provisions"), T.n("seeds and gardens"), T.n("building stone and timber")};

  /** Is a ware of a rotating shelf out this turn? Each town turns its shelves on its own count. */
  static boolean out(Ware w, long day, String town) {
    return w.rot() == 0 || Math.floorMod(day / TURN + town.hashCode(), 4L) == w.rot() - 1;
  }

  /** The price move of a house selling its own trade. */
  private static void specialty(Ware w, List<Mod> mods) {
    if (w.spec()) mods.add(new Mod(T.tr("Their own trade"), -12));
  }

  private static void buyMods(Ctx c, String id, Value v, List<Mod> mods) {
    mods.add(new Mod(T.tr("Your standing"), standingPct(c)));
    if (outsider(c.p, c.faction)) mods.add(new Mod(T.tr("Outsider's price"), OUTSIDER_MARKUP));
    mods.add(new Mod(T.tr("War, tolls and shortages"), worldPct(c)));
    int s = scarcity(c, good(id, v));
    mods.add(new Mod(s > 0 ? T.tr("Scarce here") : T.tr("Plentiful here"), s));
    mods.add(new Mod(T.tr("The town was attacked"), raided(c)));
    mods.add(new Mod(T.tr("Your past choices"), pastPct(c)));
  }

  /** What the resident asks for one bundle when {@code left} of {@code max} are on the shelf: the fewer are left, the dearer. */
  static int buyOne(Value v, int n, double mult, int left, int max) {
    double demand = max <= 1 ? 1 : 1 + .3 * (1 - (double) left / max);
    return (int) Math.max(1, Math.ceil(v.buy() * n * Math.clamp(mult * demand, BUY_FLOOR, BUY_CEIL) - 1e-9));
  }

  /** How many of an item sold lately halve what the next one fetches. */
  static double half(Value v) {
    return Math.clamp(600 / Math.max(.5, v.sell()), 3, 96);
  }

  static double glut(Value v, double sold) {
    return Math.max(.2, 1 / (1 + Math.max(0, sold) / half(v)));
  }

  private static Price sellPrice(Ctx c, Shop shop, String id, Value v, boolean fence) {
    var mods = new ArrayList<Mod>();
    if (fence) return new Price(1, new ArrayList<>(List.of(T.tr("A fence pays little and asks nothing"))));
    int standing = standingPct(c);
    mods.add(new Mod(T.tr("Your standing"), standing > 0 ? -standing / 2 : -standing));
    int s = scarcity(c, good(id, v));
    mods.add(new Mod(s > 0 ? T.tr("Scarce here") : T.tr("Plentiful here"), s));
    mods.add(new Mod(T.tr("The town was attacked"), Math.min(20, raided(c))));
    mods.add(new Mod(T.tr("Your past choices"), -pastPct(c)));
    if (shop.favour().contains(id)) mods.add(new Mod(T.tr("They want this"), 20));
    int g = good(id, v);
    if (g == Realm.STEEL && Realm.book(c.p.level().getServer()).warsOf(c.faction) > 0) mods.add(new Mod(T.tr("War"), 12));
    return price(mods, SELL_FLOOR, SELL_CEIL);
  }

  /** The pennies for one unit when {@code sold} of them have been sold lately. */
  static double unit(MinecraftServer server, Value v, String id, double mult, double sold, boolean fence) {
    double u = v.sell() * (fence ? FENCE : SELL_BASE * mult) * glut(v, sold);
    return Math.min(u, MARGIN * cost(server, id));
  }

  /** The running totals for selling 1, 2, ... {@code n} units of a stack in this state of wear. */
  static List<Integer> saleTotals(MinecraftServer server, Value v, String id, double mult, double sold, boolean fence, double wear, int n) {
    var out = new ArrayList<Integer>(n);
    double sum = 0;
    for (int i = 0; i < n; i++) {
      sum += unit(server, v, id, mult, sold + i, fence) * wear;
      out.add((int) Math.floor(sum + 1e-9));
    }
    return out;
  }

  // ------------------------------------------------------------------ the player's side: glut, buy-back and orders

  private static CompoundTag tag(ServerPlayer p, String key) {
    var d = data(p);
    if (!d.contains(key)) d.put(key, new CompoundTag());
    return d.getCompoundOrEmpty(key);
  }

  /** What has been sold lately of an item; it wears off by half every day. */
  static double sold(ServerPlayer p, String id, long now) {
    var e = tag(p, "mktSold").getCompound(id).orElse(null);
    if (e == null) return 0;
    double v = e.getDoubleOr("v", 0) * Math.pow(.5, Math.max(0, now - e.getLongOr("t", now)) / (double) DAY);
    return v < .05 ? 0 : v;
  }

  static void sold(ServerPlayer p, String id, double value, long now) {
    var all = tag(p, "mktSold");
    if (value <= 0) {
      all.remove(id);
      return;
    }
    var e = new CompoundTag();
    e.putDouble("v", value);
    e.putLong("t", now);
    all.put(id, e);
  }

  /** What was sold and can be had back for the same money, newest first, for a day. */
  record Back(ItemStack stack, int price, long time) {}

  static List<Back> back(ServerPlayer p, long now) {
    var out = new ArrayList<Back>();
    var ops = p.level().registryAccess().createSerializationContext(NbtOps.INSTANCE);
    var list = data(p).getListOrEmpty("mktBack");
    for (int i = 0; i < list.size(); i++) {
      var e = list.getCompoundOrEmpty(i);
      if (now - e.getLongOr("t", 0) >= DAY) continue;
      var stack = e.get("item") == null ? ItemStack.EMPTY : ItemStack.CODEC.parse(ops, e.get("item")).result().orElse(ItemStack.EMPTY);
      if (!stack.isEmpty()) out.add(new Back(stack, e.getIntOr("price", 0), e.getLongOr("t", 0)));
    }
    return out;
  }

  private static void saveBack(ServerPlayer p, List<Back> list) {
    var ops = p.level().registryAccess().createSerializationContext(NbtOps.INSTANCE);
    var out = new ListTag();
    for (var b : list.subList(0, Math.min(BACK_MAX, list.size()))) {
      var e = new CompoundTag();
      e.put("item", ItemStack.CODEC.encodeStart(ops, b.stack).getOrThrow());
      e.putInt("price", b.price);
      e.putLong("t", b.time);
      out.add(e);
    }
    data(p).put("mktBack", out);
  }

  // ------------------------------------------------------------------ the shelves

  /** A ware of this visit: its catalogue line, where its stock is kept and how much it holds today. */
  record Shelf(Ware w, String key, int max, int restock) {}

  private Shelf shelf(Ctx c, Ware w, String where, int index, boolean bare) {
    int max = bare && index % 2 == 1 ? 0 : w.stock();
    int restock = raided(c) > 0 ? Math.max(1, w.restock() / 2) : w.restock();
    return new Shelf(w, c.townKey() + "|" + where + "|" + w.item(), max, restock);
  }

  /** Bundles on the shelf now; restocks what the days have brought. */
  int left(Shelf s, long day) {
    var e = stock.get(s.key);
    if (e == null) {
      e = new int[] {s.w.stock(), (int) day};
      stock.put(s.key, e);
      setDirty();
    }
    long periods = (day - e[1]) / Math.max(1, s.w.every());
    if (periods > 0) {
      e[0] = (int) Math.min(s.w.stock(), e[0] + periods * s.restock);
      e[1] += (int) (periods * Math.max(1, s.w.every()));
      setDirty();
    }
    return Math.min(e[0], s.max);
  }

  private void take(Shelf s, int n) {
    var e = stock.get(s.key);
    if (e != null) {
      e[0] = Math.max(0, e[0] - n);
      setDirty();
    }
  }

  /** The last days' price level of a good in this town, oldest first, today last (thousandths of the plain price). */
  private List<Integer> history(Ctx c, int good) {
    int now = (int) Math.round(1000 * (1 + scarcity(c, good) / 100.0) * (1 + worldPct(c) / 100.0) * (1 + raided(c) / 100.0));
    String key = "t|" + c.townKey() + "|" + c.faction + "|" + good;
    var e = stock.get(key);
    // e[0] is the day of the last entry, the rest the levels
    if (e == null || e.length < 2) e = new int[] {(int) c.day, now};
    else if (e[0] != (int) c.day) {
      var next = new int[Math.min(HISTORY + 1, e.length + 1)];
      System.arraycopy(e, e.length - (next.length - 2), next, 1, next.length - 2);
      next[0] = (int) c.day;
      e = next;
    }
    if (e[e.length - 1] != now || stock.get(key) != e) {
      e[e.length - 1] = now;
      stock.put(key, e);
      setDirty();
    }
    var out = new ArrayList<Integer>();
    for (int i = 1; i < e.length; i++) out.add(e[i]);
    return out;
  }

  static int trend(List<Integer> history) {
    if (history.size() < 2) return 0;
    int now = history.getLast(), was = history.get(history.size() - 2);
    return now > was + 20 ? 1 : now < was - 20 ? -1 : 0;
  }

  // ------------------------------------------------------------------ locks

  private static final Component OPEN = Component.empty();

  /** Goods of another realm are sold only to somebody who has stood in it: coins never stand in for the road there. */
  static final java.util.Set<String> LIMIAR_GOODS = java.util.Set.of("spirit_pearl", "spirit_quartz", "mirror_silver", "spirit_quartz_ore", "mirror_silver_ore");

  static final java.util.Set<String> NETHER_GOODS = java.util.Set.of("minecraft:blaze_powder", "minecraft:nether_wart", "minecraft:netherite_scrap",
      "minecraft:quartz", "minecraft:glowstone_dust", "minecraft:glowstone");

  /** Remembers the realms a player has set foot in. */
  static void visit(ServerPlayer p, net.minecraft.resources.ResourceKey<net.minecraft.world.level.Level> realm) {
    if (realm == Noctis.REALM) Noctis.data(p).putBoolean("beenLimiar", true);
    else if (realm == net.minecraft.world.level.Level.NETHER) Noctis.data(p).putBoolean("beenNether", true);
  }

  private static Component realmLock(ServerPlayer p, String item) {
    visit(p, p.level().dimension());
    if (p.isCreative()) return OPEN;
    if (LIMIAR_GOODS.contains(item) && !Noctis.data(p).getBooleanOr("beenLimiar", false)) return T.tr("Cross to the Limiar first");
    if (NETHER_GOODS.contains(item) && !Noctis.data(p).getBooleanOr("beenNether", false)) return T.tr("Walk the Nether first");
    return OPEN;
  }

  /** Why this ware is not for this customer (and how that changes), or an empty text. */
  static Component lock(Ctx c, Ware w) {
    var p = c.p;
    if (w.pact() != 0 && get(p, "path") != w.pact() && !p.isCreative()) return T.tr("Only for the %s pact", T.tr(Exclusive.NAMES[w.pact()]));
    var far = realmLock(p, w.item());
    if (far != OPEN) return far;
    int level = Math.max(w.level(), Denizens.wareLevel(w.item().substring(w.item().indexOf(':') + 1), new ItemStack(item(w.item()))));
    if (Web.level(p) < level && !p.isCreative()) return T.tr("Needs Blood Level %s", level);
    // an outsider the specialist serves may have the open goods, and nothing that takes standing
    if (w.tier() > Math.max(1, Denizens.tier(p, c.faction))) return T.tr("Needs standing %s with %s", 25 * (w.tier() - 1), Denizens.FACTIONS[c.faction].title());
    if (w.tier() > c.d.rank() + 1) return T.tr("Ask a more senior member of the house");
    return OPEN;
  }

  // ------------------------------------------------------------------ orders and the black market

  /** A standing order: bring this many, be paid this much, once a day. */
  record Order(int index, String item, int count, int pay) {}

  static List<Order> orders(MinecraftServer server, Ctx c, Shop shop) {
    var pool = new ArrayList<String>();
    for (var e : TradeData.VALUES.entrySet()) {
      var v = e.getValue();
      if ((shop.wants().contains(v.group()) || shop.favour().contains(e.getKey())) && !shop.taboo().contains(e.getKey()) && v.sell() >= 1 && v.sell() <= 60
          && !v.group().equals("gear") && !v.group().equals("deco")) pool.add(e.getKey());
    }
    Collections.sort(pool);
    Collections.shuffle(pool, new Random((c.shop + c.townKey() + c.day).hashCode() * 2654435761L));
    var out = new ArrayList<Order>();
    for (int i = 0; i < pool.size() && out.size() < 2; i++) {
      var v = TradeData.VALUES.get(pool.get(i));
      int count = (int) Math.clamp(Math.round(240 / v.sell()), 2, 48);
      if (Realm.book(server).warsOf(c.faction) > 0) count = Math.min(64, count * 3 / 2);
      int pay = (int) Math.floor(count * Math.min(ORDER * v.sell(), MARGIN * cost(server, pool.get(i))));
      if (pay > 0) out.add(new Order(out.size(), pool.get(i), count, pay));
    }
    return out;
  }

  private static String orderKey(Ctx c, Order o) {
    return c.day + "|" + c.townKey() + "|" + c.shop + "|" + o.index;
  }

  static boolean orderDone(Ctx c, Order o) {
    return tag(c.p, "mktOrders").contains(orderKey(c, o));
  }

  private static boolean blackOpen(Ctx c) {
    return c.d.role() == 0 && c.night;
  }

  /** The four things the back room has tonight in this town, as indices into the black market's pool. */
  static List<Integer> blackPicks(Ctx c) {
    var pool = TradeData.shop("black").wares();
    var all = new ArrayList<Integer>();
    for (int i = 0; i < pool.size(); i++) all.add(i);
    Collections.shuffle(all, new Random((c.townKey() + c.faction + "/" + c.day).hashCode() * 2654435761L));
    return all.subList(0, Math.min(4, all.size()));
  }

  private static Price blackPrice(Ctx c) {
    return price(new ArrayList<>(List.of(new Mod(T.tr("Smuggled"), 120), new Mod(T.tr("The town was attacked"), raided(c)))), 1.5, 3);
  }

  // ------------------------------------------------------------------ what a resident shows

  private static Component name(ItemStack s) {
    return s.getHoverName();
  }

  private TradeNet.Row buyRow(Ctx c, String key, Shelf s, Price price, Component lock) {
    var v = TradeData.VALUES.get(s.w.item());
    var stack = new ItemStack(item(s.w.item()), s.w.n());
    int left = left(s, c.day);
    var totals = new ArrayList<Integer>();
    int sum = 0;
    for (int i = 0; i < Math.min(left, 64); i++) totals.add(sum += buyOne(v, s.w.n(), price.mult, left - i, s.w.stock()));
    if (totals.isEmpty()) totals.add(buyOne(v, s.w.n(), price.mult, 0, s.w.stock()));
    if (lock.getString().isEmpty()) {
      if (s.max == 0) lock = T.tr("Bare shelves: the town was sacked");
      else if (left <= 0) lock = T.tr("Sold out. More in %s days", Math.max(1, s.w.every() - (c.day - stock.get(s.key)[1])));
    }
    var reasons = new ArrayList<>(price.reasons);
    if (left < s.w.stock() && s.w.stock() > 1) reasons.add(T.tr("Demand: the fewer are left, the dearer"));
    Component note = s.w.cost() == null ? Component.empty() : T.tr("Also takes %s %s", s.w.costCount(), name(new ItemStack(item(s.w.cost()))));
    var history = history(c, good(s.w.item(), v));
    return new TradeNet.Row(key, stack, name(stack), v.group(), s.w.n(), left, s.w.stock(), trend(history), lock, note, reasons, totals, history);
  }

  private static double wear(ItemStack s) {
    return s.isDamageableItem() ? Math.max(0, 1 - s.getDamageValue() / (double) s.getMaxDamage()) : 1;
  }

  /** Can a shop take this stack at all? Not what still has something inside. */
  static boolean sellable(ItemStack s) {
    if (s.isEmpty() || Coins.worth(s) > 0) return false;
    var box = s.getOrDefault(DataComponents.CONTAINER, ItemContainerContents.EMPTY);
    if (box.nonEmptyItemCopyStream().findAny().isPresent()) return false;
    var bag = s.getOrDefault(DataComponents.BUNDLE_CONTENTS, BundleContents.EMPTY);
    var v = value(s);
    return bag.isEmpty() && v != null && v.sell() > 0;
  }

  private static boolean takes(Shop shop, String id, Value v, boolean fence) {
    return fence || (shop.wants().contains(v.group()) || shop.favour().contains(id)) && !shop.taboo().contains(id);
  }

  private List<TradeNet.Row> sellRows(Ctx c, Shop shop, boolean fence) {
    var p = c.p;
    var server = p.level().getServer();
    long now = p.level().getGameTime();
    var rows = new ArrayList<TradeNet.Row>();
    var inv = p.getInventory();
    var seen = new ArrayList<ItemStack>();
    for (int i = 0; i < 36; i++) {
      var s = inv.getItem(i);
      if (!sellable(s) || seen.stream().anyMatch(x -> ItemStack.isSameItemSameComponents(x, s))) continue;
      String id = id(s);
      var v = value(s);
      if (!takes(shop, id, v, fence)) continue;
      seen.add(s);
      int owned = count(p, s);
      var price = sellPrice(c, shop, id, v, fence);
      double before = sold(p, id, now);
      var totals = saleTotals(server, v, id, price.mult, before, fence, wear(s), Math.min(owned, 256));
      if (totals.isEmpty()) continue;
      var reasons = new ArrayList<>(price.reasons);
      if (glut(v, before) < .97) reasons.add(T.tr("Market flooded %s%%", (int) Math.round((glut(v, before) - 1) * 100)));
      if (wear(s) < 1) reasons.add(T.tr("Worn %s%%", -(int) Math.round((1 - wear(s)) * 100)));
      var history = history(c, good(id, v));
      rows.add(new TradeNet.Row(i + ":" + id, s.copyWithCount(1), name(s), v.group(), 1, owned, owned, trend(history), OPEN, Component.empty(), reasons, totals, history));
    }
    return rows;
  }

  static int count(ServerPlayer p, ItemStack like) {
    int n = 0;
    for (int i = 0; i < 36; i++) if (ItemStack.isSameItemSameComponents(p.getInventory().getItem(i), like)) n += p.getInventory().getItem(i).getCount();
    return n;
  }

  private static int countItem(ServerPlayer p, Item item) {
    int n = 0;
    for (int i = 0; i < 36; i++) {
      var s = p.getInventory().getItem(i);
      if (s.is(item)) n += s.getCount();
    }
    return n;
  }

  private static void remove(ServerPlayer p, java.util.function.Predicate<ItemStack> which, int n) {
    var inv = p.getInventory();
    for (int i = 35; i >= 0 && n > 0; i--) {
      var s = inv.getItem(i);
      if (s.isEmpty() || !which.test(s)) continue;
      int k = Math.min(n, s.getCount());
      s.shrink(k);
      n -= k;
    }
    inv.setChanged();
  }

  private static void give(ServerPlayer p, ItemStack stack) {
    while (!stack.isEmpty()) {
      var part = stack.split(Math.min(stack.getCount(), stack.getMaxStackSize()));
      if (!p.getInventory().add(part)) p.drop(part, false);
    }
  }

  /** What mending costs at a smith: a share of the thing's value for the share of it that is worn out. */
  static int repairPrice(Ctx c, ItemStack s) {
    var v = value(s);
    double base = v != null ? v.buy() : s.getMaxDamage() * .4;
    double mult = Math.clamp((1 + standingPct(c) / 100.0) * (1 + worldPct(c) / 100.0), 1, BUY_CEIL);
    return (int) Math.max(1, Math.ceil(base * REPAIR * mult * s.getDamageValue() / s.getMaxDamage()));
  }

  TradeNet.View view(ServerPlayer p, Denizens.Denizen d, Component status) {
    var c = ctx(p, d);
    var server = p.level().getServer();
    var shop = TradeData.shop(c.shop);
    var tabs = new ArrayList<TradeNet.Tab>();
    boolean bare = raided(c) >= 20;

    var buy = new ArrayList<TradeNet.Row>();
    boolean stranger = outsider(p, c.faction);
    if (d.role() == 3 && !stranger) {
      for (var lesson : Lessons.offers(d, p)) buy.add(lessonRow(c, lesson));
    }
    var own = new java.util.HashSet<String>();
    for (int i = 0; i < shop.wares().size(); i++) {
      var w = shop.wares().get(i);
      if (!out(w, c.day, c.townKey())) continue;
      var v = TradeData.VALUES.get(w.item());
      var mods = new ArrayList<Mod>();
      buyMods(c, w.item(), v, mods);
      specialty(w, mods);
      if (w.spec()) own.add("w:" + i);
      buy.add(buyRow(c, "w:" + i, shelf(c, w, c.shop, i, bare), price(mods, BUY_FLOOR, BUY_CEIL), lock(c, w)));
    }
    // the house's own trade leads the counter; what is open comes first, what is locked below it
    buy.sort((a, b) -> Boolean.compare(!own.contains(a.key()), !own.contains(b.key())));
    // what is only sold out keeps its place on the shelf
    buy.sort((a, b) -> Boolean.compare(a.locked() && a.have() > 0, b.locked() && b.have() > 0));
    tabs.add(new TradeNet.Tab("buy", T.tr("Buy"), false, T.tr("The shelves are empty."), buy));
    tabs.add(new TradeNet.Tab("sell", T.tr("Sell"), true, T.tr("Nothing you carry is bought here."), sellRows(c, shop, false)));

    var back = new ArrayList<TradeNet.Row>();
    var list = back(p, p.level().getGameTime());
    for (int i = 0; i < list.size(); i++) {
      var b = list.get(i);
      back.add(new TradeNet.Row(Integer.toString(i), b.stack.copy(), name(b.stack), group(b.stack), b.stack.getCount(), 1, 1, 0, OPEN, Component.empty(),
          List.of(T.tr("At the price you were paid, for one day")), List.of(b.price), List.of()));
    }
    tabs.add(new TradeNet.Tab("back", T.tr("Buy back"), false, T.tr("You have sold nothing lately."), back));

    var orders = new ArrayList<TradeNet.Row>();
    // a stranger buys and sells, and is trusted with nothing else
    for (var o : stranger ? List.<Order>of() : orders(server, c, shop)) {
      var stack = new ItemStack(item(o.item), Math.min(o.count, item(o.item).getDefaultMaxStackSize()));
      int have = countItem(p, item(o.item));
      Component lock = orderDone(c, o) ? T.tr("Delivered. A new order tomorrow") : have < o.count ? T.tr("You carry %s of %s", have, o.count) : OPEN;
      orders.add(new TradeNet.Row(Integer.toString(o.index), stack, name(stack), group(stack), o.count, have, 1, 0, lock, T.tr("Deliver %s", o.count),
          List.of(T.tr("Better than the counter price, once a day, and it does not flood the market")), List.of(o.pay), List.of()));
    }
    if (!stranger) tabs.add(new TradeNet.Tab("order", T.tr("Orders"), true, T.tr("No orders today."), orders));

    if (d.role() == 1 && !stranger) {
      var mend = new ArrayList<TradeNet.Row>();
      var inv = p.getInventory();
      for (int i = 0; i < inv.getContainerSize(); i++) {
        var s = inv.getItem(i);
        if (s.isEmpty() || !s.isDamageableItem() || s.getDamageValue() == 0) continue;
        mend.add(new TradeNet.Row(i + ":" + id(s), s.copy(), name(s), group(s), 1, 1, 1, 0, OPEN, T.tr("%s of %s wear left", s.getMaxDamage() - s.getDamageValue(), s.getMaxDamage()),
            List.of(T.tr("A smith mends what you carry and wear")), List.of(repairPrice(c, s)), List.of()));
      }
      tabs.add(new TradeNet.Tab("repair", T.tr("Repair"), false, T.tr("Nothing needs mending."), mend));
    }

    if (blackOpen(c) && !stranger) {
      var black = new ArrayList<TradeNet.Row>();
      var pool = TradeData.shop("black").wares();
      var price = blackPrice(c);
      for (int i : blackPicks(c)) {
        var w = pool.get(i);
        Component lock = Web.level(p) < Math.max(BLACK_LEVEL, w.level()) && !p.isCreative() ? T.tr("Needs Blood Level %s", Math.max(BLACK_LEVEL, w.level()))
            : w.pact() != 0 && get(p, "path") != w.pact() && !p.isCreative() ? T.tr("Only for the %s pact", T.tr(Exclusive.NAMES[w.pact()])) : realmLock(p, w.item());
        black.add(buyRow(c, "b:" + i, shelf(c, w, "black", i, false), price, lock));
      }
      tabs.add(new TradeNet.Tab("black", T.tr("Back room"), false, T.tr("Nothing tonight."), black));
      tabs.add(new TradeNet.Tab("fence", T.tr("Fence"), true, T.tr("Nothing you carry has a price."), sellRows(c, shop, true)));
    }

    var f = Denizens.FACTIONS[c.faction];
    var house = T.tr("%s • known for %s", f.title(), T.tr(KNOWN_FOR[c.faction]));
    return new TradeNet.View(true, d.getId(), d.getName(), house, greeting(c), Coins.wallet(p), f.clan(), status, tabs);
  }

  private static String group(ItemStack s) {
    var v = value(s);
    return v == null ? "misc" : v.group();
  }

  /** What the resident says over the counter: the town's trouble first, then what they think of the customer. */
  static Component greeting(Ctx c) {
    var server = c.p.level().getServer();
    int tier = Denizens.tier(c.p, c.faction);
    if (raided(c) > 0) return T.tr("We are still counting our dead. Buy what is left.");
    if (standingPct(c) > 0) return T.tr("Coin first. I have not forgotten what you did.");
    if (tier < 0) return T.tr("Silver is silver. You will pay what strangers pay.");
    if (tier >= 4) return T.tr("For you, the good shelf. Always.");
    if (Realm.book(server).warsOf(c.faction) > 0) return T.tr("There is a war on. Everything costs more than it did.");
    if (tier >= 2) return T.tr("Welcome back. The house remembers its friends.");
    if (c.d.role() == 0 && c.night) return T.tr("Quiet hours. Some things are only sold now.");
    return switch (Denizens.FACTIONS[c.faction].clan()) {
      case 1 -> T.tr("Come in. Mind the stock; it was not cheap to bottle.");
      case 2 -> T.tr("Look all you like. Pay for what you take.");
      default -> T.tr("State your business. Silver is counted twice here.");
    };
  }

  private TradeNet.Row lessonRow(Ctx c, Lessons.Lesson l) {
    var scroll = Lessons.scroll(l.art());
    double mult = lessonMult(c);
    int price = (int) Math.ceil(l.price() * mult);
    var reasons = new ArrayList<Component>();
    int standing = standingPct(c);
    if (standing != 0) reasons.add(T.tr("%s %s%%", T.tr("Your standing"), (standing > 0 ? "+" : "") + standing));
    Component note = l.ichor() == 0 ? Component.empty() : T.tr("Also takes %s %s", l.ichor(), name(new ItemStack(Foundry.item("ichor"))));
    return new TradeNet.Row("lesson:" + l.art().id(), scroll, name(scroll), "lesson", 1, 1, 1, 0, OPEN, note, reasons, List.of(price), List.of());
  }

  static double lessonMult(Ctx c) {
    return Math.clamp((1 + standingPct(c) / 100.0) * (1 + pastPct(c) / 100.0), BUY_FLOOR, BUY_CEIL);
  }

  static void send(ServerPlayer p, Denizens.Denizen d, Component status) {
    var view = book(p.level().getServer()).view(p, d, status);
    if (p.connection != null && p.connection.hasChannel(TradeNet.View.TYPE)) Perf.send(p, view);
  }

  static void close(ServerPlayer p) {
    SESSIONS.remove(p.getUUID());
    if (p.connection != null && p.connection.hasChannel(TradeNet.View.TYPE)) Perf.send(p, TradeNet.View.closed());
  }

  // ------------------------------------------------------------------ deals

  /** Everything a client may ask. Returns whether something changed hands. */
  static boolean act(ServerPlayer p, TradeNet.Act a) {
    if (a.op().equals("close")) {
      SESSIONS.remove(p.getUUID());
      return false;
    }
    var d = partner(p);
    if (d == null) {
      close(p);
      return false;
    }
    var m = book(p.level().getServer());
    var done = new boolean[1];
    Component result = Component.empty();
    if (a.op().equals("deal") && !a.lines().isEmpty()) {
      result = m.deal(p, d, a.lines(), done);
    }
    if (done[0]) {
      d.playSound(d.getNotifyTradeSound(), .8f, 1);
      d.mind.remember(NpcBrain.Mem.TRADED, p.getUUID(), p.level().getGameTime(), 5);
      rewards(p, d);
    }
    send(p, d, result);
    return done[0];
  }

  /** A basket. What it costs is checked as a whole before anything moves, so a purse that falls short buys nothing. */
  private Component deal(ServerPlayer p, Denizens.Denizen d, List<TradeNet.Line> lines, boolean[] done) {
    var seen = new java.util.HashSet<String>();
    var view = view(p, d, Component.empty());
    long bill = 0;
    for (var line : lines) {
      if (!seen.add(line.tab() + "|" + line.key())) return Component.empty();
      var tab = view.tabs().stream().filter(t -> t.id().equals(line.tab())).findFirst().orElse(null);
      var row = tab == null ? null : tab.rows().stream().filter(r -> r.key().equals(line.key())).findFirst().orElse(null);
      if (row == null) return T.tr("§cThe shelves have changed. Look again.");
      if (!tab.gain() && !row.locked()) bill += row.totals().get(Math.clamp(line.qty(), 1, row.totals().size()) - 1);
    }
    if (bill > Coins.wallet(p)) return poor((int) Math.min(bill, Integer.MAX_VALUE));
    long before = Coins.wallet(p);
    Component last = Component.empty();
    int moved = 0;
    for (var line : lines) {
      var one = new boolean[1];
      var c = ctx(p, d);
      int qty = Math.max(1, Math.min(line.qty(), 100_000));
      var said = switch (line.tab()) {
        case "buy" -> line.key().startsWith("lesson:") ? buyLesson(c, line.key().substring(7), one) : buyWare(c, line.key(), qty, one);
        case "black" -> buyBlack(c, line.key(), qty, one);
        case "sell" -> sell(c, line.key(), qty, false, one);
        case "fence" -> sell(c, line.key(), qty, true, one);
        case "back" -> buyBack(c, line.key(), one);
        case "order" -> deliver(c, line.key(), one);
        case "repair" -> repair(c, line.key(), one);
        default -> Component.empty();
      };
      // the screen asks for one buy-back, order or repair at a time
      if (one[0]) {
        done[0] = true;
        moved++;
        last = said;
      } else if (!said.getString().isEmpty()) last = said;
    }
    long change = Coins.wallet(p) - before;
    return moved > 1 ? change < 0 ? T.tr("§aPaid %s.", Coins.words(-change)) : T.tr("§aReceived %s.", Coins.words(change)) : last;
  }

  /** A little esteem and experience for custom, but never faster than a person could honestly earn it. */
  private static void rewards(ServerPlayer p, Denizens.Denizen d) {
    long now = p.level().getGameTime();
    String key = "mktRegard" + d.faction();
    if (now < data(p).getLongOr(key, 0)) return;
    data(p).putLong(key, now + 2400);
    Ladder.traded(p, d.faction());
    p.level().addFreshEntity(new ExperienceOrb(p.level(), d.getX(), d.getY() + .5, d.getZ(), 3 + p.getRandom().nextInt(4)));
  }

  private static Component poor(int total) {
    return T.tr("§cYou cannot pay %s.", Coins.words(total));
  }

  private Component buy(Ctx c, Shelf s, Price price, Component lock, int qty, boolean[] done) {
    var p = c.p;
    var v = TradeData.VALUES.get(s.w.item());
    if (!lock.getString().isEmpty()) return T.tr("§c%s", lock);
    int left = left(s, c.day);
    if (left <= 0) return T.tr("§cSold out.");
    qty = Math.min(qty, left);
    Item extra = s.w.cost() == null ? null : item(s.w.cost());
    if (extra != null) {
      int held = countItem(p, extra);
      if (held < s.w.costCount()) return T.tr("§cAlso takes %s %s", s.w.costCount(), name(new ItemStack(extra)));
      qty = Math.min(qty, held / s.w.costCount());
    }
    int total = 0;
    for (int i = 0; i < qty; i++) total += buyOne(v, s.w.n(), price.mult, left - i, s.w.stock());
    if (!Coins.pay(p, total)) return poor(total);
    if (extra != null) {
      var e = extra;
      remove(p, x -> x.is(e), s.w.costCount() * qty);
    }
    var stack = new ItemStack(item(s.w.item()), s.w.n() * qty);
    var shown = name(stack.copyWithCount(1));
    take(s, qty);
    give(p, stack);
    done[0] = true;
    return T.tr("§aBought %s x %s for %s.", s.w.n() * qty, shown, Coins.words(total));
  }

  private static int index(String key, String prefix, int size) {
    if (!key.startsWith(prefix)) return -1;
    try {
      int i = Integer.parseInt(key.substring(prefix.length()));
      return i < 0 || i >= size ? -1 : i;
    } catch (NumberFormatException e) {
      return -1;
    }
  }

  private Component buyWare(Ctx c, String key, int qty, boolean[] done) {
    var shop = TradeData.shop(c.shop);
    int i = index(key, "w:", shop.wares().size());
    if (i < 0) return Component.empty();
    var w = shop.wares().get(i);
    if (!out(w, c.day, c.townKey())) return Component.empty();
    var mods = new ArrayList<Mod>();
    buyMods(c, w.item(), TradeData.VALUES.get(w.item()), mods);
    specialty(w, mods);
    return buy(c, shelf(c, w, c.shop, i, raided(c) >= 20), price(mods, BUY_FLOOR, BUY_CEIL), lock(c, w), qty, done);
  }

  private Component buyBlack(Ctx c, String key, int qty, boolean[] done) {
    var pool = TradeData.shop("black").wares();
    int i = index(key, "b:", pool.size());
    if (i < 0 || !blackOpen(c) || !blackPicks(c).contains(i)) return Component.empty();
    var w = pool.get(i);
    var p = c.p;
    if (!p.isCreative() && (Web.level(p) < Math.max(BLACK_LEVEL, w.level()) || w.pact() != 0 && get(p, "path") != w.pact())) return T.tr("§cThat is not for you.");
    var out = buy(c, shelf(c, w, "black", i, false), blackPrice(c), realmLock(p, w.item()), qty, done);
    // word gets round: one deal in three costs a little of the house's good opinion
    if (done[0] && p.getRandom().nextInt(3) == 0) {
      var l = (ServerLevel) p.level();
      WorldBrain.get(l).adjustEsteem(p.getUUID(), p.getPlainTextName(), c.faction, -2, l.getGameTime());
    }
    return out;
  }

  private Component buyLesson(Ctx c, String art, boolean[] done) {
    var p = c.p;
    if (c.d.role() != 3) return Component.empty();
    var lesson = Lessons.offers(c.d, p).stream().filter(l -> l.art().id().equals(art)).findFirst().orElse(null);
    if (lesson == null) return Component.empty();
    var ichor = Foundry.item("ichor");
    if (countItem(p, ichor) < lesson.ichor()) return T.tr("§cAlso takes %s %s", lesson.ichor(), name(new ItemStack(ichor)));
    // one scroll of an art at a time: it is read once, so a second would be money thrown away
    for (int i = 0; i < 36; i++)
      if (Lessons.art(p.getInventory().getItem(i)) == lesson.art()) return T.tr("§7You already carry that scroll.");
    int price = (int) Math.ceil(lesson.price() * lessonMult(c));
    if (!Coins.pay(p, price)) return poor(price);
    if (lesson.ichor() > 0) remove(p, x -> x.is(ichor), lesson.ichor());
    give(p, Lessons.scroll(lesson.art()));
    done[0] = true;
    return T.tr("§aThe lesson is yours for %s.", Coins.words(price));
  }

  /** The stack a row key "slot:item" points at, if it is still that item. */
  private static ItemStack at(ServerPlayer p, String key, int slots) {
    int colon = key.indexOf(':');
    if (colon < 1) return ItemStack.EMPTY;
    int slot = index(key.substring(0, colon), "", slots);
    if (slot < 0) return ItemStack.EMPTY;
    var s = p.getInventory().getItem(slot);
    return !s.isEmpty() && id(s).equals(key.substring(colon + 1)) ? s : ItemStack.EMPTY;
  }

  private Component sell(Ctx c, String key, int qty, boolean fence, boolean[] done) {
    var p = c.p;
    if (fence && !blackOpen(c)) return Component.empty();
    var s = at(p, key, 36);
    var shop = TradeData.shop(c.shop);
    if (!sellable(s) || !takes(shop, id(s), value(s), fence)) return T.tr("§cNot bought here.");
    var like = s.copy();
    String id = id(like);
    var v = value(like);
    long now = p.level().getGameTime();
    qty = Math.min(qty, count(p, like));
    var price = sellPrice(c, shop, id, v, fence);
    double before = sold(p, id, now);
    var totals = saleTotals(p.level().getServer(), v, id, price.mult, before, fence, wear(like), qty);
    int total = totals.isEmpty() ? 0 : totals.getLast();
    if (total <= 0) return T.tr("§7That is not worth a penny today.");
    // sell no more than what the money paid for: the last units may add nothing
    while (qty > 1 && totals.get(qty - 2) == total) qty--;
    remove(p, x -> ItemStack.isSameItemSameComponents(x, like), qty);
    Coins.add(p, total);
    sold(p, id, before + qty, now);
    var list = new ArrayList<>(back(p, now));
    list.addFirst(new Back(like.copyWithCount(qty), total, now));
    saveBack(p, list);
    done[0] = true;
    return T.tr("§aSold %s x %s for %s.", qty, name(like), Coins.words(total));
  }

  private Component buyBack(Ctx c, String key, boolean[] done) {
    var p = c.p;
    long now = p.level().getGameTime();
    var list = new ArrayList<>(back(p, now));
    int i = index(key, "", list.size());
    if (i < 0) return Component.empty();
    var b = list.get(i);
    if (!Coins.pay(p, b.price)) return poor(b.price);
    list.remove(i);
    saveBack(p, list);
    sold(p, id(b.stack), sold(p, id(b.stack), now) - b.stack.getCount(), now);
    var shown = name(b.stack);
    int n = b.stack.getCount();
    give(p, b.stack.copy());
    done[0] = true;
    return T.tr("§aBought back %s x %s for %s.", n, shown, Coins.words(b.price));
  }

  private Component deliver(Ctx c, String key, boolean[] done) {
    var p = c.p;
    var list = orders(p.level().getServer(), c, TradeData.shop(c.shop));
    int i = index(key, "", list.size());
    if (i < 0) return Component.empty();
    var o = list.get(i);
    var item = item(o.item);
    if (orderDone(c, o)) return T.tr("§7That order is filled.");
    // only sound goods: nothing worn, nothing with something done to it
    var plain = new ItemStack(item);
    if (count(p, plain) < o.count) return T.tr("§cBring %s undamaged %s.", o.count, name(plain));
    remove(p, x -> ItemStack.isSameItemSameComponents(x, plain), o.count);
    Coins.add(p, o.pay);
    var done0 = tag(p, "mktOrders");
    for (String k : new ArrayList<>(done0.keySet())) if (!k.startsWith(c.day + "|")) done0.remove(k);
    done0.putBoolean(orderKey(c, o), true);
    done[0] = true;
    return T.tr("§aOrder filled: %s paid.", Coins.words(o.pay));
  }

  private Component repair(Ctx c, String key, boolean[] done) {
    var p = c.p;
    if (c.d.role() != 1) return Component.empty();
    var s = at(p, key, p.getInventory().getContainerSize());
    if (s.isEmpty() || !s.isDamageableItem() || s.getDamageValue() == 0) return Component.empty();
    int price = repairPrice(c, s);
    if (!Coins.pay(p, price)) return poor(price);
    s.setDamageValue(0);
    p.level().playSound(null, p.blockPosition(), net.minecraft.sounds.SoundEvents.ANVIL_USE, SoundSource.NEUTRAL, .5f, 1.2f);
    done[0] = true;
    return T.tr("§aMended for %s.", Coins.words(price));
  }
}
