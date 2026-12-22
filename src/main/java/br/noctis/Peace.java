package br.noctis;

import static net.minecraft.commands.Commands.argument;
import static net.minecraft.commands.Commands.literal;

import br.noctis.RaidForces.Role;
import br.noctis.WorldBrain.Cause;
import com.mojang.brigadier.arguments.StringArgumentType;
import java.util.ArrayList;
import java.util.List;
import java.util.UUID;
import net.minecraft.commands.CommandSourceStack;
import net.minecraft.commands.SharedSuggestionProvider;
import net.minecraft.core.BlockPos;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.nbt.ListTag;
import net.minecraft.network.chat.ClickEvent;
import net.minecraft.network.chat.Component;
import net.minecraft.network.chat.HoverEvent;
import net.minecraft.network.chat.MutableComponent;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.entity.monster.Monster;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.Items;
import net.neoforged.neoforge.common.NeoForge;
import net.neoforged.neoforge.event.RegisterCommandsEvent;
import net.neoforged.neoforge.event.entity.living.LivingDeathEvent;

/**
 * The way out of a grudge (docs/FACTION_AI.md 4.10). A faction that holds a grudge between the Warning and Reprisals
 * rungs sends an emissary to the edge of its settlement. Talk to the emissary and the faction names four prices:
 *
 * <ul>
 *   <li><b>Tribute</b>: goods of the pact, in a quantity that grows with the grudge and with each purchase of the day. Takes 20 off the grudge.
 *   <li><b>Atonement</b>: made for the worst thing on the record. Restitution for theft, a named rival champion for blood, a cleansing for the Masquerade. Takes more off than tribute, and clears the cause.
 *   <li><b>Truce</b>: three days without guards, hunters or raids, for a larger price. A crime inside it costs far more than it would have.
 *   <li><b>Champion duel</b>: a named champion of the faction fights the player in a ring, with a wager. The cleanest way, and the riskiest.
 * </ul>
 *
 * Everything here is driven by a clock that is passed in. The states live in {@link Raids} (its {@code peace} field) so one
 * SavedData holds the whole of the system. The three routes that are not built (hostage swap, oath of blood, submission)
 * and the envoy who brokers a peace between two factions are described in docs/FACTION_AI.md and have no code.
 */
final class Peace {
  private Peace() {}

  static final long TRUCE_TERM = 72000, ATONE_TERM = 48000, EMISSARY_LIFE = 24000, DUEL_TIMEOUT = 3600, TRIBUTE_MEMORY = 24000;
  static final int MIN_RUNG = 3, MAX_RUNG = 5, WAGER = 160, RING = 14;
  static final int MAX_TRUCES = 64, MAX_ATONE = 64, MAX_EMISSARIES = 32, MAX_DUELS = 8, MAX_PAID = 64;

  /** What an attempt came to. */
  enum Result {
    OK,
    NOT_ELIGIBLE,
    EXTERMINATION,
    NO_GOODS,
    ACTIVE,
    NO_WAGER,
    NO_SPACE,
    NO_EMISSARY,
    PENDING
  }

  /** A truce between a player and a faction, with its end. */
  record Truce(UUID player, int faction, long since, long until) {}

  /** An atonement under way. kind: 0 restitution, 1 slay the named champion, 2 cleanse the land. */
  static final class Atone {
    UUID player, target;
    int faction, kind, cause, severity, need, progress, ex, ez, dim, rival;
    String item = "", name = "";
    long since, until;
    UUID id = UUID.randomUUID();

    CompoundTag save() {
      var t = new CompoundTag();
      t.putString("p", player.toString());
      t.putString("id", id.toString());
      if (target != null) t.putString("tg", target.toString());
      t.putIntArray("v", new int[] {faction, kind, cause, severity, need, progress, ex, ez, dim, rival});
      t.putString("item", item);
      t.putString("name", name);
      t.putLong("s", since);
      t.putLong("u", until);
      return t;
    }

    static Atone load(CompoundTag t) {
      var a = new Atone();
      try {
        a.player = UUID.fromString(t.getStringOr("p", ""));
        a.id = UUID.fromString(t.getStringOr("id", ""));
        t.getString("tg").ifPresent(s -> a.target = UUID.fromString(s));
      } catch (IllegalArgumentException e) {
        return null;
      }
      var v = t.getIntArray("v").orElse(new int[10]);
      if (v.length < 10) return null;
      a.faction = v[0];
      a.kind = v[1];
      a.cause = v[2];
      a.severity = v[3];
      a.need = v[4];
      a.progress = v[5];
      a.ex = v[6];
      a.ez = v[7];
      a.dim = v[8];
      a.rival = v[9];
      a.item = t.getStringOr("item", "");
      a.name = t.getStringOr("name", "");
      a.since = t.getLongOr("s", 0);
      a.until = t.getLongOr("u", 0);
      return a;
    }
  }

  /** The faction's messenger in the world. */
  record Emissary(int faction, UUID entity, long until) {}

  /** A duel: the champion, the ring, the wager and the clock. */
  static final class Duel {
    UUID id = UUID.randomUUID(), player, champion;
    int faction, wager, cx, cy, cz, dim, trait;
    String name = "";
    long start, outside;
    boolean done;

    CompoundTag save() {
      var t = new CompoundTag();
      t.putString("id", id.toString());
      t.putString("p", player.toString());
      if (champion != null) t.putString("c", champion.toString());
      t.putIntArray("v", new int[] {faction, wager, cx, cy, cz, dim, trait});
      t.putString("name", name);
      t.putLong("s", start);
      t.putLong("o", outside);
      return t;
    }

    static Duel load(CompoundTag t) {
      var d = new Duel();
      try {
        d.id = UUID.fromString(t.getStringOr("id", ""));
        d.player = UUID.fromString(t.getStringOr("p", ""));
        t.getString("c").ifPresent(s -> d.champion = UUID.fromString(s));
      } catch (IllegalArgumentException e) {
        return null;
      }
      var v = t.getIntArray("v").orElse(new int[7]);
      if (v.length < 7) return null;
      d.faction = v[0];
      d.wager = v[1];
      d.cx = v[2];
      d.cy = v[3];
      d.cz = v[4];
      d.dim = v[5];
      d.trait = v[6];
      d.name = t.getStringOr("name", "");
      d.start = t.getLongOr("s", 0);
      d.outside = t.getLongOr("o", 0);
      return d;
    }
  }

  /** Tribute paid: how many times in the last day, so the price climbs for a player who tries to buy their way out in one go. */
  record Paid(UUID player, int faction, int count, long until) {}

