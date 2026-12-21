package br.noctis;

import static br.noctis.Realm.G;
import static br.noctis.WorldBrain.F;

import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.UUID;
import net.minecraft.core.BlockPos;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.nbt.ListTag;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.Difficulty;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.entity.item.ItemEntity;
import net.minecraft.world.entity.raid.Raider;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.level.levelgen.Heightmap;
import net.neoforged.neoforge.common.NeoForge;
import net.neoforged.neoforge.event.entity.EntityJoinLevelEvent;
import net.neoforged.neoforge.event.entity.living.LivingDeathEvent;

/**
 * The parties on the road (docs/FACTION_AI.md 4.5 and section 14): caravans that carry relief and trade between settlements, war
 * bands on the march to a siege, relief columns for a besieged ally, and the patrols that keep a settlement's own roads.
 *
 * <p>A party is a handful of numbers on a planned road. Only when a player is near does it step into the world as bodies (a
 * merchant and guards, or a squad of raiders) that follow its point on the road; when nobody is near the bodies leave and the
 * numbers go on. The abstract road has its own dangers (wilderness, enemy land, enemy parties) which stop applying where a
 * player stands guard. A killed party takes its cargo with it, so a cut road is a shortage later.
 */
final class Parties {
  private Parties() {}

  static final int CARAVAN = 0, WARBAND = 1, RELIEF = 2;
  private static final String GUARD = T.n("Caravan Guard"), SOLDIER = T.n("Relief Soldier"), HOST = T.n("War Host");
  static final String[] KIND_NAME = {T.n("Caravan"), T.n("War host"), T.n("Relief column")};
  /** Blocks per tick: a loaded cart, a host with its train, a column in a hurry. */
  static final double[] SPEED = {0.10, 0.075, 0.13};
  /** Bodies in the world at once for all parties together, and the distance from a player at which a party steps into the world. */
  static final int MAX_BODIES = 28, NEAR = 110;
  /** The percent chance per step that the open road costs a party a member: wilderness. */
  static final double WILD = 0.22;

  static final class Party {
    final UUID id;
    int kind, faction, buyer, dim, members, guards, morale = 70;
    UUID from, to, siege;
    int[] route = new int[4];
    double len = 1, at, speed = 0.1;
    final float[] cargo = new float[G];
    long born;
    /** Parked at its destination (a host that has begun its siege stays until the siege ends). */
    boolean parked;
    // runtime only
    boolean gone;
    final List<UUID> bodies = new ArrayList<>();
    final Map<UUID, Integer> escort = new HashMap<>();
    long spawned;

    Party(UUID id) {
      this.id = id;
    }

    int[] where() {
      return Raids.routeAt(route, parked ? 1 : at);
    }

    CompoundTag save() {
      var t = new CompoundTag();
      t.putString("id", id.toString());
      t.putString("from", from.toString());
      t.putString("to", to.toString());
      if (siege != null) t.putString("siege", siege.toString());
      t.putIntArray("v", new int[] {kind, faction, buyer, dim, members, guards, morale, parked ? 1 : 0});
      t.putIntArray("route", route);
      t.putDouble("at", at);
      t.putDouble("len", len);
      t.putDouble("sp", speed);
      t.putLong("born", born);
      var c = new ListTag();
      for (float v : cargo) c.add(net.minecraft.nbt.FloatTag.valueOf(v));
      t.put("cargo", c);
      return t;
    }

