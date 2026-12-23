package br.noctis;

import com.mojang.serialization.Codec;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.UUID;
import net.minecraft.core.BlockPos;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.nbt.ListTag;
import net.minecraft.resources.Identifier;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.Difficulty;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.EntitySpawnReason;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.entity.raid.Raider;
import net.minecraft.world.level.ChunkPos;
import net.minecraft.world.level.saveddata.SavedData;
import net.minecraft.world.level.saveddata.SavedDataType;
import net.minecraft.world.phys.AABB;
import net.neoforged.neoforge.common.NeoForge;
import net.neoforged.neoforge.event.entity.EntityJoinLevelEvent;
import net.neoforged.neoforge.event.entity.living.LivingDamageEvent;
import net.neoforged.neoforge.event.entity.living.LivingDeathEvent;
import net.neoforged.neoforge.event.server.ServerStoppedEvent;
import net.neoforged.neoforge.event.tick.ServerTickEvent;

/**
 * Who lives in the towns (docs/POPULATION.md). Every settlement the world brain knows, old worlds included, is peopled while a
 * player is near: townsfolk ({@link TownFolk}) by its size, a keeper for every trade that has none, and guards. Those bodies are
 * never saved; they are made again, the same people, the next time. What is saved is only what was lost: the dead, the residents
 * to be replaced, and how far the town has recovered from a raid. No block is ever changed.
 */
final class Populace extends SavedData {

  // ------------------------------------------------------------------ what is saved

  /** A resident placed by the structure who died: somebody takes the trade and the post after a while. */
  record Vacancy(int faction, int role, int rank, BlockPos post, long time) {}

  static final class Census {
    /** 0 emptied to 1 full: falls at once with the town's fortunes, climbs back over a day. */
    float level = 1;
    long last, guardLost;
    /** Body number to the time it died (townsfolk 0.., keepers 1000 + role); and how many people that number has had. */
    final Map<Integer, Long> dead = new HashMap<>();
    final Map<Integer, Integer> gen = new HashMap<>();
    final List<Vacancy> vacancies = new ArrayList<>();
  }

  final Map<UUID, Census> census = new HashMap<>();

  Census census(UUID id) {
    return census.computeIfAbsent(id, k -> new Census());
  }

  CompoundTag save() {
    var all = new CompoundTag();
    for (var e : census.entrySet()) {
      var c = e.getValue();
      var t = new CompoundTag();
      t.putFloat("level", c.level);
      t.putLong("last", c.last);
      t.putLong("guard", c.guardLost);
      var dead = new ListTag();
      for (var d : c.dead.entrySet()) {
        var x = new CompoundTag();
        x.putInt("n", d.getKey());
        x.putLong("t", d.getValue());
        x.putInt("g", c.gen.getOrDefault(d.getKey(), 0));
        dead.add(x);
      }
      for (var g : c.gen.entrySet())
        if (!c.dead.containsKey(g.getKey())) {
          var x = new CompoundTag();
          x.putInt("n", g.getKey());
          x.putInt("g", g.getValue());
          dead.add(x);
        }
      t.put("dead", dead);
      var vac = new ListTag();
      for (var v : c.vacancies) {
        var x = new CompoundTag();
        x.putIntArray("v", new int[] {v.faction, v.role, v.rank, v.post.getX(), v.post.getY(), v.post.getZ()});
        x.putLong("t", v.time);
        vac.add(x);
      }
      t.put("vacancies", vac);
      all.put(e.getKey().toString(), t);
    }
    var out = new CompoundTag();
    out.put("towns", all);
    return out;
  }

  static Populace load(CompoundTag in) {
    var p = new Populace();
    var all = in.getCompoundOrEmpty("towns");
    for (String key : all.keySet()) {
      var t = all.getCompoundOrEmpty(key);
      Census c;
      try {
        c = p.census(UUID.fromString(key));
      } catch (IllegalArgumentException ex) {
        continue;
      }
      c.level = Math.clamp(t.getFloatOr("level", 1), 0, 1);
      c.last = t.getLongOr("last", 0);
      c.guardLost = t.getLongOr("guard", 0);
      for (var x : t.getListOrEmpty("dead"))
        if (x instanceof CompoundTag d) {
          int n = d.getIntOr("n", 0);
          d.getLong("t").ifPresent(time -> c.dead.put(n, time));
          if (d.getIntOr("g", 0) > 0) c.gen.put(n, d.getIntOr("g", 0));
        }
      for (var x : t.getListOrEmpty("vacancies"))
        if (x instanceof CompoundTag v) {
          var a = v.getIntArray("v").orElse(new int[0]);
          if (a.length == 6 && c.vacancies.size() < MAX_VACANCIES)
            c.vacancies.add(new Vacancy(Math.clamp(a[0], 0, Denizens.FACTIONS.length - 1), Math.clamp(a[1], 0, 4), Math.clamp(a[2], 1, 5), new BlockPos(a[3], a[4], a[5]), v.getLongOr("t", 0)));
        }
    }
    return p;
  }