  /** Everything the peace system keeps, held by the raid book. */
  static final class Data {
    final List<Truce> truces = new ArrayList<>();
    final List<Atone> atone = new ArrayList<>();
    final List<Emissary> emissaries = new ArrayList<>();
    final List<Duel> duels = new ArrayList<>();
    final List<Paid> paid = new ArrayList<>();
    /** Treaties broken, ever: the faction's long memory of the deed lives in the grudge, this is for the debug readout. */
    int broken, signed, duelsWon, duelsLost, tributes, atoned;

    void clear() {
      truces.clear();
      atone.clear();
      emissaries.clear();
      duels.clear();
      paid.clear();
      broken = signed = duelsWon = duelsLost = tributes = atoned = 0;
    }

    Truce truce(UUID p, int f, long now) {
      for (var t : truces) if (t.player().equals(p) && t.faction() == f && now < t.until()) return t;
      return null;
    }

    Atone atone(UUID p, int f) {
      for (var a : atone) if (a.player.equals(p) && a.faction == f) return a;
      return null;
    }

    Duel duelOf(UUID p) {
      for (var d : duels) if (d.player.equals(p) && !d.done) return d;
      return null;
    }

    boolean owns(UUID id) {
      for (var d : duels) if (d.id.equals(id)) return true;
      for (var a : atone) if (a.id.equals(id)) return true;
      return false;
    }

    Emissary emissaryOf(int f, long now) {
      for (var e : emissaries) if (e.faction() == f && now < e.until()) return e;
      return null;
    }

    /** Is this entity one of the messengers still on the books? A body marked as an emissary that is not may not stay in the world. */
    boolean hasEmissary(UUID entity, long now) {
      for (var e : emissaries) if (e.entity().equals(entity) && now < e.until()) return true;
      return false;
    }

    int paidCount(UUID p, int f, long now) {
      int n = 0;
      for (var x : paid) if (x.player().equals(p) && x.faction() == f && now < x.until()) n += x.count();
      return n;
    }

    CompoundTag save() {
      var t = new CompoundTag();
      var a = new ListTag();
      for (var x : truces) {
        var c = new CompoundTag();
        c.putString("p", x.player().toString());
        c.putInt("f", x.faction());
        c.putLong("s", x.since());
        c.putLong("u", x.until());
        a.add(c);
      }
      t.put("truces", a);
      var b = new ListTag();
      for (var x : atone) b.add(x.save());
      t.put("atone", b);
      var e = new ListTag();
      for (var x : emissaries) {
        var c = new CompoundTag();
        c.putString("e", x.entity().toString());
        c.putInt("f", x.faction());
        c.putLong("u", x.until());
        e.add(c);
      }
      t.put("emissaries", e);
      var d = new ListTag();
      for (var x : duels) if (!x.done) d.add(x.save());
      t.put("duels", d);
      var p = new ListTag();
      for (var x : paid) {
        var c = new CompoundTag();
        c.putString("p", x.player().toString());
        c.putInt("f", x.faction());
        c.putInt("n", x.count());
        c.putLong("u", x.until());
        p.add(c);
      }
      t.put("paid", p);
      t.putIntArray("stat", new int[] {broken, signed, duelsWon, duelsLost, tributes, atoned});
      return t;
    }

    void load(CompoundTag t) {
      clear();
      try {
        for (var x : t.getListOrEmpty("truces"))
          if (x instanceof CompoundTag c && truces.size() < MAX_TRUCES)
            truces.add(new Truce(UUID.fromString(c.getStringOr("p", "")), c.getIntOr("f", 0), c.getLongOr("s", 0), c.getLongOr("u", 0)));
        for (var x : t.getListOrEmpty("atone"))
          if (x instanceof CompoundTag c && atone.size() < MAX_ATONE) {
            var a = Atone.load(c);
            if (a != null) atone.add(a);
          }
        for (var x : t.getListOrEmpty("emissaries"))
          if (x instanceof CompoundTag c && emissaries.size() < MAX_EMISSARIES)
            emissaries.add(new Emissary(c.getIntOr("f", 0), UUID.fromString(c.getStringOr("e", "")), c.getLongOr("u", 0)));
        for (var x : t.getListOrEmpty("duels"))
          if (x instanceof CompoundTag c && duels.size() < MAX_DUELS) {
            var d = Duel.load(c);
            if (d != null) duels.add(d);
          }
        for (var x : t.getListOrEmpty("paid"))
          if (x instanceof CompoundTag c && paid.size() < MAX_PAID)
            paid.add(new Paid(UUID.fromString(c.getStringOr("p", "")), c.getIntOr("f", 0), c.getIntOr("n", 0), c.getLongOr("u", 0)));
      } catch (IllegalArgumentException ignored) {
      }
      var s = t.getIntArray("stat").orElse(new int[6]);
      if (s.length >= 6) {
        broken = s[0];
        signed = s[1];
        duelsWon = s[2];
        duelsLost = s[3];
        tributes = s[4];
        atoned = s[5];
      }
    }
  }

  // ------------------------------------------------------------------ queries used by Ladder

  private static Raids book(ServerLevel l) {
    return Raids.book(l);
  }

  /** Is the player under truce with the faction at this time? */
  static boolean truced(ServerLevel l, UUID player, int faction, long now) {
    return book(l).peace.truce(player, faction, now) != null;
  }

  /**
   * Guards of a faction do not strike a player who holds a truce with it, nor one who stands within sixteen blocks of its
   * emissary (safe conduct: the messenger would have no way to be reached otherwise).
   */
  static boolean safe(ServerLevel l, ServerPlayer p, int faction, long now) {
    var data = book(l).peace;
    if (data.truce(p.getUUID(), faction, now) != null) return true;
    for (var e : data.emissaries) {
      if (e.faction() != faction || now >= e.until()) continue;
      var ent = l.getEntity(e.entity());
      if (ent != null && ent.isAlive() && ent.distanceToSqr(p) <= 16 * 16) return true;
    }
    return false;
  }

  /** The rung a faction treats a player at: a truce holds it down to a cold shoulder. */
  static int effectiveRung(ServerLevel l, ServerPlayer p, int faction, int rung, long now) {
    return truced(l, p.getUUID(), faction, now) ? Math.min(rung, 2) : rung;
  }