    static Party load(CompoundTag t) {
      try {
        var p = new Party(UUID.fromString(t.getStringOr("id", "")));
        p.from = UUID.fromString(t.getStringOr("from", ""));
        p.to = UUID.fromString(t.getStringOr("to", ""));
        t.getString("siege").ifPresent(s -> p.siege = UUID.fromString(s));
        var v = t.getIntArray("v").orElse(new int[8]);
        if (v.length < 8) return null;
        p.kind = Math.clamp(v[0], 0, 2);
        p.faction = Math.clamp(v[1], 0, F - 1);
        p.buyer = Math.clamp(v[2], 0, F - 1);
        p.dim = v[3];
        p.members = Math.max(0, v[4]);
        p.guards = Math.max(0, v[5]);
        p.morale = Math.clamp(v[6], 0, 100);
        p.parked = v[7] == 1;
        p.route = t.getIntArray("route").orElse(new int[0]);
        if (p.route.length < 4 || p.route.length % 2 != 0) return null;
        p.at = Math.clamp(t.getDoubleOr("at", 0), 0, 1);
        p.len = Math.max(1, t.getDoubleOr("len", 1));
        p.speed = Math.clamp(t.getDoubleOr("sp", 0.1), 0.01, 1);
        p.born = t.getLongOr("born", 0);
        var c = t.getListOrEmpty("cargo");
        for (int i = 0; i < G && i < c.size(); i++) p.cargo[i] = Math.max(0, c.getFloatOr(i, 0));
        return p;
      } catch (IllegalArgumentException e) {
        return null;
      }
    }
  }

  // ------------------------------------------------------------------ making parties

  private static Party make(Realm r, WorldBrain b, int kind, int faction, int buyer, WorldBrain.Settlement from, WorldBrain.Settlement to, int members, int guards, long now) {
    if (from.dim != to.dim || r.parties.size() >= Realm.MAX_PARTIES) return null;
    var p = new Party(UUID.randomUUID());
    p.kind = kind;
    p.faction = faction;
    p.buyer = buyer;
    p.dim = from.dim;
    p.from = from.id;
    p.to = to.id;
    p.members = members;
    p.guards = guards;
    p.route = Raids.route(from.x, from.z, to.x, to.z, (int) (r.next() & 0xffff));
    p.len = Math.max(20, Raids.routeLength(p.route));
    p.speed = SPEED[kind];
    p.born = now;
    r.parties.add(p);
    r.setDirty();
    return p;
  }

  /** A caravan from one settlement to another carrying {@code cargo}. Its escort scales with the value on the cart and the faction's temper. */
  static Party caravan(Realm r, WorldBrain b, int f, WorldBrain.Settlement from, WorldBrain.Settlement to, float[] cargo, int buyer, long now) {
    float value = 0;
    for (float c : cargo) value += c;
    int guards = Math.clamp(1 + (int) (value / 35) + (WorldBrain.bloc(f) == 2 ? 1 : 0), 1, 5);
    var p = make(r, b, CARAVAN, f, buyer, from, to, guards + 1, guards, now);
    if (p == null) return null;
    System.arraycopy(cargo, 0, p.cargo, 0, G);
    r.count(Realm.Stat.CARAVANS_SENT);
    return p;
  }

  static Party warband(Realm r, WorldBrain b, int f, WorldBrain.Settlement from, WorldBrain.Settlement to, int members, UUID siege, long now) {
    var p = make(r, b, WARBAND, f, f, from, to, members, members, now);
    if (p != null) p.siege = siege;
    return p;
  }

  static Party relief(Realm r, WorldBrain b, int f, WorldBrain.Settlement from, WorldBrain.Settlement to, int members, UUID siege, long now) {
    var p = make(r, b, RELIEF, f, f, from, to, members, members, now);
    if (p != null) p.siege = siege;
    return p;
  }

  static Party byId(Realm r, UUID id) {
    if (id == null) return null;
    for (var p : r.parties) if (p.id.equals(id)) return p;
    return null;
  }

  /** Is a party already bound for this settlement? */
  static boolean heading(Realm r, UUID settlement) {
    for (var p : r.parties) if (p.to.equals(settlement) && p.kind != WARBAND) return true;
    return false;
  }

  /** Is a trade caravan already on the road between the two factions? */
  static boolean routeOpen(Realm r, int a, int c) {
    for (var p : r.parties) if (p.kind == CARAVAN && ((p.faction == a && p.buyer == c) || (p.faction == c && p.buyer == a))) return true;
    return false;
  }

  static int count(Realm r, int kind) {
    int n = 0;
    for (var p : r.parties) if (p.kind == kind) n++;
    return n;
  }

  // ------------------------------------------------------------------ the step