  static final Codec<Populace> CODEC = CompoundTag.CODEC.xmap(Populace::load, Populace::save);
  static final SavedDataType<Populace> TYPE = new SavedDataType<>(Identifier.fromNamespaceAndPath("noctis", "populace"), () -> new Populace(), CODEC);

  static Populace book(MinecraftServer server) {
    return server.getDataStorage().computeIfAbsent(TYPE);
  }

  // ------------------------------------------------------------------ how many

  /** Townsfolk of a settlement of each size (tier 1..5) when nobody else lives there. */
  static final int[] FOLK = {0, 16, 32, 72, 100, 130};
  static final int[] GUARDS = {0, 2, 3, 4, 6, 8};
  /** Most townsfolk alive in one level at once, whatever the towns ask; most bodies made for one town in one pass. */
  static final int MAX_FOLK = 260, PER_PASS = 6, PER_TICK = 2;
  /** A dead person is missed this long before somebody else comes; a fallen guard this long. */
  static final long REFILL = 24000, GUARD_REFILL = 6000;
  static final int MAX_VACANCIES = 40;
  /** A town wakes when a player is within its radius plus this, and sleeps beyond the larger one; a body farther than {@link #DORMANT} from every player stands still. */
  static final int WAKE = 80, SLEEP = 128, DORMANT = 56;
  /** A body is made when its place is this close to a player, and taken away beyond {@link #FAR}; one holding a pose only thinks within {@link #LIVELY}. */
  static final int SPAWN = 72, FAR = 96, LIVELY = 24;
  /** Time a town is given to load its residents before the empty trades are filled. */
  static final int SETTLE_IN = 60;
  /** Nanoseconds of block reading a tick. */
  static final long SCAN_BUDGET = 1_200_000;

  static final String GUARD_TAG = "noctisPopGuard";

  /** How full the town's fortunes let it be. */
  static float fortune(WorldBrain.Settlement s) {
    return switch (s.state()) {
      case THRIVING -> 1;
      case STRAINED -> .8f;
      case STARVING -> .6f;
      case BESIEGED -> .5f;
      case BURNING -> .35f;
      case FALLEN -> 0;
      case OCCUPIED -> .6f;
    };
  }

  /** Townsfolk wanted: by size, fewer where many residents of the trades already stand, fewer after a raid. */
  static int wanted(int tier, int residents, float level) {
    int base = FOLK[Math.clamp(tier, 1, 5)];
    return Math.round(Math.clamp(base - residents / 4, base / 2, base) * level);
  }

  /** The trades a town of this size cannot be without (indexes in Denizens.ROLES). */
  static int[] trades(int tier, int faction) {
    int own = java.util.Arrays.asList(Denizens.ROLES).indexOf(TownLook.SPECIALTY[faction][0]);
    if (tier >= 3) return new int[] {0, 1, 2, 3, 4};
    if (tier == 2) return own == 0 || own == 1 || own == 2 ? new int[] {0, 1, 2} : new int[] {0, 1, 2, own};
    return new int[] {0};
  }

  /** The work of the townsfolk of a faction: the list is drawn from in order, so every town has its crowd at the tavern. */
  static TownLook.Job[] jobs(int faction) {
    return JOBS[faction];
  }

  private static TownLook.Job[] j(TownLook.Job... a) {
    return a;
  }

  private static final TownLook.Job[][] JOBS = new TownLook.Job[Denizens.FACTIONS.length][];

  static {
    var L = TownLook.Job.LABOURER;
    var P = TownLook.Job.PORTER;
    var F = TownLook.Job.FARMHAND;
    var A = TownLook.Job.ARTISAN;
    var M = TownLook.Job.MINER;
    var W = TownLook.Job.CARRIER;
    var S = TownLook.Job.SWEEPER;
    var R = TownLook.Job.REVELLER;
    var C = TownLook.Job.CLERK;
    var N = TownLook.Job.LAMPLIGHTER;
    var G = TownLook.Job.FORAGER;
    var T_ = TownLook.Job.TRAVELLER;
    JOBS[0] = j(N, R, A, S, C, R, P, W, L, N, T_, R);
    JOBS[1] = j(G, R, L, P, A, R, W, G, L, F, T_, R);
    JOBS[2] = j(L, R, W, F, A, S, P, C, R, N, T_, L);
    JOBS[3] = j(F, G, R, N, S, C, W, P, R, A, T_, F);
    JOBS[4] = j(C, N, S, R, P, W, A, C, L, R, T_, N);
    JOBS[5] = j(M, L, A, P, R, M, W, S, R, L, T_, M);
    JOBS[6] = j(G, P, R, L, G, W, A, R, P, F, T_, G);
    JOBS[7] = j(F, S, W, C, L, F, R, G, P, F, T_, S);
    JOBS[8] = j(L, R, A, P, W, M, R, L, F, A, T_, R);
  }

  // ------------------------------------------------------------------ what is awake