  /**
   * A crime against a faction that holds a truce with the player is treachery: the truce ends, the grudge jumps by 25 and
   * a rumour carries it. Called by {@link Ladder#commit} before it writes the crime itself.
   */
  static void betray(ServerLevel l, ServerPlayer p, int faction, Ladder.Crime c, BlockPos at, long now) {
    if (c == Ladder.Crime.TRESPASS || c == Ladder.Crime.BEAST) return;
    var data = book(l).peace;
    var t = data.truce(p.getUUID(), faction, now);
    if (t == null) return;
    data.truces.remove(t);
    data.broken++;
    var b = WorldBrain.get(l);
    int dim = b.dim(l.dimension().identifier());
    b.addGrudge(p.getUUID(), p.getPlainTextName(), faction, 25, Cause.BROKE_TRUCE, dim, at.getX(), at.getZ(), 1, now);
    b.adjustEsteem(p.getUUID(), p.getPlainTextName(), faction, -25, now);
    b.addRumour(Cause.BROKE_TRUCE, p.getPlainTextName(), 60, dim, at.getX(), at.getZ(), now, 1 << faction);
    book(l).setDirty();
    Noctis.say(p, T.tr("§4You have broken the truce with %s. Their word is withdrawn and every hand is raised against the oathbreaker.", Denizens.FACTIONS[faction].title()));
  }

  // ------------------------------------------------------------------ goods

  /** What a pact pays and takes: blood for the houses, meat for the packs, iron for the Order. */
  static Item good(int faction) {
    return switch (WorldBrain.bloc(faction)) {
      case 0 -> Foundry.item("blood_vial");
      case 1 -> Items.COOKED_BEEF;
      default -> Items.IRON_INGOT;
    };
  }

  static Item gem(int faction) {
    var id = Denizens.FACTIONS[faction].gem();
    return Foundry.items.containsKey(id) ? Foundry.item(id) : Foundry.item("silver_ingot");
  }

  static int count(ServerPlayer p, Item item) {
    int n = 0;
    var inv = p.getInventory();
    for (int i = 0; i < inv.getContainerSize(); i++) if (inv.getItem(i).is(item)) n += inv.getItem(i).getCount();
    return n;
  }

  static void take(ServerPlayer p, Item item, int amount) {
    var inv = p.getInventory();
    for (int i = 0; i < inv.getContainerSize() && amount > 0; i++) {
      var s = inv.getItem(i);
      if (!s.is(item)) continue;
      int n = Math.min(amount, s.getCount());
      s.shrink(n);
      amount -= n;
    }
    inv.setChanged();
  }

  static void give(ServerPlayer p, Item item, int amount) {
    while (amount > 0) {
      int n = Math.min(amount, new net.minecraft.world.item.ItemStack(item).getMaxStackSize());
      var s = new net.minecraft.world.item.ItemStack(item, n);
      if (!p.addItem(s)) p.drop(s, false);
      amount -= n;
    }
  }

  /** Tribute price in goods: 4 plus a quarter of the grudge, 25 percent more for each purchase in the last day. */
  static int tributePrice(WorldBrain b, ServerLevel l, UUID player, int f, long now) {
    int base = 4 + b.grudge(player, f) / 4, paid = book(l).peace.paidCount(player, f, now);
    return (int) Math.ceil(base * (1 + .25 * paid));
  }

  /** A truce costs half as much again as the tribute, plus a gem of the house: the price of a promise. */
  static int trucePrice(WorldBrain b, ServerLevel l, UUID player, int f, long now) {
    return (int) Math.ceil(tributePrice(b, l, player, f, now) * 1.5);
  }

  // ------------------------------------------------------------------ eligibility

  static Result eligible(WorldBrain b, UUID player, int f, int minGrudge) {
    int g = b.grudge(player, f);
    if (g < minGrudge) return Result.NOT_ELIGIBLE;
    if (b.rung(player, f) >= 7) return Result.EXTERMINATION;
    return Result.OK;
  }

  // ------------------------------------------------------------------ tribute

  /** Pays the tribute. Takes the goods, takes 20 off the grudge, adds 5 to the esteem and credits the faction's stores. */
  static Result tribute(ServerLevel l, ServerPlayer p, int f, long now) {
    var b = WorldBrain.get(l);
    var r = eligible(b, p.getUUID(), f, 10);
    if (r != Result.OK) return r;
    var item = good(f);
    int price = tributePrice(b, l, p.getUUID(), f, now);
    int trophy = NemesisBody.tributeSlot(p, f);
    if (trophy >= 0) p.getInventory().getItem(trophy).shrink(1);
    else {
      if (count(p, item) < price && !p.isCreative()) return Result.NO_GOODS;
      if (!p.isCreative()) take(p, item, price);
    }
    var data = book(l).peace;
    data.paid.removeIf(x -> now >= x.until());
    if (data.paid.size() < MAX_PAID) data.paid.add(new Paid(p.getUUID(), f, 1, now + TRIBUTE_MEMORY));
    data.tributes++;
    b.shiftGrudge(p.getUUID(), p.getPlainTextName(), f, -20, now);
    b.adjustEsteem(p.getUUID(), p.getPlainTextName(), f, 5, now);
    var st = b.factions[f];
    switch (WorldBrain.bloc(f)) {
      case 0 -> st.blood += price * 4;
      case 1 -> st.food += price * 3;
      default -> st.steel += price * 3;
    }
    book(l).setDirty();
    var title = Denizens.FACTIONS[f].title();
    Noctis.say(
        p,
        switch (WorldBrain.bloc(f)) {
          case 0 -> T.tr("§7The emissary of %s counts the vials, unhurried, and bows an inch. “The house accepts your gift. Memory is long, but it is not endless.”", title);
          case 1 -> T.tr("§7The emissary of %s tears into the meat and growls approval. “The pack eats. The pack remembers less than it did.”", title);
          default -> T.tr("§7The emissary of %s weighs the ingots and signs a receipt. “The Order records your contribution. Do not make us regret it.”", title);
        });
    return Result.OK;
  }

  // ------------------------------------------------------------------ atonement

  /** The worst deed on the record of this player with this faction, or null. */
  static WorldBrain.CauseRec worst(WorldBrain b, UUID player, int f) {
    WorldBrain.CauseRec best = null;
    for (var c : b.causes(player, f)) if (best == null || c.severity() > best.severity()) best = c;
    return best;
  }

  /** How a deed is atoned for: 0 restitution, 1 blood (a rival champion), 2 cleansing. */
  static int kindOf(Cause c) {
    return switch (c) {
      case THEFT, STOLE_RELIC, BURNED_STORE, RAIDED_CARAVAN, OTHER -> 0;
      case FED_IN_PUBLIC, BEAST_SEEN -> 2;
      default -> 1;
    };
  }

  /** What restitution is paid in for a deed. */
  static Item restitution(int f, Cause c) {
    return switch (c) {
      case STOLE_RELIC -> gem(f);
      case BURNED_STORE -> Items.OAK_PLANKS;
      case RAIDED_CARAVAN -> Foundry.item("silver_ingot");
      default -> good(f);
    };
  }