  /** Every 100 ticks: every party moves, meets its dangers, arrives or is lost; bodies appear and vanish with the players. */
  static void step(MinecraftServer server, Realm r, WorldBrain b, long now) {
    r.inParties = true;
    try {
      move(server, r, b, now);
    } finally {
      r.inParties = false;
      if (r.parties.removeIf(q -> q.gone)) r.setDirty();
    }
    if (server != null) escorts(server, r, b, now);
  }

  private static void move(MinecraftServer server, Realm r, WorldBrain b, long now) {
    for (int i = r.parties.size() - 1; i >= 0; i--) {
      var p = r.parties.get(i);
      if (p.gone) continue;
      var dest = b.settlements.get(p.to);
      var origin = b.settlements.get(p.from);
      if (dest == null || origin == null || p.members <= 0) {
        lose(server, r, b, p, now, -1, false);
        continue;
      }
      ServerLevel level = server == null ? null : Raids.levelOf(server, b, p.dim);
      boolean watched = level != null && playerNear(level, p, 64);
      if (!p.parked) p.at = Math.min(1, p.at + p.speed * Realm.PARTY / p.len);
      int[] at = p.where();
      if (!watched && !p.parked) {
        danger(r, b, p, at, now);
        if (p.gone) continue;
      }
      if (p.at >= 1 && !p.parked) {
        if (arrive(server, r, b, p, origin, dest, now)) {
          p.gone = true;
          continue;
        }
      }
      if (level != null) bodies(level, r, b, p, at, now);
      if (p.morale < 100 && now % 600 < Realm.PARTY) p.morale++;
    }
  }

  private static boolean playerNear(ServerLevel l, Party p, double range) {
    int[] at = p.where();
    for (var pl : l.players()) {
      if (pl.isSpectator()) continue;
      double dx = pl.getX() - at[0], dz = pl.getZ() - at[1];
      if (dx * dx + dz * dz <= range * range) return true;
    }
    return false;
  }

  /** The abstract road: wilderness, enemy land and enemy parties. Returns true when the party is gone. */
  private static void danger(Realm r, WorldBrain b, Party p, int[] at, long now) {
    // the wilds take a member now and then; a deeper realm is more hostile and a bigger escort fends better
    double wild = WILD * (b.dimName(p.dim).equals("overworld") ? 1 : 1.8) * 3.0 / (2 + p.guards);
    if (p.kind != RELIEF && r.chance(wild)) {
      p.members--;
      if (p.guards > 0) p.guards--;
      if (p.members <= 0) {
        lose(null, r, b, p, now, -1, false);
        return;
      }
    }
    // enemy ground: a party of a faction at war with the owner of the land under it may be stopped by their patrols
    if (p.kind == CARAVAN || p.kind == RELIEF) {
      int own = b.ownerAt(b.dims.get(Math.min(p.dim, b.dims.size() - 1)), at[0], at[1]);
      if (own >= 0 && own != p.faction && own != p.buyer && (r.atWar(own, p.faction) || b.relation(own, p.faction) <= -60) && r.chance(5.0)) {
        loseTo(r, b, p, own, now);
        return;
      }
    }
    // enemy parties on the same road
    for (var q : r.parties) {
      if (q == p || q.dim != p.dim || q.faction == p.faction || q.kind == RELIEF && p.kind == RELIEF) continue;
      boolean foes = r.atWar(p.faction, q.faction) || b.relation(p.faction, q.faction) <= -60;
      if (!foes || (q.kind == CARAVAN && p.kind != WARBAND)) continue;
      int[] qa = q.where();
      double dx = qa[0] - at[0], dz = qa[1] - at[1];
      if (dx * dx + dz * dz > 40 * 40) continue;
      // numbers and nerve decide it
      double sp = p.members * (50 + p.morale / 2.0) * (p.kind == CARAVAN ? 0.5 : 1);
      double sq = q.members * (50 + q.morale / 2.0) * (q.kind == CARAVAN ? 0.5 : 1);
      var win = r.unit() * (sp + sq) < sp ? p : q;
      var lose = win == p ? q : p;
      int dead = Math.max(1, lose.members * 2 / 3);
      lose.members -= dead;
      win.members -= Math.max(0, Math.min(win.members - 1, dead / 3));
      win.morale = Math.min(100, win.morale + 5);
      lose.morale = Math.max(0, lose.morale - 25);
      if (lose.kind == WARBAND) r.sieges.stream().filter(s -> s.id.equals(lose.siege)).forEach(s -> s.force = Math.max(0, s.force - dead * 4));
      if (lose.members <= 0) {
        if (lose.kind == CARAVAN) loseTo(r, b, lose, win.faction, now);
        else lose(null, r, b, lose, now, -1, false);
        if (lose == p) return;
      }
    }
  }