  static final class Town {
    final UUID id;
    TownLayout layout;
    /** A second reading under way, of a town first read with some of it unloaded; the old one serves until it is done. */
    TownLayout next;
    int rereads;
    long woke;
    int faction = -1;
    boolean everFilled;
    /** Bodies still to be made: a few a tick, so that arriving at a town costs no single long tick. */
    final java.util.ArrayDeque<Integer> queue = new java.util.ArrayDeque<>();
    final Map<Integer, TownFolk> folk = new HashMap<>();
    final Map<Integer, Denizens.Denizen> keepers = new HashMap<>();
    final List<Raider> guards = new ArrayList<>();

    Town(UUID id) {
      this.id = id;
    }

    void send() {
      for (var f : folk.values()) f.discard();
      for (var d : keepers.values()) d.discard();
      for (var g : guards) g.discard();
      folk.clear();
      keepers.clear();
      guards.clear();
      queue.clear();
    }
  }

  static final Map<UUID, Town> TOWNS = new HashMap<>();
  /** Tests drive the system by hand. */
  static boolean auto = true;
  /** A test that builds its towns and peoples them within one tick: the entity sections are never "loaded" yet. */
  static boolean unticked;
  /** Cost counters: nanoseconds in the system, ticks seen, the longest tick. */
  static long statTicks, statNanos, statMaxNanos;

  static void init() {
    var bus = NeoForge.EVENT_BUS;
    bus.addListener(ServerTickEvent.Post.class, Perf.w("Populace.onTick", Populace::onTick));
    bus.addListener(Populace::onDeath);
    bus.addListener(Populace::onHurt);
    bus.addListener(net.neoforged.bus.api.EventPriority.HIGH, Populace::onJoin);
    bus.addListener((ServerStoppedEvent e) -> TOWNS.clear());
  }

  static void onTick(ServerTickEvent.Post e) {
    if (!auto) return;
    long t0 = System.nanoTime();
    var server = e.getServer();
    long now = server.overworld().getGameTime();
    if (Config.townsfolk() && Config.brain()) {
      for (var t : TOWNS.values()) {
        var l = levelOf(server, t.id);
        // one town is read at a time; one waiting for its chunks does not hold up the others
        if (l == null || t.layout == null) continue;
        var reading = t.next != null ? t.next : t.layout;
        if (!reading.done() && reading.step(l, SCAN_BUDGET, now - t.woke > 200)) break;
      }
      if (now % 20 == 7) pass(server, now);
      else drain(server, PER_TICK);
      if (now % 200 == 11) for (var p : server.getPlayerList().getPlayers()) TownBarks.ambient(p, now);
    } else if (!TOWNS.isEmpty()) {
      for (var t : TOWNS.values()) t.send();
      TOWNS.clear();
    }
    long dt = System.nanoTime() - t0;
    statTicks++;
    statNanos += dt;
    statMaxNanos = Math.max(statMaxNanos, dt);
  }

  /** Makes up to {@code budget} of the bodies the towns are waiting for. */
  static void drain(MinecraftServer server, int budget) {
    for (var t : TOWNS.values()) {
      if (t.queue.isEmpty()) continue;
      var l = levelOf(server, t.id);
      var s = WorldBrain.get(server).settlements.get(t.id);
      if (l == null || s == null) continue;
      while (budget > 0 && !t.queue.isEmpty()) {
        make(l, s, t, t.queue.poll());
        budget--;
      }
      if (budget <= 0) return;
    }
  }

  /** Where body number {@code i} belongs: its station, or a stretch of street. */
  private static BlockPos anchor(WorldBrain.Settlement s, Town t, int i) {
    return i < t.layout.stations.size() ? t.layout.stations.get(i).pos() : t.layout.pick(TownLayout.STREET, hash(s.id, i, 0) >>> 3);
  }

  private static void make(ServerLevel l, WorldBrain.Settlement s, Town t, int i) {
    if (t.folk.containsKey(i)) return;
    var c = book(l.getServer()).census(s.id);
    var f = folk(l, s, t, i, hash(s.id, i, c.gen.getOrDefault(i, 0)), !t.everFilled);
    if (f != null) t.folk.put(i, f);
  }

  /** Is a place near enough to somebody to be worth peopling? (A test without players peoples everything.) */
  private static boolean close(ServerLevel l, BlockPos p, int range) {
    return !auto || l.getNearestPlayer(p.getX() + .5, p.getY(), p.getZ() + .5, range, false) != null;
  }

  static ServerLevel levelOf(MinecraftServer server, UUID settlement) {
    var b = WorldBrain.get(server);
    var s = b.settlements.get(settlement);
    if (s == null) return null;
    for (var l : server.getAllLevels()) if (b.dimIfKnown(l.dimension().identifier()) == s.dim) return l;
    return null;
  }

  private static double distance(ServerLevel l, WorldBrain.Settlement s) {
    double best = Double.MAX_VALUE;
    for (var p : l.players()) {
      if (p.isSpectator()) continue;
      best = Math.min(best, Math.hypot(p.getX() - s.x, p.getZ() - s.z) - s.radius);
    }
    return best;
  }