  /** Takes up the atonement for the worst deed, or, when it is already taken up and is restitution, delivers it. */
  static Result atone(ServerLevel l, ServerPlayer p, int f, long now) {
    var b = WorldBrain.get(l);
    var data = book(l).peace;
    var have = data.atone(p.getUUID(), f);
    if (have != null && now < have.until) {
      if (have.kind == 0) return deliver(l, p, have, now);
      return Result.PENDING;
    }
    if (have != null) data.atone.remove(have);
    var r = eligible(b, p.getUUID(), f, 10);
    if (r != Result.OK) return r;
    var rec = worst(b, p.getUUID(), f);
    var cause = rec == null ? Cause.OTHER : rec.kind();
    int sev = rec == null ? Math.max(10, b.grudge(p.getUUID(), f) / 2) : rec.severity();
    var a = new Atone();
    a.player = p.getUUID();
    a.faction = f;
    a.cause = cause.ordinal();
    a.severity = sev;
    a.kind = kindOf(cause);
    a.since = now;
    a.until = now + ATONE_TERM;
    a.dim = b.dim(l.dimension().identifier());
    var s = nearestSettlement(b, l, f, p);
    a.ex = s == null ? p.getBlockX() : s.x;
    a.ez = s == null ? p.getBlockZ() : s.z;
    switch (a.kind) {
      case 0 -> {
        a.item = BuiltInRegistriesKey(restitution(f, cause));
        a.need = Math.clamp(3 + sev / 2, 3, 40);
      }
      case 1 -> {
        a.rival = rivalOf(b, f);
        var champ = book(l).champion(a.rival, (int) (now & 0xffff) + f, 4, true);
        a.name = champ.name;
        var spot = RaidForces.spot(l, new BlockPos(a.ex, p.getBlockY(), a.ez), Math.PI * 2 * ((now / 7) % 100) / 100.0, 80, (int) now);
        if (spot == null) spot = p.blockPosition();
        var m = RaidForces.spawn(l, a.rival, Role.CHAMPION, spot, a.id, 0, champ);
        if (m == null) return Result.NO_SPACE;
        m.setGlowingTag(true);
        a.target = m.getUUID();
        a.need = 1;
      }
      default -> a.need = Math.clamp(6 + sev / 5, 6, 20);
    }
    if (data.atone.size() >= MAX_ATONE) data.atone.remove(0);
    data.atone.add(a);
    book(l).setDirty();
    say(p, a, f, true);
    return Result.PENDING;
  }

  private static String BuiltInRegistriesKey(Item item) {
    return net.minecraft.core.registries.BuiltInRegistries.ITEM.getKey(item).toString();
  }

  private static Item itemOf(String id) {
    return net.minecraft.core.registries.BuiltInRegistries.ITEM.getValue(net.minecraft.resources.Identifier.parse(id));
  }

  /** The faction's worst enemy, else the first faction of another pact. */
  static int rivalOf(WorldBrain b, int f) {
    int best = -1, bv = 1;
    for (int g = 0; g < WorldBrain.F; g++) if (g != f && b.relation(f, g) < bv) {
      bv = b.relation(f, g);
      best = g;
    }
    if (best >= 0) return best;
    for (int g = 0; g < WorldBrain.F; g++) if (WorldBrain.bloc(g) != WorldBrain.bloc(f)) return g;
    return (f + 1) % WorldBrain.F;
  }

  static WorldBrain.Settlement nearestSettlement(WorldBrain b, ServerLevel l, int f, ServerPlayer p) {
    WorldBrain.Settlement best = null;
    double bd = Double.MAX_VALUE;
    int dim = b.dim(l.dimension().identifier());
    for (var s : b.settlements.values()) {
      if (s.faction != f || s.dim != dim) continue;
      double dx = s.x - p.getX(), dz = s.z - p.getZ(), d = dx * dx + dz * dz;
      if (d < bd) {
        bd = d;
        best = s;
      }
    }
    return best;
  }

  static void say(ServerPlayer p, Atone a, int f, boolean fresh) {
    var title = Denizens.FACTIONS[f].title();
    var cause = T.tr(Cause.values()[Math.clamp(a.cause, 0, Cause.values().length - 1)].label);
    switch (a.kind) {
      case 0 -> {
        var item = itemOf(a.item);
        Noctis.say(p, T.tr("§6%s asks restitution for: %s. Bring %s %s to the emissary and speak again.", title, cause, a.need, item.getName(new net.minecraft.world.item.ItemStack(item)).getString()));
      }
      case 1 -> Noctis.say(p, T.tr("§6%s asks blood for: %s. Kill %s, champion of %s. They stand glowing about eighty blocks from the settlement. You have two days.", title, cause, a.name, Denizens.FACTIONS[a.rival].title()));
      default -> Noctis.say(p, T.tr("§6%s asks you to cleanse the land for: %s. Kill %s monsters within a hundred and sixty blocks of its settlement. You have two days.", title, cause, a.need));
    }
  }

  /** Hands over the restitution. */
  static Result deliver(ServerLevel l, ServerPlayer p, Atone a, long now) {
    var item = itemOf(a.item);
    if (count(p, item) < a.need && !p.isCreative()) return Result.NO_GOODS;
    if (!p.isCreative()) take(p, item, a.need);
    finish(l, p, a, now);
    return Result.OK;
  }

  /** The atonement is done: the deed is struck from the record, the grudge falls by 12 plus a quarter of the severity (at least 8, at most 30), and esteem rises by 8. */
  static void finish(ServerLevel l, ServerPlayer p, Atone a, long now) {
    var b = WorldBrain.get(l);
    var data = book(l).peace;
    data.atone.remove(a);
    data.atoned++;
    var file = b.file(p.getUUID(), false);
    if (file != null) {
      WorldBrain.CauseRec hit = null;
      for (var c : file.causes) if (c.faction() == a.faction && c.kind().ordinal() == a.cause && (hit == null || c.severity() > hit.severity())) hit = c;
      if (hit != null) file.causes.remove(hit);
    }
    int cut = Math.clamp(12 + a.severity / 4, 8, 30);
    b.shiftGrudge(p.getUUID(), p.getPlainTextName(), a.faction, -cut, now);
    b.adjustEsteem(p.getUUID(), p.getPlainTextName(), a.faction, 8, now);
    book(l).setDirty();
    var title = Denizens.FACTIONS[a.faction].title();
    Noctis.say(
        p,
        switch (WorldBrain.bloc(a.faction)) {
          case 0 -> T.tr("§aHouse %s strikes the matter from its book. “It is as though it had not happened. Do not ask it to be so twice.”", title);
          case 1 -> T.tr("§aThe pack of %s lets the debt go. “The blood is paid. We do not speak of it now.”", title);
          default -> T.tr("§aThe Order of %s marks the charge as answered. “Penance accepted. Go in peace, and sin no more.”", title);
        });
  }