  /** A caravan was taken by a faction: it keeps half the goods, and the owner and the raider part a little further. */
  static void loseTo(Realm r, WorldBrain b, Party p, int by, long now) {
    if (p.gone) return;
    var to = b.settlements.get(p.to);
    for (int g = 0; g < G; g++) Economy.add(b.factions[by], g, Math.round(p.cargo[g] / 2));
    int[] at = p.where();
    if (p.kind == CARAVAN) {
      r.write(now, Realm.Ch.CARAVAN_RAIDED, p.faction, by, p.dim, at[0], at[1], 0, to == null ? "" : to.site);
      r.count(Realm.Stat.CARAVANS_RAIDED);
      Diplomacy.sour(r, b, p.faction, by, 5, 2, now);
      r.fac[p.faction].grief[by] = Math.min(100, r.fac[p.faction].grief[by] + 12);
      r.fac[p.faction].anger = Math.min(100, r.fac[p.faction].anger + 5);
      Gossip.start(r, Realm.W_RAIDED, p.faction, by, 95, p.faction, now);
    }
    p.gone = true;
    if (!r.inParties) r.parties.remove(p);
    r.setDirty();
  }

  /** A party ended on the road. {@code by} is the faction that did it or -1; {@code player} the player that did it. */
  static void lose(MinecraftServer server, Realm r, WorldBrain b, Party p, long now, int by, boolean player) {
    if (p.gone) return;
    p.gone = true;
    if (!r.inParties) r.parties.remove(p);
    r.setDirty();
    if (p.kind == CARAVAN) {
      var to = b.settlements.get(p.to);
      int[] at = p.where();
      r.count(Realm.Stat.CARAVANS_LOST);
      if (player) r.write(now, Realm.Ch.CARAVAN_ROBBED, p.faction, -1, p.dim, at[0], at[1], 0, to == null ? "" : to.site);
      else r.write(now, Realm.Ch.CARAVAN_LOST, p.faction, -1, p.dim, at[0], at[1], 0, to == null ? "" : to.site);
      if (to != null) {
        var h = r.holds.get(to.id);
        if (h != null) h.raided = Math.max(h.raided, now - 2 * Realm.ECON);
      }
    } else if (p.kind == WARBAND) {
      var s = r.siegeOf(p.to);
      if (s != null && p.id.equals(s.party)) Diplomacy.breakSiege(r, b, s, now, "lost");
    }
  }

  /** The party reached its destination. Returns true when it should be removed. */
  private static boolean arrive(MinecraftServer server, Realm r, WorldBrain b, Party p, WorldBrain.Settlement from, WorldBrain.Settlement to, long now) {
    switch (p.kind) {
      case CARAVAN -> {
        // a settlement that fell or changed hands while the cart was on the road does not take the goods of the old owner
        if (to.state == WorldBrain.SState.FALLEN.ordinal() || (to.faction != p.faction && to.faction != p.buyer)) {
          loseTo(r, b, p, to.faction, now);
          return false;
        }
        Economy.deliver(r, b, p, to, now);
        if (server != null) pay(server, r, b, p, to, now);
        return true;
      }
      case WARBAND -> {
        p.parked = true;
        Diplomacy.arrived(r, b, p, to, now);
        return false;
      }
      default -> {
        p.parked = true;
        Diplomacy.reliefArrived(r, b, p, to, now);
        return false;
      }
    }
  }

  // ------------------------------------------------------------------ bodies

  private static ServerLevel levelOf(MinecraftServer server, WorldBrain b, int dim) {
    return Raids.levelOf(server, b, dim);
  }