  /** Once a second: wakes the towns near players, puts the others to sleep, and tends the waking ones. */
  static void pass(MinecraftServer server, long now) {
    var b = WorldBrain.get(server);
    for (var l : server.getAllLevels()) {
      int dim = b.dimIfKnown(l.dimension().identifier());
      if (dim < 0) continue;
      int alive = 0;
      for (var t : TOWNS.values()) {
        var s = b.settlements.get(t.id);
        if (s != null && s.dim == dim) alive += t.folk.size();
      }
      for (var s : b.settlements.values()) {
        if (s.dim != dim) continue;
        var t = TOWNS.get(s.id);
        double d = l.players().isEmpty() ? Double.MAX_VALUE : distance(l, s);
        if (t == null) {
          if (d <= WAKE) {
            t = new Town(s.id);
            t.woke = now;
            t.layout = new TownLayout(l, s);
            TOWNS.put(s.id, t);
          }
          continue;
        }
        if (d > SLEEP) {
          alive -= t.folk.size();
          t.send();
          TOWNS.remove(s.id);
          continue;
        }
        if (t.next != null && t.next.done()) reread(s, t);
        else if (t.next == null && t.layout.done() && t.layout.partial && t.rereads < 3 && d <= 16 && now - t.woke > 600) {
          t.next = new TownLayout(l, s);
          t.rereads++;
          t.woke = now;
        }
        if (t.layout.done() && (t.rereads > 0 || now - t.woke >= SETTLE_IN)) alive += tend(l, s, t, now, MAX_FOLK - alive);
      }
    }
    TOWNS.values().removeIf(t -> {
      if (b.settlements.containsKey(t.id)) return false;
      t.send();
      return true;
    });
  }

  /** The second reading takes over: everybody keeps its number and takes that number's new place. */
  private static void reread(WorldBrain.Settlement s, Town t) {
    t.layout = t.next;
    t.next = null;
    for (var e : t.folk.entrySet()) {
      int i = e.getKey();
      e.getValue().station = i < t.layout.stations.size() ? t.layout.stations.get(i) : null;
      e.getValue().anchor = anchor(s, t, i);
    }
  }

  /** Is there a player so close to a spot that somebody appearing there would be seen? */
  private static boolean watched(ServerLevel l, BlockPos p) {
    return l.getNearestPlayer(p.getX() + .5, p.getY(), p.getZ() + .5, 20, false) != null;
  }

  /** A free standing place near the spot, or null: the blocks may have changed since the town was read. */
  private static BlockPos place(ServerLevel l, BlockPos at) {
    if (at == null || !l.isLoaded(at)) return null;
    return TownLayout.standable(l, at) ? at : null;
  }

  private static int hash(UUID id, int n, int g) {
    long h = id.getMostSignificantBits() ^ id.getLeastSignificantBits() * 31 ^ n * 0x9E3779B97F4A7C15L ^ g * 0xC2B2AE3D27D4EB4FL;
    h ^= h >>> 29;
    h *= 0xBF58476D1CE4E5B9L;
    return (int) (h ^ h >>> 32);
  }