  // ------------------------------------------------------------------ truce

  /** Signs a truce: goods of the pact and a gem of the house, a term of three days, 15 off the grudge. */
  static Result truce(ServerLevel l, ServerPlayer p, int f, long now) {
    var b = WorldBrain.get(l);
    var data = book(l).peace;
    if (data.truce(p.getUUID(), f, now) != null) return Result.ACTIVE;
    var r = eligible(b, p.getUUID(), f, 25);
    if (r != Result.OK) return r;
    if (b.rung(p.getUUID(), f) >= 6) return Result.EXTERMINATION;
    var item = good(f);
    int price = trucePrice(b, l, p.getUUID(), f, now);
    var gem = gem(f);
    if (!p.isCreative() && (count(p, item) < price || count(p, gem) < 1)) return Result.NO_GOODS;
    if (!p.isCreative()) {
      take(p, item, price);
      take(p, gem, 1);
    }
    if (data.truces.size() >= MAX_TRUCES) data.truces.remove(0);
    data.truces.add(new Truce(p.getUUID(), f, now, now + TRUCE_TERM));
    data.signed++;
    b.shiftGrudge(p.getUUID(), p.getPlainTextName(), f, -15, now);
    // a truce ends the raid being planned against the signer by that faction, if it has not reached the field
    for (var raid : book(l).raids) if (raid.live() && raid.faction == f && raid.player.equals(p.getUUID()) && raid.phase.ordinal() < Raids.Phase.WAVES.ordinal()) raid.rung = 0;
    book(l).setDirty();
    var title = Denizens.FACTIONS[f].title();
    Noctis.say(
        p,
        switch (WorldBrain.bloc(f)) {
          case 0 -> T.tr("§aA seal is pressed in black wax. %s grants you three nights without knives. Break the truce and the court will have your name carved into every wall.", title);
          case 1 -> T.tr("§aThe alpha of %s touches foreheads with you. Three moons without a hunt. Spill our blood in that time and you will be hunted until the end.", title);
          default -> T.tr("§aThe Order of %s stamps a writ of safe conduct. Three days without arrest. A crime under the writ will be tried as treachery.", title);
        });
    return Result.OK;
  }

  // ------------------------------------------------------------------ duel

  /** A champion duel: a named champion of the faction, a ring of 14 blocks, a wager of silver from the wallet that is doubled on a win. */
  static Result duel(ServerLevel l, ServerPlayer p, int f, long now) {
    var b = WorldBrain.get(l);
    var data = book(l).peace;
    if (data.duelOf(p.getUUID()) != null) return Result.ACTIVE;
    var r = eligible(b, p.getUUID(), f, 40);
    if (r != Result.OK) return r;
    if (!p.isCreative() && Coins.wallet(p) < WAGER) return Result.NO_WAGER;
    var champ = book(l).champion(f, (int) (now & 0xffff), 5, true);
    var d = new Duel();
    d.player = p.getUUID();
    d.faction = f;
    d.name = champ.name;
    d.trait = champ.trait;
    d.start = now;
    d.dim = b.dim(l.dimension().identifier());
    d.cx = p.getBlockX();
    d.cy = p.getBlockY();
    d.cz = p.getBlockZ();
    // creative players stake nothing, so a win pays them nothing
    d.wager = p.isCreative() ? 0 : WAGER;
    var spot = RaidForces.spot(l, p.blockPosition(), Math.toRadians(p.getYRot() + 90), 7, (int) now);
    if (spot == null) spot = p.blockPosition().offset(6, 0, 0);
    var m = RaidForces.spawn(l, f, Role.CHAMPION, spot, d.id, 0, champ);
    if (m == null) return Result.NO_SPACE;
    if (!p.isCreative()) Coins.pay(p, WAGER);
    d.champion = m.getUUID();
    m.setTarget(p);
    if (data.duels.size() >= MAX_DUELS) data.duels.removeIf(x -> x.done);
    data.duels.add(d);
    book(l).setDirty();
    var title = Denizens.FACTIONS[f].title();
    Noctis.say(p, T.tr("§6%s sends %s to settle the matter. Stay within %s blocks of where you stand. Win and the grudge falls by 45. Flee, fall or fail and %s keeps your wager.", title, champ.name, RING, title));
    l.playSound(null, p.blockPosition(), SoundEvents.RAID_HORN.value(), SoundSource.HOSTILE, 4f, 1.4f);
    return Result.OK;
  }

  /** Ends a duel. outcome: 1 won, -1 lost, 0 drawn. */
  static void endDuel(ServerLevel l, Duel d, int outcome, long now) {
    if (d.done) return;
    d.done = true;
    var b = WorldBrain.get(l);
    var data = book(l).peace;
    var p = l.getServer().getPlayerList().getPlayer(d.player);
    var ent = d.champion == null ? null : l.getEntity(d.champion);
    String pname = p == null ? "" : p.getPlainTextName();
    var title = Denizens.FACTIONS[d.faction].title();
    if (outcome > 0) {
      data.duelsWon++;
      b.shiftGrudge(d.player, pname, d.faction, -45, now);
      b.adjustEsteem(d.player, pname, d.faction, 15, now);
      if (p != null) {
        Coins.add(p, d.wager * 2);
        Noctis.say(p, T.tr("§a%s falls. %s honours the wager and the old blood is washed from the book.", d.name, title));
      }
      for (var c : book(l).roster) if (c.name.equals(d.name)) c.alive = false;
      book(l).roster.removeIf(c -> c.name.equals(d.name));
    } else if (outcome < 0) {
      data.duelsLost++;
      b.shiftGrudge(d.player, pname, d.faction, 6, now);
      b.adjustEsteem(d.player, pname, d.faction, -3, now);
      var c = new Raids.Champion(d.name, d.faction, d.trait, 2, 1, true);
      book(l).roster.removeIf(x -> x.name.equals(d.name));
      book(l).roster.add(c);
      if (p != null) Noctis.say(p, T.tr("§c%s has bested you. %s keeps the wager and speaks your name in the hall.", d.name, title));
    } else if (p != null) {
      Coins.add(p, d.wager);
      Noctis.say(p, T.tr("§7The duel with %s ends without a victor. The wager is returned.", d.name));
    }
    if (ent != null) {
      l.sendParticles(ParticleTypes.POOF, ent.getX(), ent.getY() + 1, ent.getZ(), 12, .3, .5, .3, .02);
      ent.discard();
    }
    book(l).setDirty();
  }

  // ------------------------------------------------------------------ emissaries