  /** Steps a party into the world near a player, keeps its bodies on its point, or takes them back when everybody left. */
  private static void bodies(ServerLevel l, Realm r, WorldBrain b, Party p, int[] at, long now) {
    boolean near = playerNear(l, p, NEAR) && l.getDifficulty() != Difficulty.PEACEFUL;
    var anchor = new BlockPos(at[0], 0, at[1]);
    if (!near || !l.hasChunkAt(anchor)) {
      if (!p.bodies.isEmpty()) {
        for (var id : p.bodies) {
          var e = l.getEntity(id);
          if (e != null) e.discard();
        }
        p.bodies.clear();
      }
      return;
    }
    var ground = l.getHeightmapPos(Heightmap.Types.MOTION_BLOCKING_NO_LEAVES, anchor);
    var tagAnchor = new int[] {ground.getX(), ground.getY(), ground.getZ()};
    p.bodies.removeIf(id -> {
      var e = l.getEntity(id);
      return e == null || !e.isAlive();
    });
    if (p.bodies.isEmpty() && p.members > 0 && bodyCount(r) + p.members <= MAX_BODIES) spawn(l, r, b, p, ground, now);
    for (var id : p.bodies) {
      var e = l.getEntity(id);
      if (e == null) continue;
      var tag = e.getPersistentData();
      tag.putIntArray("noctisAnchor", tagAnchor);
      if (tag.getIntOr("noctisGuard", 0) == 1) tag.putIntArray("noctisPost", tagAnchor);
      double dx = e.getX() - ground.getX(), dz = e.getZ() - ground.getZ();
      if (dx * dx + dz * dz > 40 * 40 && !playerWatching(l, e)) e.teleportTo(ground.getX() + .5 + (e.getId() % 5 - 2), ground.getY(), ground.getZ() + .5 + (e.getId() % 3 - 1));
    }
  }

  private static boolean playerWatching(ServerLevel l, Entity e) {
    return l.getNearestPlayer(e, 48) != null;
  }

  static int bodyCount(Realm r) {
    int n = 0;
    for (var q : r.parties) n += q.bodies.size();
    return n;
  }

  private static void spawn(ServerLevel l, Realm r, WorldBrain b, Party p, BlockPos ground, long now) {
    int clan = Denizens.FACTIONS[p.faction].clan();
    var made = new ArrayList<Mob>();
    int count = p.members;
    boolean merchant = p.kind == CARAVAN;
    for (int i = 0; i < count; i++) {
      var pos = RaidForces.spot(l, ground, i * 1.1, 2 + i % 3, (int) (p.id.getLeastSignificantBits() & 0xff) + i);
      if (pos == null) pos = ground;
      Mob m;
      if (merchant && i == 0) {
        var d = Denizens.spawn(l, pos, p.faction, 0, 2);
        m = d;
        if (d != null) d.setCustomName(T.tr("%s §7• Caravaneer", Denizens.FACTIONS[p.faction].title()));
      } else {
        int role = merchant ? 0 : i % 3;
        var g = Clans.spawn(l, pos, clan, role);
        m = g;
        if (g != null) {
          var tag = g.getPersistentData();
          tag.putInt("noctisFaction", p.faction);
          g.setCustomName(T.tr("%s §7• %s", Denizens.FACTIONS[p.faction].title(), T.tr(merchant ? GUARD : p.kind == RELIEF ? SOLDIER : HOST)));
          if (merchant || p.kind == RELIEF) {
            tag.putInt("noctisGuard", 1);
            tag.putIntArray("noctisPost", new int[] {pos.getX(), pos.getY(), pos.getZ()});
            NpcBrain.armGuard(g);
          }
        }
      }
      if (m == null) continue;
      m.getPersistentData().putString("noctisParty", p.id.toString());
      m.getPersistentData().putIntArray("noctisAnchor", new int[] {ground.getX(), ground.getY(), ground.getZ()});
      m.setPersistenceRequired();
      made.add(m);
    }
    if (made.isEmpty()) return;
    for (var m : made) p.bodies.add(m.getUUID());
    p.spawned = now;
  }

  /** The anchor a party's body should walk to, or null for a body that is not a party's. */
  static BlockPos anchorOf(Entity e) {
    var tag = e.getPersistentData();
    if (!tag.contains("noctisParty")) return null;
    var a = tag.getIntArray("noctisAnchor").orElse(null);
    return a == null || a.length < 3 ? e.blockPosition() : new BlockPos(a[0], a[1], a[2]);
  }