  /**
   * Brings one town to what it should be. Returns how many townsfolk were added (negative: removed). The first filling is done at
   * once (the player is still arriving); later comers never appear beside a player.
   */
  static int tend(ServerLevel l, WorldBrain.Settlement s, Town t, long now, int room) {
    if (!unticked && !l.areEntitiesLoaded(ChunkPos.containing(new BlockPos(s.x, s.y, s.z)).pack())) return 0;
    var book = book(l.getServer());
    var c = book.census(s.id);
    float fortune = fortune(s);
    float before = c.level;
    float grown = c.last == 0 ? fortune : c.level + Math.max(0, now - c.last) / (float) REFILL;
    c.level = Math.min(fortune, grown);
    c.last = now;
    if (before != c.level) book.setDirty();
    if (t.faction != s.faction) { // the town changed hands: its people go, the new owner's come
      if (t.faction >= 0) t.send();
      t.faction = s.faction;
    }
    t.folk.values().removeIf(Entity::isRemoved);
    t.keepers.values().removeIf(Entity::isRemoved);
    t.guards.removeIf(Entity::isRemoved);
    boolean first = !t.everFilled;
    int posts = 2; // keepers made in one pass

    var reach = s.radius + 16;
    var box = new AABB(s.x - reach, s.y - 16, s.z - reach, s.x + reach, s.y + 80, s.z + reach);
    int residents = 0;
    boolean[] have = new boolean[Denizens.ROLES.length];
    for (var d : l.getEntitiesOfClass(Denizens.Denizen.class, box, Entity::isAlive)) {
      residents++;
      if (d.faction() == s.faction) have[d.role()] = true;
    }

    // the trades nobody is practising
    if (c.level > 0) {
      for (int role : trades(s.tier, s.faction)) {
        int key = 1000 + role;
        if (have[role] || t.keepers.containsKey(role) || missed(c, key, now)) continue;
        if (c.vacancies.stream().anyMatch(v -> v.role == role)) continue; // somebody is coming to that post
        int seed = hash(s.id, key, c.gen.getOrDefault(key, 0));
        int kind = switch (role) {
          case 0 -> TownLayout.TRADE;
          case 1 -> TownLayout.FORGE;
          case 2 -> TownLayout.BREW;
          case 3 -> TownLayout.STUDY;
          default -> TownLayout.SOCIAL;
        };
        var at = place(l, t.layout.pick(kind, seed >>> 4));
        if (at == null || !first && watched(l, at)) continue;
        if (posts-- <= 0 && auto) continue;
        var d = keeper(l, s, t, role, at, seed);
        if (d != null) {
          t.keepers.put(role, d);
          residents++;
        }
      }
      restaff(l, s, t, c, book, now);
    } else
      for (var d : t.keepers.values()) d.discard();

    // the townsfolk
    int want = Math.min(wanted(s.tier, residents, c.level), Math.max(0, room + t.folk.size()));
    int added = 0;
    // who should be standing: by hand the first of the roster; in play the places nearest the players, so the crowd is where they are
    var target = new java.util.LinkedHashSet<Integer>();
    if (!auto)
      for (int i = 0; i < want; i++) target.add(i);
    else if (want > 0) {
      var near = new ArrayList<long[]>();
      for (int i = 0; i < Math.max(want, t.layout.stations.size()); i++) {
        var at = anchor(s, t, i);
        if (at == null) continue;
        var p = l.getNearestPlayer(at.getX(), at.getY(), at.getZ(), SPAWN, false);
        // bands of distance, and inside a band the order of the places, so that a stall fills before the next one starts
        if (p != null) near.add(new long[] {(long) Math.sqrt(p.distanceToSqr(at.getX(), at.getY(), at.getZ())) / 24, i});
      }
      near.sort((x, y) -> x[0] != y[0] ? Long.compare(x[0], y[0]) : Long.compare(x[1], y[1]));
      for (var n : near) {
        if (target.size() >= want) break;
        if (!missed(c, (int) n[1], now)) target.add((int) n[1]);
      }
    }
    for (var it = t.folk.entrySet().iterator(); it.hasNext(); ) {
      var e = it.next();
      var body = e.getValue();
      if (target.contains(e.getKey())) continue;
      boolean far = !close(l, body.anchor, FAR) && !close(l, body.blockPosition(), FAR);
      // out of its turn: leaves when nobody is close enough to see it go
      if (far || !watched(l, body.blockPosition()) && (!auto || !close(l, body.blockPosition(), 40))) {
        body.discard();
        it.remove();
        added--;
      }
    }
    t.queue.clear();
    int queued = 0, open = Math.max(0, room);
    for (int i : target) {
      if (queued >= open || t.folk.size() + queued >= want) break;
      if (t.folk.containsKey(i) || missed(c, i, now)) continue;
      t.queue.add(i);
      queued++;
    }
    if (!auto) // by hand: all at once
      while (!t.queue.isEmpty()) {
        int had = t.folk.size();
        make(l, s, t, t.queue.poll());
        added += t.folk.size() - had;
      }

    guards(l, s, t, c, now, first);
    if (t.queue.isEmpty()) t.everFilled = true;

    // far from every player a body is only a statue
    // (the order runs out by itself, so that nobody is left frozen if the town stops being tended)
    long until = l.getGameTime() + 45;
    for (var f : t.folk.values()) {
      // somebody at its station with nobody close only holds its pose
      boolean still = l.getNearestPlayer(f, f.act() != 0 ? LIVELY : DORMANT) == null;
      f.dormantUntil = still ? until : 0;
      if (still) f.settleIfDue(l);
    }
    for (var d : l.getEntitiesOfClass(Denizens.Denizen.class, box)) d.dormantUntil = l.getNearestPlayer(d, DORMANT) == null ? until : 0;
    return added;
  }

  private static boolean missed(Census c, int key, long now) {
    var at = c.dead.get(key);
    if (at == null) return false;
    if (now - at < REFILL) return true;
    c.dead.remove(key);
    return false;
  }

  static Denizens.Denizen keeper(ServerLevel l, WorldBrain.Settlement s, Town t, int role, BlockPos at, int seed) {
    var d = Denizens.DENIZEN.get().create(l, EntitySpawnReason.STRUCTURE);
    if (d == null) return null;
    var id = UUID.nameUUIDFromBytes((s.id + "|keeper|" + role + "|" + seed).getBytes(java.nio.charset.StandardCharsets.UTF_8));
    if (l.getEntity(id) != null) return null;
    d.setUUID(id);
    d.snapTo(at.getX() + .5, at.getY(), at.getZ() + .5, Math.floorMod(seed, 360), 0);
    d.setup(s.faction, role, role == 4 ? 4 : 1 + Math.floorMod(seed >>> 8, 3));
    d.virtual = true;
    var m = d.mind;
    m.settlement = s.id;
    m.post = at.immutable();
    var bed = t.layout.spots[TownLayout.HOME];
    m.home = bed.isEmpty() ? m.post : bed.get(Math.floorMod(seed >>> 12, bed.size()));
    m.tired = Math.floorMod(seed >>> 16, 40);
    l.addFreshEntity(d);
    return d;
  }