  /** Sends an emissary of the faction to the edge of its nearest settlement. Returns the entity, or null when it cannot (one already, no settlement, ground not loaded). */
  static Mob summon(ServerLevel l, ServerPlayer p, int f, long now) {
    var b = WorldBrain.get(l);
    var data = book(l).peace;
    if (data.emissaryOf(f, now) != null) return null;
    var s = nearestSettlement(b, l, f, p);
    if (s == null || s.state == WorldBrain.SState.FALLEN.ordinal()) return null;
    var c = new BlockPos(s.x, s.y, s.z);
    if (!l.hasChunkAt(c)) return null;
    double ang = Math.atan2(p.getZ() - s.z, p.getX() - s.x);
    var pos = RaidForces.spot(l, c, ang, Math.min(s.radius + 4, 18), (int) now);
    if (pos == null) return null;
    var d = Denizens.spawn(l, pos, f, 4, 4);
    if (d == null) return null;
    d.setCustomName(T.col(Denizens.FACTIONS[f].color(), T.tr("Emissary")));
    d.setCustomNameVisible(true);
    d.getPersistentData().putInt("noctisEmissary", 1);
    if (data.emissaries.size() >= MAX_EMISSARIES) data.emissaries.remove(0);
    data.emissaries.add(new Emissary(f, d.getUUID(), now + EMISSARY_LIFE));
    book(l).setDirty();
    Noctis.say(p, T.tr("§6An emissary of %s waits at the edge of its settlement, hands open. They will hear terms.", Denizens.FACTIONS[f].title()));
    return d;
  }

  /** An emissary of this faction within ten blocks of the player. */
  static boolean emissaryNear(ServerLevel l, ServerPlayer p, int f, long now) {
    for (var e : book(l).peace.emissaries) {
      if (e.faction() != f || now >= e.until()) continue;
      var ent = l.getEntity(e.entity());
      if (ent != null && ent.isAlive() && ent.distanceToSqr(p) <= 12 * 12) return true;
    }
    return false;
  }

  /** The Denizen hook: a right-click on an emissary opens the parley (the four terms as clickable lines). */
  static boolean parley(ServerPlayer p, Denizens.Denizen d) {
    if (d.getPersistentData().getIntOr("noctisEmissary", 0) != 1 || !(p.level() instanceof ServerLevel l)) return false;
    int f = d.faction();
    var b = WorldBrain.get(l);
    long now = l.getGameTime();
    var title = Denizens.FACTIONS[f].title();
    int g = b.grudge(p.getUUID(), f), rung = b.rung(p.getUUID(), f);
    var name = T.col(Denizens.FACTIONS[f].color(), d.getName());
    if (g < 10) {
      Noctis.say(p, T.tr("%s §7• “We have no quarrel with you. Walk freely.”", name));
      return true;
    }
    Noctis.say(
        p,
        switch (WorldBrain.bloc(f)) {
          case 0 -> T.tr("%s §7• “My house is tired of this. Name a price, or the knives will do the talking.”", name);
          case 1 -> T.tr("%s §7• “The pack would end this. Pay, or fight, or bleed. Choose.”", name);
          default -> T.tr("%s §7• “The Order tires of bloodshed. Make amends or answer for them.”", name);
        });
    Noctis.say(p, T.tr("§8Grudge %s of 100 • rung: %s", g, T.tr(WorldBrain.RUNG_NAME[rung])));
    if (b.rung(p.getUUID(), f) >= 7) {
      Noctis.say(p, T.tr("§4The order for your death has been given and cannot be recalled. There is nothing to say."));
      return true;
    }
    var id = Denizens.FACTIONS[f].id();
    int pay = tributePrice(b, l, p.getUUID(), f, now);
    Noctis.say(p, option("tribute", id, T.tr("Tribute: %s %s", pay, good(f).getName(new net.minecraft.world.item.ItemStack(good(f))).getString()), T.tr("Grudge -20. The price rises by a quarter for each purchase of the day.")));
    var rec = worst(b, p.getUUID(), f);
    Noctis.say(p, option("atone", id, T.tr("Atone for: %s", rec == null ? T.tr(Cause.OTHER.label) : T.tr(rec.kind().label)), T.tr("Clears the cause and lowers the grudge. Speak again to hand over the restitution.")));
    if (rung <= 5)
      Noctis.say(p, option("truce", id, T.tr("Truce: %s %s and one gem", trucePrice(b, l, p.getUUID(), f, now), good(f).getName(new net.minecraft.world.item.ItemStack(good(f))).getString()), T.tr("Three days of peace, grudge -15. Any crime breaks it and costs 25.")));
    Noctis.say(p, option("duel", id, T.tr("Champion duel: wager %s", Coins.words(WAGER)), T.tr("Win and the grudge falls by 45. Lose and they keep the wager.")));
    return true;
  }

  private static MutableComponent option(String cmd, String faction, Component label, Component hover) {
    return Component.literal("  §e[")
        .append(label)
        .append(Component.literal("§e]"))
        .withStyle(s -> s.withClickEvent(new ClickEvent.RunCommand("/noctis peace " + cmd + " " + faction)).withHoverEvent(new HoverEvent.ShowText(hover)));
  }

  // ------------------------------------------------------------------ the tick

  /** Called every 20 ticks from the raid cycle. */
  static void step(MinecraftServer s, WorldBrain b, Raids book, long now) {
    var data = book.peace;
    // duels run every second
    for (int i = 0; i < data.duels.size(); i++) {
      var d = data.duels.get(i);
      if (d.done) continue;
      var level = Raids.levelOf(s, b, d.dim);
      var p = s.getPlayerList().getPlayer(d.player);
      if (level == null) {
        d.done = true;
        continue;
      }
      duelTick(level, d, p, now);
    }
    data.duels.removeIf(x -> x.done);
    if (now % 200 != Raids.AT) return;
    holdCaptives(s, b, book);
    data.truces.removeIf(t -> {
      if (now < t.until()) return false;
      var p = s.getPlayerList().getPlayer(t.player());
      if (p != null) Noctis.say(p, T.tr("§7Your truce with %s has run out.", Denizens.FACTIONS[t.faction()].title()));
      return true;
    });
    for (var a : new ArrayList<>(data.atone)) {
      if (now < a.until) continue;
      data.atone.remove(a);
      var level = Raids.levelOf(s, b, a.dim);
      var ent = level == null || a.target == null ? null : level.getEntity(a.target);
      if (ent != null) ent.discard();
      var p = s.getPlayerList().getPlayer(a.player);
      if (p != null) Noctis.say(p, T.tr("§7Your time to atone to %s has run out.", Denizens.FACTIONS[a.faction].title()));
    }
    for (var e : new ArrayList<>(data.emissaries)) {
      var alive = false;
      for (var level : s.getAllLevels()) {
        var ent = level.getEntity(e.entity());
        if (ent != null && ent.isAlive()) {
          alive = true;
          if (now >= e.until()) ent.discard();
        }
      }
      if (now >= e.until() || !alive && now > e.until() - EMISSARY_LIFE + 200) data.emissaries.remove(e);
    }
    for (var p : s.getPlayerList().getPlayers()) {
      if (p.isCreative() || p.isSpectator() || !Config.brain()) continue;
      for (int f = 0; f < WorldBrain.F; f++) {
        int rung = b.rung(p.getUUID(), f);
        if (rung < MIN_RUNG || rung > MAX_RUNG || data.emissaryOf(f, now) != null || data.truce(p.getUUID(), f, now) != null) continue;
        if (p.getRandom().nextInt(4) != 0) continue;
        var near = nearestSettlement(b, (ServerLevel) p.level(), f, p);
        if (near == null || p.distanceToSqr(near.x, p.getY(), near.z) > 96.0 * 96.0) continue;
        summon((ServerLevel) p.level(), p, f, now);
      }
    }
  }