  static void init() {
    NeoForge.EVENT_BUS.addListener(Parties::onDeath);
    NeoForge.EVENT_BUS.addListener(Parties::onJoin);
  }

  /** A body that was saved with a party that no longer exists leaves when it is read back; one whose party lives is listed again. */
  static void onJoin(EntityJoinLevelEvent e) {
    if (!e.loadedFromDisk() || !(e.getLevel() instanceof ServerLevel l) || !(e.getEntity() instanceof Mob m)) return;
    var s = m.getPersistentData().getStringOr("noctisParty", "");
    if (s.isEmpty()) return;
    try {
      var p = byId(Realm.book(l), UUID.fromString(s));
      if (p == null) m.discard();
      else if (!p.bodies.contains(m.getUUID())) p.bodies.add(m.getUUID());
    } catch (IllegalArgumentException ex) {
      m.discard();
    }
  }

  /** A body of a party died. A caravaneer killed by a player is a robbery; the others are only losses. */
  static void onDeath(LivingDeathEvent e) {
    if (!(e.getEntity() instanceof Mob m) || !(m.level() instanceof ServerLevel l) || !Config.brain()) return;
    var s = m.getPersistentData().getStringOr("noctisParty", "");
    if (s.isEmpty()) return;
    UUID id;
    try {
      id = UUID.fromString(s);
    } catch (IllegalArgumentException ex) {
      return;
    }
    var r = Realm.book(l);
    var b = WorldBrain.get(l);
    var p = byId(r, id);
    if (p == null) return;
    long now = l.getGameTime();
    p.bodies.remove(m.getUUID());
    p.members = Math.max(0, p.members - 1);
    if (p.guards > 0 && !(m instanceof Denizens.Denizen)) p.guards--;
    p.morale = Math.max(0, p.morale - 12);
    var killer = e.getSource().getEntity() instanceof ServerPlayer sp ? sp : null;
    boolean boss = p.kind == CARAVAN && m instanceof Denizens.Denizen;
    if (p.kind == WARBAND) {
      var siege = r.sieges.stream().filter(x -> id.equals(x.party)).findFirst().orElse(null);
      if (siege != null) siege.force = Math.max(0, siege.force - 6);
    }
    if (boss || p.members <= 0) {
      if (killer != null && p.kind == CARAVAN) robbed(l, r, b, p, m, killer, now);
      else lose(l.getServer(), r, b, p, now, -1, false);
    }
    r.setDirty();
  }

  /** A player killed the caravaneer: the cart is theirs. The faction hears, the shelves of the buyer stay empty. */
  static void robbed(ServerLevel l, Realm r, WorldBrain b, Party p, Mob at, ServerPlayer killer, long now) {
    var item = new ItemStack[] {
      new ItemStack(Items.BREAD, Math.clamp(Math.round(p.cargo[Realm.FOOD] / 3), 0, 24)),
      new ItemStack(Foundry.item("blood_vial"), Math.clamp(Math.round(p.cargo[Realm.BLOOD] / 6), 0, 8)),
      new ItemStack(Items.IRON_INGOT, Math.clamp(Math.round(p.cargo[Realm.STEEL] / 4), 0, 16)),
      new ItemStack(Foundry.item("silver_ingot"), Math.clamp(Math.round(p.cargo[Realm.SILVER] / 5), 0, 12)),
      new ItemStack(Foundry.item(Denizens.FACTIONS[p.faction].gem()), Math.clamp(Math.round(p.cargo[Realm.RELICS]), 0, 3))
    };
    for (var s : item) if (!s.isEmpty()) l.addFreshEntity(new ItemEntity(l, at.getX(), at.getY() + .5, at.getZ(), s));
    int dim = b.dim(l.dimension().identifier());
    b.addGrudge(killer.getUUID(), killer.getPlainTextName(), p.faction, 12, WorldBrain.Cause.RAIDED_CARAVAN, dim, at.getBlockX(), at.getBlockZ(), p.members + 1, now);
    b.adjustEsteem(killer.getUUID(), killer.getPlainTextName(), p.faction, -8, now);
    for (int f = 0; f < F; f++) if (f != p.faction && b.relation(f, p.faction) <= -25) b.adjustEsteem(killer.getUUID(), killer.getPlainTextName(), f, 2, now);
    b.addRumour(WorldBrain.Cause.RAIDED_CARAVAN, killer.getPlainTextName(), 48, dim, at.getBlockX(), at.getBlockZ(), now, 1 << p.faction);
    lose(l.getServer(), r, b, p, now, -1, true);
    for (var d : p.bodies) {
      var e = l.getEntity(d);
      if (e instanceof Mob m && m.isAlive()) m.setTarget(killer);
    }
    killer.sendOverlayMessage(T.tr("§7You took the cart of %s. They will hear of it.", Denizens.FACTIONS[p.faction].title()));
  }