  /** The posts of the structure's residents who died are taken again after a while, when nobody is looking. */
  private static void restaff(ServerLevel l, WorldBrain.Settlement s, Town t, Census c, Populace book, long now) {
    for (var it = c.vacancies.iterator(); it.hasNext(); ) {
      var v = it.next();
      if (now - v.time < REFILL * (s.state() == WorldBrain.SState.THRIVING ? 1 : 2)) continue;
      var at = place(l, v.post);
      if (at == null || watched(l, at)) continue;
      var d = Denizens.spawn(l, at, s.faction, v.role, v.rank);
      if (d == null) continue;
      d.mind.settlement = null; // it takes its post and home on its first step
      it.remove();
      book.setDirty();
      break;
    }
  }

  static TownFolk folk(ServerLevel l, WorldBrain.Settlement s, Town t, int index, int seed, boolean first) {
    var jobs = jobs(s.faction);
    var job = jobs[index % jobs.length];
    var lay = t.layout;
    int workKind = switch (job) {
      case FARMHAND, FORAGER -> TownLayout.FARM;
      case ARTISAN, MINER -> TownLayout.FORGE;
      case CARRIER -> TownLayout.BREW;
      case PORTER -> TownLayout.TRADE;
      case CLERK -> TownLayout.STUDY;
      case REVELLER -> TownLayout.SOCIAL;
      default -> TownLayout.STREET;
    };
    var work = lay.pick(workKind, seed >>> 3);
    var station = index < lay.stations.size() ? lay.stations.get(index) : null;
    if (station != null) {
      // the place decides the work; those who only stand about keep their own
      if (station.act() == TownLayout.WORK_AT)
        job = switch (station.kind()) {
          case TownLayout.FORGE -> index % 2 == 0 ? TownLook.Job.ARTISAN : TownLook.Job.MINER;
          case TownLayout.FARM -> TownLook.Job.FARMHAND;
          case TownLayout.STUDY -> TownLook.Job.CLERK;
          case TownLayout.BREW -> TownLook.Job.CARRIER;
          default -> TownLook.Job.PORTER;
        };
      else if (job == TownLook.Job.SWEEPER || job == TownLook.Job.LAMPLIGHTER) job = TownLook.Job.LABOURER;
      work = station.pos();
    }
    var home = lay.pick(TownLayout.HOME, seed >>> 7);
    var gather = lay.around(seed >>> 11);
    if (work == null) return null;
    var f = TownFolk.TYPE.get().create(l, EntitySpawnReason.STRUCTURE);
    if (f == null) return null;
    int face = Math.floorMod(seed, TownLook.FACES);
    // a traveller is a guest: of another house of the same blood
    int faction = s.faction;
    if (job == TownLook.Job.TRAVELLER) {
      var kin = new ArrayList<Integer>();
      for (int k = 0; k < Denizens.FACTIONS.length; k++)
        if (k != faction && Denizens.FACTIONS[k].clan() == Denizens.FACTIONS[faction].clan()) kin.add(k);
      if (!kin.isEmpty()) faction = kin.get(Math.floorMod(seed >>> 5, kin.size()));
    }
    f.setup(faction, job, face);
    f.settlement = s.id;
    f.index = index;
    f.anchor = anchor(s, t, index);
    f.home = home;
    f.work = work;
    f.station = station;
    f.gather = gather;
    f.slot = slotOf(f, l, s);
    // it starts where its day has it
    var want = spot(f, f.slot);
    // a station was checked when the town was read, and a seat is no place to "stand"
    var at = station != null && station.pos().equals(want) && l.isLoaded(want) ? want : place(l, want);
    if (at == null) at = place(l, work);
    if (at == null) at = place(l, lay.pick(TownLayout.STREET, seed >>> 13));
    if (at == null || !first && watched(l, at)) return null;
    f.snapTo(at.getX() + .5, at.getY(), at.getZ() + .5, Math.floorMod(seed, 360), 0);
    f.target = at;
    l.addFreshEntity(f);
    if (station != null && at.equals(station.pos())) f.settle();
    return f;
  }

  // ------------------------------------------------------------------ the day of a townsperson

  /** The hours of a townsperson: the schedule of its pact (NpcBrain), most of the vampires keeping the night. */
  static NpcBrain.Slot slotOf(TownFolk f, ServerLevel l, WorldBrain.Settlement s) {
    int seed = f.seed() * 31 + f.index;
    // three in four of a vampire town keep the night, one in four serves by day
    int rank = f.bloc() == 0 && f.index % 2 == 0 ? 3 : 1;
    var slot = NpcBrain.scheduled(new NpcBrain.In(f.bloc(), 0, rank, NpcBrain.clock(l), NpcBrain.moon(l), seed, 0, 0, 0, false));
    if (s != null && NpcBrain.hearing(s, f.getX(), f.getZ(), l.getGameTime(), false) >= 2) return NpcBrain.Slot.SHELTER;
    // the regulars drink through half of the working hours; the lamplighters are out when the others turn in
    if (slot == NpcBrain.Slot.WORK && f.job() == TownLook.Job.REVELLER && (l.getGameTime() / 2400 + f.index) % 2 == 0) slot = NpcBrain.Slot.GATHER;
    if (slot == NpcBrain.Slot.HOME && f.job() == TownLook.Job.LAMPLIGHTER) slot = NpcBrain.Slot.WATCH;
    if ((slot == NpcBrain.Slot.HOME || slot == NpcBrain.Slot.REST && f.bloc() != 0) && late(f)) slot = NpcBrain.Slot.GATHER;
    return slot;
  }