  // ------------------------------------------------------------------ captives

  /** Within eighty blocks of a held captive the person is made flesh: a villager with no will, tied at the outpost of the raiders. */
  static void holdCaptives(MinecraftServer s, WorldBrain b, Raids book) {
    for (var k : book.captives) {
      var l = Raids.levelOf(s, b, k.dim());
      if (l == null) continue;
      var at = new BlockPos(k.x(), k.y(), k.z());
      if (!l.hasChunkAt(at)) continue;
      boolean near = false;
      for (var p : l.players()) if (p.distanceToSqr(k.x(), k.y(), k.z()) < 80.0 * 80.0) near = true;
      if (!near) continue;
      var box = new net.minecraft.world.phys.AABB(at).inflate(8);
      boolean there = false;
      for (var v : l.getEntitiesOfClass(net.minecraft.world.entity.npc.villager.Villager.class, box, x -> x.getPersistentData().getIntOr("noctisCaptive", 0) == 1)) there = true;
      if (there) continue;
      var v = net.minecraft.world.entity.EntityType.VILLAGER.create(l, net.minecraft.world.entity.EntitySpawnReason.EVENT);
      if (v == null) continue;
      var ground = RaidForces.spot(l, at, 0, 3, k.faction());
      var pos = ground == null ? at : ground;
      v.snapTo(pos.getX() + .5, pos.getY(), pos.getZ() + .5, 0, 0);
      v.setNoAi(true);
      v.setPersistenceRequired();
      v.setCustomName(T.col("§7", T.tr("Captive %s", k.name())));
      v.setCustomNameVisible(true);
      v.setGlowingTag(true);
      v.getPersistentData().putInt("noctisCaptive", 1);
      v.getPersistentData().putString("noctisCaptiveOf", k.player().toString());
      l.addFreshEntity(v);
    }
  }

  /** The player cuts a captive loose: the record is struck, the person is free, the raiders hold a small grudge for it. */
  static void free(ServerLevel l, ServerPlayer p, net.minecraft.world.entity.Entity e) {
    var book = book(l);
    Raids.Captive found = null;
    double bd = 100;
    for (var k : book.captives) {
      double dx = k.x() - e.getX(), dz = k.z() - e.getZ(), d = dx * dx + dz * dz;
      if (d < bd * 4) {
        bd = Math.sqrt(d);
        found = k;
      }
    }
    if (found != null) book.captives.remove(found);
    if (e instanceof Mob m) {
      m.setNoAi(false);
      m.setGlowingTag(false);
      m.getPersistentData().putInt("noctisCaptive", 0);
      m.setCustomName(null);
    }
    book.setDirty();
    var b = WorldBrain.get(l);
    long now = l.getGameTime();
    if (found != null) {
      int dim = b.dim(l.dimension().identifier());
      b.addGrudge(p.getUUID(), p.getPlainTextName(), found.faction(), 4, Cause.OTHER, dim, p.getBlockX(), p.getBlockZ(), 1, now);
      Noctis.say(p, T.tr("§aYou cut %s loose. They run for home. %s will remember who did it.", found.name(), Denizens.FACTIONS[found.faction()].title()));
    } else Noctis.say(p, T.tr("§aThe prisoner is free."));
    Web.gainXp(p, 30);
    p.level().playSound(null, e.blockPosition(), SoundEvents.CHAIN_BREAK, SoundSource.PLAYERS, 1f, 1f);
  }

  static void duelTick(ServerLevel l, Duel d, ServerPlayer p, long now) {
    var ent = d.champion == null ? null : l.getEntity(d.champion);
    if (p == null || !p.isAlive() || p.level() != l) {
      endDuel(l, d, -1, now);
      return;
    }
    if (ent == null || !ent.isAlive()) {
      endDuel(l, d, 1, now);
      return;
    }
    if (ent instanceof Mob m && m.getTarget() != p) m.setTarget(p);
    // the ring
    for (int i = 0; i < 24; i++) {
      double a = i * Math.PI / 12 + now * .01;
      l.sendParticles(ParticleTypes.END_ROD, d.cx + .5 + Math.cos(a) * RING, p.getY() + .2, d.cz + .5 + Math.sin(a) * RING, 1, 0, .1, 0, 0);
    }
    double dx = p.getX() - d.cx - .5, dz = p.getZ() - d.cz - .5;
    boolean out = dx * dx + dz * dz > (RING + 2) * (RING + 2);
    if (out) {
      if (d.outside == 0) {
        d.outside = now;
        Noctis.say(p, T.tr("§cYou are leaving the ring. Come back or forfeit."));
      } else if (now - d.outside > 100) {
        endDuel(l, d, -1, now);
        return;
      }
    } else d.outside = 0;
    if (now - d.start > DUEL_TIMEOUT) endDuel(l, d, 0, now);
  }

  // ------------------------------------------------------------------ events

  static void init() {
    var bus = NeoForge.EVENT_BUS;
    bus.addListener(Peace::onDeath);
    bus.addListener((RegisterCommandsEvent e) -> register(e.getDispatcher()));
  }