  // ------------------------------------------------------------------ escorts

  /** A player who walks with a caravan of a faction that does not hate them earns credit; on arrival it turns into silver and esteem. */
  private static void escorts(MinecraftServer server, Realm r, WorldBrain b, long now) {
    for (var p : r.parties) {
      if (p.kind != CARAVAN || p.parked) continue;
      var l = Raids.levelOf(server, b, p.dim);
      if (l == null) continue;
      int[] at = p.where();
      for (var pl : l.players()) {
        if (pl.isSpectator() || pl.isCreative()) continue;
        double dx = pl.getX() - at[0], dz = pl.getZ() - at[1];
        if (dx * dx + dz * dz > 40 * 40 || b.rung(pl.getUUID(), p.faction) >= 2) continue;
        p.escort.merge(pl.getUUID(), 1, Integer::sum);
      }
    }
  }

  private static void pay(MinecraftServer server, Realm r, WorldBrain b, Party p, WorldBrain.Settlement to, long now) {
    for (var en : p.escort.entrySet()) {
      if (en.getValue() < 8) continue;
      var pl = server.getPlayerList().getPlayer(en.getKey());
      if (pl == null) continue;
      int silver = Math.clamp(1 + en.getValue() / 12, 1, 6);
      var stack = new ItemStack(Foundry.item("silver_ingot"), silver);
      if (!pl.getInventory().add(stack)) pl.drop(stack, false);
      b.adjustEsteem(pl.getUUID(), pl.getPlainTextName(), p.faction, 5, now);
      if (b.grudge(pl.getUUID(), p.faction) > 0) b.shiftGrudge(pl.getUUID(), pl.getPlainTextName(), p.faction, -3, now);
      pl.sendOverlayMessage(T.tr("§7The caravan reached %s. %s pays you %s silver.", PlaceNames.shortLabel(to.id, to.site), Denizens.FACTIONS[p.faction].title(), silver));
      r.fac[p.faction].hope = Math.min(95, r.fac[p.faction].hope + 2);
    }
  }

  // ------------------------------------------------------------------ one body against another

  /** Do two bodies of the war make enemies? Both must carry a faction; the raiders of the old three clans keep fighting by clan when one has none. */
  static boolean rivals(Entity a, Entity c) {
    int fa = a.getPersistentData().getIntOr("noctisFaction", -1), fc = c.getPersistentData().getIntOr("noctisFaction", -1);
    if (fa >= 0 && fc >= 0 && fa < F && fc < F) {
      if (fa == fc) return false;
      if (!(a.level() instanceof ServerLevel l)) return false;
      var b = WorldBrain.get(l);
      var r = Realm.book(l);
      return r.atWar(fa, fc) || b.relation(fa, fc) <= -60;
    }
    return Clans.faction(a) != Clans.faction(c);
  }

  /** Is this raider an enemy of a guard of {@code faction}, by the war and not by the clan? */
  static boolean enemyOf(int faction, Raider other) {
    int fo = other.getPersistentData().getIntOr("noctisFaction", -1);
    if (fo < 0 || fo >= F || fo == faction || !(other.level() instanceof ServerLevel l)) return false;
    return Realm.book(l).atWar(faction, fo) || WorldBrain.get(l).relation(faction, fo) <= -60;
  }
}