  /** Some stay out when the others turn in: the watch at the taverns and the late stalls. */
  private static boolean late(TownFolk f) {
    return f.station != null && f.index % 3 == 0;
  }

  private static BlockPos spot(TownFolk f, NpcBrain.Slot slot) {
    return switch (slot) {
      case GATHER, MUSTER -> f.station != null ? f.station.pos() : f.gather;
      case HOME, REST, SHELTER -> f.home;
      default -> f.work;
    };
  }

  /** Called by the body every two seconds. Cheap: it only chooses where to be, and now and then drifts a few steps. */
  static void routine(TownFolk f, ServerLevel l) {
    if (f.settlement == null) return;
    var s = WorldBrain.get(l).settlements.get(f.settlement);
    var t = TOWNS.get(f.settlement);
    f.slot = slotOf(f, l, s);
    var want = spot(f, f.slot);
    if (want == null) return;
    if (f.dormant() && (f.station == null || !want.equals(f.station.pos()))) {
      // nobody near enough to see it walk: it goes home, or back to its place, at once
      f.rise();
      f.target = want;
      if (l.getNearestPlayer(f, 32) == null && place(l, want) != null && !watched(l, want)) f.snapTo(want.getX() + .5, want.getY(), want.getZ() + .5, f.getYRot(), 0);
      return;
    }
    if (f.dormant()) {
      f.target = want;
      if (f.distanceToSqr(want.getX() + .5, want.getY(), want.getZ() + .5) < 2 || !watched(l, want) && l.getNearestPlayer(f, 32) == null) f.settle();
      return;
    }
    if (f.station != null && want.equals(f.station.pos())) {
      // out of everybody's sight there is no need to walk the length of the town: it is simply there
      if (f.distanceToSqr(want.getX() + .5, want.getY(), want.getZ() + .5) >= 2 && !watched(l, want) && !watched(l, f.blockPosition())) {
        f.target = want;
        f.settle();
        return;
      }
      if (f.target != null && f.target.equals(want) && f.distanceToSqr(want.getX() + .5, want.getY(), want.getZ() + .5) < 2) {
        f.settle();
        return;
      }
      if (!want.equals(f.target)) f.rise();
      f.target = want;
      if (f.failuresHigh() && l.getNearestPlayer(f, 32) == null && place(l, want) != null && !watched(l, want)) f.settle();
      return;
    }
    f.rise();
    boolean walker = f.job() == TownLook.Job.PORTER || f.job() == TownLook.Job.SWEEPER || f.job() == TownLook.Job.LAMPLIGHTER || f.job() == TownLook.Job.TRAVELLER;
    boolean settled = f.slot == NpcBrain.Slot.HOME || f.slot == NpcBrain.Slot.REST || f.slot == NpcBrain.Slot.SHELTER;
    if (!settled && t != null && t.layout != null && f.getRandom().nextInt(walker && f.slot == NpcBrain.Slot.WORK ? 4 : 14) == 0) {
      // a short round: a neighbouring stretch of street, or back
      var other = t.layout.pick(TownLayout.STREET, f.getRandom().nextInt(1 << 20));
      if (other != null && other.distSqr(want) < 24 * 24) {
        f.target = other;
        return;
      }
    }
    // keep a round that is under way
    if (!settled && f.target != null && f.target.distSqr(want) < 24 * 24 && f.getNavigation().isInProgress()) return;
    f.target = want;
    // no way there and nobody to see: it is simply there
    if (f.failuresHigh() && l.getNearestPlayer(f, 32) == null) {
      var at = place(l, want);
      if (at != null && !watched(l, at)) f.snapTo(at.getX() + .5, at.getY(), at.getZ() + .5, f.getYRot(), 0);
    }
  }

  // ------------------------------------------------------------------ guards