  static void onDeath(LivingDeathEvent e) {
    if (e.getEntity().level().isClientSide() || !(e.getEntity().level() instanceof ServerLevel l)) return;
    var data = book(l).peace;
    if (data.duels.isEmpty() && data.atone.isEmpty()) return;
    long now = l.getGameTime();
    var ent = e.getEntity();
    if (ent instanceof ServerPlayer p) {
      var d = data.duelOf(p.getUUID());
      if (d != null) endDuel(l, d, -1, now);
      return;
    }
    for (var d : new ArrayList<>(data.duels)) if (!d.done && ent.getUUID().equals(d.champion)) {
      if (e.getSource().getEntity() instanceof ServerPlayer || l.getServer().getPlayerList().getPlayer(d.player) != null) endDuel(l, d, 1, now);
      return;
    }
    for (var a : new ArrayList<>(data.atone)) {
      var p = l.getServer().getPlayerList().getPlayer(a.player);
      if (p == null) continue;
      if (a.kind == 1 && ent.getUUID().equals(a.target)) {
        if (e.getSource().getEntity() instanceof ServerPlayer k && k.getUUID().equals(a.player)) finish(l, p, a, now);
        else {
          Noctis.say(p, T.tr("§7Your quarry fell to another hand. The debt is not paid."));
          data.atone.remove(a);
          book(l).setDirty();
        }
      } else if (a.kind == 2 && ent instanceof Monster && e.getSource().getEntity() instanceof ServerPlayer k && k.getUUID().equals(a.player)) {
        double dx = ent.getX() - a.ex, dz = ent.getZ() - a.ez;
        if (dx * dx + dz * dz <= 160.0 * 160.0) {
          a.progress++;
          p.sendOverlayMessage(T.tr("§6Cleansing %s • %s of %s", Denizens.FACTIONS[a.faction].title(), a.progress, a.need));
          book(l).setDirty();
          if (a.progress >= a.need) finish(l, p, a, now);
        }
      }
    }
  }

  // ------------------------------------------------------------------ commands

  static void register(com.mojang.brigadier.CommandDispatcher<CommandSourceStack> d) {
    var arg = argument("faction", StringArgumentType.word()).suggests((c, sb) -> SharedSuggestionProvider.suggest(java.util.Arrays.stream(Denizens.FACTIONS).map(f -> f.id()), sb));
    d.register(
        literal("noctis")
            .then(
                literal("peace")
                    .executes(c -> status(c.getSource()))
                    .then(literal("status").executes(c -> status(c.getSource())))
                    .then(literal("tribute").then(arg.executes(c -> run(c.getSource(), StringArgumentType.getString(c, "faction"), 0))))
                    .then(literal("atone").then(argument("faction", StringArgumentType.word()).suggests((c, sb) -> SharedSuggestionProvider.suggest(java.util.Arrays.stream(Denizens.FACTIONS).map(f -> f.id()), sb)).executes(c -> run(c.getSource(), StringArgumentType.getString(c, "faction"), 1))))
                    .then(literal("truce").then(argument("faction", StringArgumentType.word()).suggests((c, sb) -> SharedSuggestionProvider.suggest(java.util.Arrays.stream(Denizens.FACTIONS).map(f -> f.id()), sb)).executes(c -> run(c.getSource(), StringArgumentType.getString(c, "faction"), 2))))
                    .then(literal("duel").then(argument("faction", StringArgumentType.word()).suggests((c, sb) -> SharedSuggestionProvider.suggest(java.util.Arrays.stream(Denizens.FACTIONS).map(f -> f.id()), sb)).executes(c -> run(c.getSource(), StringArgumentType.getString(c, "faction"), 3))))));
  }

  static int factionId(String id) {
    for (int i = 0; i < Denizens.FACTIONS.length; i++) if (Denizens.FACTIONS[i].id().equals(id)) return i;
    return -1;
  }

  static int run(CommandSourceStack src, String id, int what) {
    if (!(src.getEntity() instanceof ServerPlayer p) || !(p.level() instanceof ServerLevel l)) return 0;
    int f = factionId(id);
    if (f < 0) {
      src.sendFailure(T.tr("No such faction: %s", id));
      return 0;
    }
    long now = l.getGameTime();
    if (!emissaryNear(l, p, f, now)) {
      Noctis.say(p, T.tr("§7No emissary of %s is near. Find one at the edge of their settlement.", Denizens.FACTIONS[f].title()));
      return 0;
    }
    var r =
        switch (what) {
          case 0 -> tribute(l, p, f, now);
          case 1 -> atone(l, p, f, now);
          case 2 -> truce(l, p, f, now);
          default -> duel(l, p, f, now);
        };
    explain(p, f, what, r);
    return r == Result.OK || r == Result.PENDING ? 1 : 0;
  }

  /** Says why an attempt did not go through. */
  static void explain(ServerPlayer p, int f, int what, Result r) {
    var title = Denizens.FACTIONS[f].title();
    switch (r) {
      case NOT_ELIGIBLE -> Noctis.say(p, T.tr("§7%s has no grudge of that size against you.", title));
      case EXTERMINATION -> Noctis.say(p, T.tr("§4%s will hear nothing. The order for your death stands.", title));
      case NO_GOODS -> Noctis.say(p, T.tr("§cYou do not carry what they ask. Look at the terms again."));
      case ACTIVE -> Noctis.say(p, what == 3 ? T.tr("§7You are already in a duel.") : T.tr("§7You already hold a truce with %s.", title));
      case NO_WAGER -> Noctis.say(p, T.tr("§cA duel needs a wager of %s in your wallet.", Coins.words(WAGER)));
      case NO_SPACE -> Noctis.say(p, T.tr("§cThere is no room here. Find open ground."));
      case NO_EMISSARY -> Noctis.say(p, T.tr("§7There is no emissary here."));
      default -> {}
    }
  }

  static int status(CommandSourceStack src) {
    if (!(src.getEntity() instanceof ServerPlayer p) || !(p.level() instanceof ServerLevel l)) return 0;
    var b = WorldBrain.get(l);
    var data = book(l).peace;
    long now = l.getGameTime();
    int shown = 0;
    Noctis.say(p, T.tr("§6Peace terms"));
    for (int f = 0; f < WorldBrain.F; f++) {
      int g = b.grudge(p.getUUID(), f);
      var t = data.truce(p.getUUID(), f, now);
      var a = data.atone(p.getUUID(), f);
      if (g < 10 && t == null && a == null) continue;
      shown++;
      var line = T.tr("§7%s • grudge %s", Denizens.FACTIONS[f].title(), g);
      if (t != null) line = line.append(T.tr(" • truce for %s more days", Math.max(1, (t.until() - now) / Raids.DAY)));
      if (a != null) line = line.append(T.tr(" • atoning (%s)", a.kind == 0 ? T.tr("restitution") : a.kind == 1 ? T.tr("blood") : T.tr("cleansing %s of %s", a.progress, a.need)));
      Noctis.say(p, line);
    }
    if (shown == 0) Noctis.say(p, T.tr("§7Nobody holds a grudge against you."));
    return shown;
  }
}