  private static void guards(ServerLevel l, WorldBrain.Settlement s, Town t, Census c, long now, boolean first) {
    int clan = Territory.garrisonClan(l, new BlockPos(s.x, s.y, s.z), Denizens.FACTIONS[s.faction].clan());
    if (l.getDifficulty() == Difficulty.PEACEFUL || clan == 0 || c.level <= 0) {
      for (var g : t.guards) g.discard();
      return;
    }
    if (now - c.guardLost < GUARD_REFILL && c.guardLost > 0) return;
    var box = new AABB(s.x - s.radius - 8, s.y - 16, s.z - s.radius - 8, s.x + s.radius + 8, s.y + 80, s.z + s.radius + 8);
    int have = l.getEntitiesOfClass(Raider.class, box, r -> r.isAlive() && Clans.faction(r) == clan && NpcBrain.isGuard(r)).size();
    have = Math.max(have, t.guards.size()); // ours count even where the entities around them are not loaded yet
    int want = Math.round(GUARDS[s.tier] * c.level);
    int budget = auto ? 2 : want;
    for (int i = 0; have < want && budget > 0 && i < want * 3; i++) {
      var gates = t.layout.gates;
      int n = t.guards.size();
      var at = n < gates.size() * 2 ? beside(l, gates.get(n / 2), n % 2) : null;
      if (at == null) at = place(l, t.layout.pick(TownLayout.STREET, hash(s.id, 5000 + i, n / 2)));
      if (at != null && n % 2 == 1 && n >= gates.size() * 2) at = beside(l, at, 1);
      if (at == null || !first && watched(l, at)) continue;
      // nobody is posted on top of a player
      if (l.getNearestPlayer(at.getX(), at.getY(), at.getZ(), 10, false) != null) continue;
      var g = Clans.spawn(l, at, clan, t.guards.size() % 3);
      if (g == null) break;
      g.getPersistentData().putInt(GUARD_TAG, 1);
      NpcBrain.guard(g, at, clan);
      t.guards.add(g);
      have++;
      budget--;
    }
  }

  /** The spot itself ({@code side} 0) or a free one next to it, so that guards walk and stand in pairs. */
  private static BlockPos beside(ServerLevel l, BlockPos p, int side) {
    if (side == 0) return place(l, p);
    for (var d : net.minecraft.core.Direction.Plane.HORIZONTAL) {
      var q = place(l, p.relative(d));
      if (q != null) return q;
    }
    return place(l, p);
  }

  /** Somebody was carried off (a raid's prisoners): missed like the dead, nobody steps into their place at once. */
  static void taken(ServerLevel l, Entity e) {
    if (e instanceof TownFolk f && f.settlement != null) lose(l, f.settlement, f.index, l.getGameTime());
    else if (e instanceof Denizens.Denizen d && d.virtual && d.mind.settlement != null) lose(l, d.mind.settlement, 1000 + d.role(), l.getGameTime());
  }

  // ------------------------------------------------------------------ deaths

  static void onDeath(LivingDeathEvent e) {
    if (!(e.getEntity().level() instanceof ServerLevel l)) return;
    fell(l, e.getEntity(), e.getSource().getEntity(), l.getGameTime());
  }

  /** Writes down who was lost, so that nobody takes their place at once. */
  static void fell(ServerLevel l, LivingEntity dead, Entity killer, long now) {
    if (dead instanceof TownFolk f && f.settlement != null) {
      lose(l, f.settlement, f.index, now);
      if (killer instanceof ServerPlayer p && Config.brain()) Ladder.killedFolk(l, p, f, now);
    } else if (dead instanceof Denizens.Denizen d && d.mind.settlement != null) {
      if (d.virtual) lose(l, d.mind.settlement, 1000 + d.role(), now);
      else if (d.mind.post != null && WorldBrain.get(l).settlements.containsKey(d.mind.settlement)) {
        var book = book(l.getServer());
        var c = book.census(d.mind.settlement);
        if (c.vacancies.size() < MAX_VACANCIES) c.vacancies.add(new Vacancy(d.faction(), d.role(), d.rank(), d.mind.post, now));
        book.setDirty();
      }
    } else if (dead instanceof Raider r && NpcBrain.isGuard(r)) {
      var id = NpcBrain.guardSettlement(r);
      if (id == null) return;
      var book = book(l.getServer());
      book.census(id).guardLost = now;
      book.setDirty();
    }
  }

  private static void lose(ServerLevel l, UUID settlement, int key, long now) {
    var book = book(l.getServer());
    var c = book.census(settlement);
    c.dead.put(key, now);
    c.gen.merge(key, 1, Integer::sum);
    book.setDirty();
  }

  static void onHurt(LivingDamageEvent.Post e) {
    if (e.getEntity() instanceof TownFolk f) {
      f.dormantUntil = 0;
      f.rise();
    }
    if (e.getEntity() instanceof TownFolk f && f.isAlive() && f.level() instanceof ServerLevel l && e.getSource().getEntity() instanceof ServerPlayer p && Config.brain())
      Ladder.assaultFolk(l, p, f, l.getGameTime());
  }

  /** A guard of a sleeping town that went to disk with its chunk does not come back: the town makes its own again. */
  static void onJoin(EntityJoinLevelEvent e) {
    if (e.getLevel().isClientSide() || !e.loadedFromDisk() || !(e.getEntity() instanceof Mob m)) return;
    if (m.getPersistentData().getIntOr(GUARD_TAG, 0) == 1) e.setCanceled(true);
  }

  /** Townsfolk awake now. */
  static int folkAwake() {
    int n = 0;
    for (var t : TOWNS.values()) n += t.folk.size();
    return n;
  }

  static int keepersAwake() {
    int n = 0;
    for (var t : TOWNS.values()) n += t.keepers.size();
    return n;
  }
}
