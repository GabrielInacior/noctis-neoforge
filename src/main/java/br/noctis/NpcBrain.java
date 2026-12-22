package br.noctis;

import static br.noctis.Noctis.get;

import com.mojang.serialization.Codec;
import com.mojang.serialization.codecs.RecordCodecBuilder;
import java.util.ArrayList;
import java.util.Comparator;
import java.util.EnumSet;
import java.util.HashMap;
import java.util.HashSet;
import java.util.List;
import java.util.Map;
import java.util.Optional;
import java.util.Set;
import java.util.UUID;
import net.minecraft.core.BlockPos;
import net.minecraft.core.UUIDUtil;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.tags.BlockTags;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.ai.goal.Goal;
import net.minecraft.world.entity.ai.goal.target.NearestAttackableTargetGoal;
import net.minecraft.world.entity.ai.village.poi.PoiManager;
import net.minecraft.world.entity.ai.village.poi.PoiRecord;
import net.minecraft.world.entity.ai.village.poi.PoiTypes;
import net.minecraft.world.entity.monster.Monster;
import net.minecraft.world.entity.raid.Raider;
import net.minecraft.world.level.block.DoorBlock;
import net.neoforged.neoforge.common.NeoForge;
import net.neoforged.neoforge.event.entity.EntityJoinLevelEvent;
import net.neoforged.neoforge.event.entity.EntityLeaveLevelEvent;
import net.neoforged.neoforge.event.server.ServerStoppedEvent;
import net.neoforged.neoforge.event.tick.ServerTickEvent;

/**
 * The NPC brain (docs/FACTION_AI.md 4.4, build step 2): what the bodies do with the world brain's settlements.
 *
 * <p>A resident ({@link Denizens.Denizen}) is given a settlement, a post (where the structure put it), and a home (a bed
 * found through the point-of-interest index, a coffin for vampires, or the post itself). Once a second, staggered by
 * entity id, it runs one utility step: a schedule by pact, time of day and moon scores against safety (fear and the
 * settlement alert), rest, and duty, and the winner becomes its {@link Slot}. The vanilla navigation then walks it
 * there through cheap goals that only read what the step decided (no path is computed more often than every two
 * seconds, and none for a resident that is already where it should be). Guards are the clan Raiders spawned at war
 * posts; they hold the post, patrol it and answer alarms.
 *
 * <p>Settlements carry one shared alert state (see {@link WorldBrain.Settlement}). Anyone may {@link #raise} it; sound
 * and distance decide who hears it and when ({@link #hearing}); it decays by itself. Everything here is server-thread
 * only. The pure functions ({@link #decide}, {@link #hearing}, {@link #phaseOf}) take every input as a parameter so the
 * tests can pin a game time.
 */
final class NpcBrain {
  private NpcBrain() {}

  /** Ticks between two utility steps of one resident. */
  static final int THINK = 20;
  static final int MEMORY = 8;
  /** How long a resident remembers a deed. */
  static final long MEMORY_LIFE = 168000;
  /** Two memories of the same kind about the same player within this many ticks merge. */
  static final long MERGE = 600;

  /** What a resident is doing right now. */
  enum Slot {
    WORK(T.n("Working")),
    WATCH(T.n("On watch")),
    GATHER(T.n("Gathering")),
    HOME(T.n("At home")),
    REST(T.n("Resting")),
    SHELTER(T.n("Sheltering")),
    MUSTER(T.n("Mustering"));
    final String label;

    Slot(String label) {
      this.label = label;
    }
  }

  /** Why a settlement is on alert. The order is the priority: a later kind replaces an earlier one while an alarm lasts. */
  enum Alarm {
    PACK(T.n("Pack call")),
    MONSTER(T.n("Monster")),
    BEAST(T.n("Beast")),
    CRIME(T.n("Crime")),
    RAID(T.n("Raid"));
    final String label;

    Alarm(String label) {
      this.label = label;
    }

    static Alarm of(int i) {
      return i >= 0 && i < values().length ? values()[i] : null;
    }
  }

  /** What a resident remembers seeing a player do. */
  enum Mem {
    MET,
    TRADED,
    HARMED,
    CRIME,
    FORM,
    FEEDING;

    static Mem of(String s) {
      for (var m : values()) if (m.name().equals(s)) return m;
      return MET;
    }

    /** How the deed colours an opinion of the player. */
    int weight() {
      return switch (this) {
        case MET -> 1;
        case TRADED -> 5;
        case HARMED -> -20;
        case CRIME -> -25;
        case FORM -> -15;
        case FEEDING -> -30;
      };
    }
  }

  // ------------------------------------------------------------------ alarm tuning by bloc (0 vampire courts, 1 moon packs, 2 hunter federation)

  /** Hearing range in blocks, how fast the alarm travels (blocks per tick), and how long it lasts. A bell carries far and slowly, a howl farther and quicker, a whisper network short and nearly at once. */
  static final int[] RANGE = {64, 96, 96};
  static final double[] SPEED = {4.0, 2.5, 1.5};
  static final int[] DURATION = {1200, 1500, 1800};
  /** Inside this distance a civilian hears the alarm at full strength; farther away it is only uneasy. */
  static final int NEAR = 40;
  /** An alarm with less than this left counts as only wary: the all-clear is coming. */
  static final int DECAY = 400;
  /** A werewolf alarm is also heard, as a pack call, by settlements of the same bloc this close (blocks). */
  static final int PACK_RANGE = 192;

  // ------------------------------------------------------------------ memory and the mind

  record Memory(Mem kind, UUID who, long time, int severity) {}

  static final Codec<Memory> MEMORY_CODEC =
      RecordCodecBuilder.create(
          i ->
              i.group(
                      Codec.STRING.xmap(Mem::of, Mem::name).fieldOf("k").forGetter(Memory::kind),
                      UUIDUtil.CODEC.fieldOf("w").forGetter(Memory::who),
                      Codec.LONG.fieldOf("t").forGetter(Memory::time),
                      Codec.INT.fieldOf("s").forGetter(Memory::severity))
                  .apply(i, Memory::new));

  /** Everything a resident keeps between steps. Saved with the entity (codec below); the fields marked runtime are not. */
  static final class Mind {
    UUID settlement;
    BlockPos home, post;
    /** 0 the post stands in for a home, 1 a bed, 2 a coffin. */
    int homeKind;
    int tired, fear;
    final List<Memory> memory = new ArrayList<>();
    // runtime
    Slot slot = Slot.WORK;
    BlockPos target;
    long pathAt, greetAt;
    int alert, alertKind = -1;
    boolean closed;

    Mind() {}

    Mind(Optional<UUID> settlement, Optional<BlockPos> home, Optional<BlockPos> post, int homeKind, int tired, int fear, List<Memory> memory) {
      this.settlement = settlement.orElse(null);
      this.home = home.orElse(null);
      this.post = post.orElse(null);
      this.homeKind = Math.clamp(homeKind, 0, 2);
      this.tired = Math.clamp(tired, 0, 100);
      this.fear = Math.clamp(fear, 0, 100);
      for (var m : memory) if (this.memory.size() < MEMORY) this.memory.add(m);
    }

    /** Records a deed. The same kind about the same player within {@link #MERGE} ticks becomes one entry with the summed severity. Returns true when it is new. */
    boolean remember(Mem kind, UUID who, long now, int severity) {
      for (int i = memory.size() - 1; i >= 0; i--) {
        var m = memory.get(i);
        if (m.kind == kind && m.who.equals(who) && now - m.time <= MERGE) {
          memory.set(i, new Memory(kind, who, now, Math.min(100, m.severity + severity)));
          return false;
        }
      }
      if (memory.size() >= MEMORY) memory.remove(0);
      memory.add(new Memory(kind, who, now, Math.clamp(severity, 1, 100)));
      return true;
    }

    /** Forgets what is older than {@link #MEMORY_LIFE}. */
    void forget(long now) {
      memory.removeIf(m -> now - m.time > MEMORY_LIFE);
    }

    /** The worst thing remembered about this player, or null. */
    Memory worst(UUID who) {
      Memory best = null;
      for (var m : memory) if (m.who.equals(who) && m.kind.weight() < 0 && (best == null || m.kind.weight() < best.kind.weight())) best = m;
      return best;
    }

    boolean saw(UUID who, Mem kind) {
      for (var m : memory) if (m.who.equals(who) && m.kind == kind) return true;
      return false;
    }

    /** Personal opinion of a player: the sum of what they remember, clamped to -100..100. */
    int opinion(UUID who) {
      int sum = 0;
      for (var m : memory) if (m.who.equals(who)) sum += m.kind.weight();
      return Math.clamp(sum, -100, 100);
    }
  }

  static final Codec<Mind> MIND_CODEC =
      RecordCodecBuilder.create(
          i ->
              i.group(
                      UUIDUtil.CODEC.optionalFieldOf("site").forGetter(m -> Optional.ofNullable(m.settlement)),
                      BlockPos.CODEC.optionalFieldOf("home").forGetter(m -> Optional.ofNullable(m.home)),
                      BlockPos.CODEC.optionalFieldOf("post").forGetter(m -> Optional.ofNullable(m.post)),
                      Codec.INT.fieldOf("kind").forGetter(m -> m.homeKind),
                      Codec.INT.fieldOf("tired").forGetter(m -> m.tired),
                      Codec.INT.fieldOf("fear").forGetter(m -> m.fear),
                      MEMORY_CODEC.listOf().fieldOf("mem").forGetter(m -> m.memory))
                  .apply(i, Mind::new));

  // ------------------------------------------------------------------ registry of the bodies of each settlement

  /** The bodies that belong to one settlement. Rebuilt from entity join and leave events; never saved. */
  static final class Group {
    final List<Denizens.Denizen> folk = new ArrayList<>();
    final List<Raider> guards = new ArrayList<>();
    final Set<BlockPos> beds = new HashSet<>();
    BlockPos square;
    boolean dirty;
  }

  static final Map<UUID, Group> GROUPS = new HashMap<>();

  static Group group(UUID settlement) {
    return GROUPS.get(settlement);
  }

  static int residents() {
    int n = 0;
    for (var g : GROUPS.values()) n += g.folk.size();
    return n;
  }

  static int guards() {
    int n = 0;
    for (var g : GROUPS.values()) n += g.guards.size();
    return n;
  }

  /** Where the folk of a settlement gather: the post nearest the centre of all their posts (a spot somebody already stands on). */
  static BlockPos square(Group g) {
    if (g.square != null && !g.dirty) return g.square;
    g.dirty = false;
    long sx = 0, sz = 0;
    int n = 0;
    for (var d : g.folk) {
      if (d.mind.post == null) continue;
      sx += d.mind.post.getX();
      sz += d.mind.post.getZ();
      n++;
    }
    if (n == 0) return g.square = null;
    double cx = (double) sx / n, cz = (double) sz / n;
    BlockPos best = null;
    double bd = Double.MAX_VALUE;
    for (var d : g.folk) {
      var p = d.mind.post;
      if (p == null) continue;
      double dd = (p.getX() - cx) * (p.getX() - cx) + (p.getZ() - cz) * (p.getZ() - cz);
      if (dd < bd) {
        bd = dd;
        best = p;
      }
    }
    return g.square = best;
  }

  static void register(Denizens.Denizen d) {
    var m = d.mind;
    if (m.settlement == null) return;
    var g = GROUPS.computeIfAbsent(m.settlement, k -> new Group());
    if (!g.folk.contains(d)) {
      g.folk.add(d);
      g.dirty = true;
    }
    if (m.homeKind == 1 && m.home != null) g.beds.add(m.home);
  }

  static void unregister(Denizens.Denizen d) {
    var m = d.mind;
    if (m.settlement == null) return;
    var g = GROUPS.get(m.settlement);
    if (g == null) return;
    g.folk.remove(d);
    g.dirty = true;
    if (m.homeKind == 1 && m.home != null) g.beds.remove(m.home);
    if (g.folk.isEmpty() && g.guards.isEmpty()) GROUPS.remove(m.settlement);
  }

  static void registerGuard(Raider r) {
    var id = guardSettlement(r);
    if (id == null) return;
    var g = GROUPS.computeIfAbsent(id, k -> new Group());
    if (!g.guards.contains(r)) g.guards.add(r);
  }

  static void unregisterGuard(Raider r) {
    var id = guardSettlement(r);
    if (id == null) return;
    var g = GROUPS.get(id);
    if (g == null) return;
    g.guards.remove(r);
    if (g.folk.isEmpty() && g.guards.isEmpty()) GROUPS.remove(id);
  }

  // ------------------------------------------------------------------ time

  /** Phases of the day: 0 morning, 1 afternoon, 2 dusk, 3 night, 4 dawn. */
  static int phaseOf(long clock) {
    long t = Math.floorMod(clock, 24000L);
    return t < 6000 ? 0 : t < 12000 ? 1 : t < 13500 ? 2 : t < 22500 ? 3 : 4;
  }

  /** The time of day this level runs by. A level with a fixed time (Gehena, the Nether) lives in a night that never ends but still turns, so shifts change. */
  static long clock(ServerLevel l) {
    if (l.dimensionType().hasFixedTime()) return 14000 + Math.floorMod(l.getGameTime(), 8000L);
    return Math.floorMod(l.getDefaultClockTime(), 24000L);
  }

  /** Is it night for the people of this level: after the dusk bell until just before dawn, and always where time stands still. */
  static boolean night(ServerLevel l) {
    if (l.dimensionType().hasFixedTime()) return true;
    long t = Math.floorMod(l.getDefaultClockTime(), 24000L);
    return t >= 12500 && t < 23000;
  }

  /** The moon of the night in this level: 0 is the full moon, -1 when the level has no moon cycle. */
  static int moon(ServerLevel l) {
    if (l.dimensionType().hasFixedTime()) return -1;
    return (int) Math.floorMod(l.getDefaultClockTime() / 24000, 8L);
  }

  // ------------------------------------------------------------------ the utility step (pure)

  /** Everything the choice of a slot depends on. */
  record In(int bloc, int role, int rank, long clock, int moon, int seed, int tired, int fear, int alert, boolean resting) {}

  /** A vampire kept to the night: nobles and the high ranks. The thralls and the sworn work the day shift. */
  static boolean nocturnal(In in) {
    return in.bloc == 0 && (in.role == 4 || in.rank >= 3);
  }

  /** What the day asks of this resident, before danger and weariness. */
  static Slot scheduled(In in) {
    long t = Math.floorMod(in.clock, 24000L);
    int phase = phaseOf(t);
    boolean full = in.moon == 0 && (phase >= 2);
    switch (in.bloc) {
      case 0 -> { // vampires: the court wakes at dusk and sleeps shuttered by day; servants keep the day and rest after midnight
        if (nocturnal(in)) {
          if (t < 12000) return Slot.REST;
          if (t < 13500) return Slot.WORK;
          if (t < 18500) return in.role == 4 || in.seed % 2 == 0 ? Slot.GATHER : Slot.WORK;
          if (t < 22500) return Slot.WORK;
          return Slot.HOME;
        }
        if (t < 12000) return Slot.WORK;
        if (t < 13500) return Slot.GATHER;
        if (t < 19000) return Slot.WORK;
        return Slot.HOME;
      }
      case 1 -> { // werewolves: the day is for labour, the pack gathers at the den at dusk and the full moon is a moot all night
        if (full) return t >= 22500 ? Slot.HOME : Slot.GATHER;
        if (t < 12000 || t >= 22500) return Slot.WORK;
        if (t < 19500) return Slot.GATHER;
        return Slot.HOME;
      }
      default -> { // hunters: drill by day, prayer at dusk, a watch in two shifts by night; civilians bar the doors at the full moon
        if (full && in.role < 4) return Slot.SHELTER;
        if (t < 12000 || t >= 22500) return Slot.WORK;
        if (t < 13500) return Slot.GATHER;
        if (in.role == 4) return Slot.WATCH; // the captain keeps the whole night
        boolean first = t < 18000, mine = in.seed % 2 == 0;
        return first == mine ? Slot.WATCH : Slot.HOME;
      }
    }
  }

  /**
   * One utility step: the schedule scores 60, rest scores its weariness (85 at full), safety scores the larger of fear and
   * the alert it hears (90 for an alarm, 45 for unease). The best wins; a tie goes to the schedule. A civilian runs for
   * shelter; a wolf mustered by a howl goes to the den instead; the captain of a hunter garrison takes the post.
   */
  static Slot decide(In in) {
    Slot sched = scheduled(in);
    int safety = Math.max(in.fear, in.alert >= 2 ? 90 : in.alert == 1 ? 45 : 0);
    int rest = in.tired >= 100 || in.resting && in.tired > 60 ? 85 : 0; // a nap starts at full weariness and lasts until it is mostly gone
    Slot danger = in.bloc == 1 ? Slot.MUSTER : in.bloc == 2 && in.role == 4 ? Slot.WATCH : Slot.SHELTER;
    Slot best = sched;
    int score = sched == Slot.REST ? 70 : 60;
    if (rest > score) {
      best = Slot.REST;
      score = rest;
    }
    if (safety > score) best = danger;
    return best;
  }

  // ------------------------------------------------------------------ the alert (shared state of a settlement)

  /**
   * How strongly a body at (x, z) feels the settlement's alert right now: 0 nothing, 1 uneasy, 2 alarmed. The alarm
   * travels at the speed of its kind, so a far resident hears it later; beyond the range it is not heard; inside
   * {@link #NEAR} it is full strength; with less than {@link #DECAY} left it fades to uneasy. Trained bodies (guards)
   * hear half again as far and always at full strength.
   */
  static int hearing(WorldBrain.Settlement s, double x, double z, long now, boolean trained) {
    if (s == null || s.alertKind < 0 || now >= s.alertUntil) return 0;
    int bloc = WorldBrain.bloc(s.faction);
    double dx = x - s.alertX, dz = z - s.alertZ, dist = Math.sqrt(dx * dx + dz * dz);
    if (dist > RANGE[bloc] * (trained ? 1.5 : 1.0)) return 0;
    if (now < s.alertSince + (long) (dist / SPEED[bloc])) return 0;
    int level = trained || dist <= NEAR ? 2 : 1;
    if (s.alertKind == Alarm.PACK.ordinal() && !trained) level = 1;
    if (s.alertUntil - now < DECAY) level = Math.min(level, 1);
    return level;
  }

  /** Lets the alert lapse once its time is up. Returns true when the settlement is calm. */
  static boolean calm(WorldBrain.Settlement s, long now) {
    if (s.alertKind >= 0 && now >= s.alertUntil) {
      s.alertKind = -1;
      s.alertWho = null;
      s.rallied = false;
    }
    return s.alertKind < 0;
  }

  /**
   * Raises the alert of a settlement at a place. A calm settlement starts a new alarm (sound, particles, a line for
   * players nearby, and for a werewolf pack a call to the neighbouring packs); an alarm already ringing is refreshed,
   * replaced when the new kind outranks it, and keeps the earlier start. Returns true when a new alarm began.
   */
  static boolean raise(ServerLevel l, WorldBrain.Settlement s, Alarm kind, BlockPos at, UUID who, long now) {
    int bloc = WorldBrain.bloc(s.faction);
    boolean fresh = calm(s, now);
    if (fresh) {
      s.alertSince = now;
      s.alertKind = kind.ordinal();
      s.alertX = at.getX();
      s.alertY = at.getY();
      s.alertZ = at.getZ();
      s.alertWho = who;
      s.rallied = false;
    } else if (kind.ordinal() > s.alertKind) {
      s.alertKind = kind.ordinal();
      s.alertX = at.getX();
      s.alertY = at.getY();
      s.alertZ = at.getZ();
      if (who != null) s.alertWho = who;
    } else if (who != null && s.alertWho == null) s.alertWho = who;
    s.alertUntil = Math.max(s.alertUntil, now + DURATION[bloc]);
    if (!fresh) return false;
    statAlarms++;
    signal(l, s, kind, at, bloc);
    if (bloc == 1 && kind != Alarm.PACK) packCall(l, s, at, now);
    return true;
  }

  /** The sound of an alarm is the voice of the pact: a bell, a howl, or a whisper of wings. */
  private static void signal(ServerLevel l, WorldBrain.Settlement s, Alarm kind, BlockPos at, int bloc) {
    switch (bloc) {
      case 0 -> {
        l.playSound(null, at, SoundEvents.BAT_TAKEOFF, SoundSource.NEUTRAL, 1.5f, .6f);
        l.sendParticles(ParticleTypes.SMOKE, at.getX() + .5, at.getY() + 1.5, at.getZ() + .5, 12, .6, .6, .6, .01);
      }
      case 1 -> l.playSound(null, at, Sounds.get("art.howl"), SoundSource.NEUTRAL, 4f, 1f);
      default -> l.playSound(null, at, SoundEvents.BELL_BLOCK, SoundSource.NEUTRAL, 4f, .9f);
    }
    for (var p : l.players())
      if (p.distanceToSqr(at.getX(), at.getY(), at.getZ()) < 96 * 96)
        Noctis.say(
            p,
            switch (bloc) {
              case 0 -> T.tr("§7Whispers run through %s. Doors are being barred.", PlaceNames.in("por", s.id, s.site));
              case 1 -> T.tr("§7A howl rolls over %s. The pack is rising.", PlaceNames.in("art", s.id, s.site));
              default -> T.tr("§6The bell of %s tolls. Sentries are mustering.", PlaceNames.in("de", s.id, s.site));
            });
  }

  /** A howl is answered: every settlement of the same bloc inside {@link #PACK_RANGE} that is calm gets a short pack call, its guards march to the origin. */
  private static void packCall(ServerLevel l, WorldBrain.Settlement origin, BlockPos at, long now) {
    var b = WorldBrain.get(l);
    int bloc = WorldBrain.bloc(origin.faction);
    for (var t : b.settlements.values()) {
      if (t == origin || t.dim != origin.dim || WorldBrain.bloc(t.faction) != bloc || !calm(t, now)) continue;
      double dx = t.x - origin.x, dz = t.z - origin.z;
      if (dx * dx + dz * dz > (double) PACK_RANGE * PACK_RANGE) continue;
      t.alertSince = now + (long) (Math.sqrt(dx * dx + dz * dz) / SPEED[bloc]);
      t.alertUntil = t.alertSince + DURATION[bloc] / 2;
      t.alertKind = Alarm.PACK.ordinal();
      t.alertX = t.x;
      t.alertY = t.y;
      t.alertZ = t.z;
      t.rallyX = at.getX();
      t.rallyZ = at.getZ();
      t.alertWho = null;
      t.rallied = true;
      statPackCalls++;
    }
  }

  // ------------------------------------------------------------------ cost counters

  /** Residents stepped, nanoseconds spent in utility steps, the longest single step, server ticks seen, alarms raised, pack calls. Reset with {@link #resetStats}. */
  static long statThinks, statNanos, statMaxNanos, statTicks, statAlarms, statPackCalls;

  static void resetStats() {
    statThinks = statNanos = statMaxNanos = statTicks = statAlarms = statPackCalls = 0;
  }

  /** Average cost per server tick, in milliseconds. */
  static double averageMs() {
    return statTicks == 0 ? 0 : statNanos / 1e6 / statTicks;
  }

  // ------------------------------------------------------------------ events

  static void init() {
    var bus = NeoForge.EVENT_BUS;
    bus.addListener(NpcBrain::onJoin);
    bus.addListener(NpcBrain::onLeave);
    bus.addListener((ServerTickEvent.Post e) -> statTicks++);
    bus.addListener(
        (ServerStoppedEvent e) -> {
          GROUPS.clear();
          Ladder.clear();
        });
  }

  static void onJoin(EntityJoinLevelEvent e) {
    if (e.getLevel().isClientSide()) return;
    var ent = e.getEntity();
    if (ent instanceof Denizens.Denizen d) register(d);
    else if (ent instanceof Raider r && isGuard(r)) armGuard(r);
  }

  static void onLeave(EntityLeaveLevelEvent e) {
    if (e.getLevel().isClientSide()) return;
    var ent = e.getEntity();
    if (ent instanceof Denizens.Denizen d) unregister(d);
    else if (ent instanceof Raider r && isGuard(r)) unregisterGuard(r);
  }

  // ------------------------------------------------------------------ assigning a home

  /**
   * Gives a resident its settlement, post and home. The post is where it stands now (the structure put it there). The
   * settlement is the faction site it stands in or beside; a resident of nowhere stays a wanderer and keeps looking
   * once a minute. The home is the nearest bed not yet taken (a coffin for a vampire without one), else the post.
   */
  static void assign(Denizens.Denizen d, ServerLevel l, long now) {
    var m = d.mind;
    m.post = d.blockPosition();
    if (m.tired == 0) m.tired = Math.floorMod(d.getUUID().hashCode(), 40);
    link(d, l);
    var g = m.settlement == null ? null : GROUPS.computeIfAbsent(m.settlement, k -> new Group());
    if (g != null && !g.folk.contains(d)) {
      g.folk.add(d);
      g.dirty = true;
    }
    findHome(d, l, g);
    if (g != null && m.homeKind == 1) g.beds.add(m.home);
  }

  /** Finds the settlement of a resident: the one of its own faction it stands in, else any it stands in. */
  static void link(Denizens.Denizen d, ServerLevel l) {
    var b = WorldBrain.get(l);
    var id = l.dimension().identifier();
    var s = b.within(id, d.getBlockX(), d.getBlockZ(), 24, d.faction());
    if (s == null) s = b.within(id, d.getBlockX(), d.getBlockZ(), 8, -1);
    if (s != null) d.mind.settlement = s.id;
  }

  static void findHome(Denizens.Denizen d, ServerLevel l, Group g) {
    var m = d.mind;
    m.home = m.post;
    m.homeKind = 0;
    try {
      var beds =
          l.getPoiManager()
              .getInRange(h -> h.is(PoiTypes.HOME), m.post, 24, PoiManager.Occupancy.ANY)
              .map(PoiRecord::getPos)
              .sorted(Comparator.comparingDouble(p -> p.distSqr(m.post)))
              .toList();
      if (!beds.isEmpty()) {
        BlockPos pick = null;
        for (var bed : beds)
          if (g == null || !g.beds.contains(bed)) {
            pick = bed;
            break;
          }
        m.home = pick != null ? pick : beds.get(Math.floorMod(d.getUUID().hashCode(), beds.size()));
        m.homeKind = 1;
        return;
      }
    } catch (RuntimeException ex) {
      // a section that is not ready: the post stands in for a home until the next assignment
    }
    if (d.bloc() == 0) {
      long pt = Perf.t();
      var c = findCoffin(l, m.post, 14, 4);
      Perf.end(">NpcBrain.findCoffin", pt);
      if (c != null) {
        m.home = c;
        m.homeKind = 2;
      }
    }
  }

  static BlockPos findCoffin(ServerLevel l, BlockPos at, int rx, int ry) {
    BlockPos best = null;
    double bd = Double.MAX_VALUE;
    var pos = new BlockPos.MutableBlockPos();
    // The search looks at 29 x 29 x 9 cells; a section whose palette has no coffin is skipped whole, and a chunk that is not loaded is not loaded for it (docs/PERFORMANCE.md).
    long lastKey = Long.MIN_VALUE;
    boolean lastHas = false;
    for (int dy = -ry; dy <= ry; dy++)
      for (int dz = -rx; dz <= rx; dz++)
        for (int dx = -rx; dx <= rx; dx++) {
          int x = at.getX() + dx, y = at.getY() + dy, z = at.getZ() + dz;
          long key = net.minecraft.core.SectionPos.asLong(x >> 4, y >> 4, z >> 4);
          if (key != lastKey) {
            lastKey = key;
            lastHas = false;
            var chunk = l.getChunkSource().getChunkNow(x >> 4, z >> 4);
            if (chunk != null) {
              int i = chunk.getSectionIndex(y);
              lastHas = i >= 0 && i < chunk.getSectionsCount() && chunk.getSection(i).maybeHas(Coffin::is);
            }
          }
          if (!lastHas) continue;
          pos.set(x, y, z);
          if (!Coffin.is(l.getBlockState(pos))) continue;
          double dd = dx * dx + dy * dy + dz * dz;
          if (dd < bd) {
            bd = dd;
            best = pos.immutable();
          }
        }
    return best;
  }

  // ------------------------------------------------------------------ the step of one resident

  /** Called from the resident's own AI tick with the game time. Runs the utility step once every {@link #THINK} ticks, staggered by entity id. */
  static void step(Denizens.Denizen d, ServerLevel l, long now) {
    if ((now + d.getId()) % THINK != 0 || !Config.brain()) return;
    long t0 = System.nanoTime();
    think(d, l, now, clock(l), moon(l));
    long dt = System.nanoTime() - t0;
    statThinks++;
    statNanos += dt;
    if (dt > statMaxNanos) statMaxNanos = dt;
  }

  static void think(Denizens.Denizen d, ServerLevel l, long now, long clock, int moon) {
    var m = d.mind;
    // a caravaneer walks with its caravan and has no home or hours (Parties)
    var anchor = Parties.anchorOf(d);
    if (anchor != null) {
      m.target = anchor;
      m.slot = Slot.WORK;
      m.fear = Math.max(0, m.fear - 4);
      return;
    }
    if (m.post == null) {
      long pt = Perf.t();
      assign(d, l, now);
      Perf.end(">NpcBrain.assign", pt);
    }
    else if (m.settlement == null && now % 1200 < THINK) {
      link(d, l);
      if (m.settlement != null) {
        register(d);
        findHome(d, l, group(m.settlement));
      }
    }
    if (l.getNearestPlayer(d, 96) == null) {
      m.target = null; // far from every player a resident is only a record
      return;
    }
    var s = m.settlement == null ? null : WorldBrain.get(l).settlements.get(m.settlement);
    if (s != null) calm(s, now);
    m.fear = Math.max(0, m.fear - 4);
    sense(d, m, l, s, now);
    m.alert = s == null ? 0 : hearing(s, d.getX(), d.getZ(), now, false);
    m.alertKind = s == null ? -1 : s.alertKind;
    boolean awake = m.slot != Slot.REST && m.slot != Slot.HOME;
    if (now % 80 < THINK) m.tired = Math.clamp(m.tired + (awake ? 1 : -5), 0, 100);
    m.forget(now);
    set(d, m, l, decide(input(d, m, clock, moon)), now);
  }

  static In input(Denizens.Denizen d, Mind m, long clock, int moon) {
    return new In(d.bloc(), d.role(), d.rank(), clock, moon, Math.floorMod(d.getUUID().hashCode(), 1000), m.tired, m.fear, m.alert, m.slot == Slot.REST);
  }

  /** Applies a slot: where to stand, the doors to close, the howl of the moot. */
  static void set(Denizens.Denizen d, Mind m, ServerLevel l, Slot slot, long now) {
    if (slot != m.slot) {
      m.slot = slot;
      m.pathAt = 0;
      m.closed = false;
    }
    BlockPos at =
        switch (slot) {
          case WORK, WATCH -> m.post;
          case GATHER, MUSTER -> {
            var g = m.settlement == null ? null : group(m.settlement);
            var sq = g == null ? null : square(g);
            yield sq != null ? sq : m.post;
          }
          default -> m.home != null ? m.home : m.post;
        };
    m.target = at;
    if ((slot == Slot.SHELTER || slot == Slot.REST) && !m.closed && at != null && d.blockPosition().distSqr(at) <= 16) {
      closeDoors(l, d.blockPosition(), 4);
      m.closed = true;
    }
    if (slot == Slot.GATHER && d.bloc() == 1 && moon(l) == 0 && l.getRandom().nextInt(80) == 0)
      l.playSound(null, d.blockPosition(), Sounds.get("art.howl"), SoundSource.NEUTRAL, 1.2f, .9f + l.getRandom().nextFloat() * .3f);
  }

  /** Shuts every wooden door within r blocks. Returns how many it closed. */
  static int closeDoors(ServerLevel l, BlockPos c, int r) {
    int n = 0;
    var pos = new BlockPos.MutableBlockPos();
    for (int dy = -1; dy <= 2; dy++)
      for (int dz = -r; dz <= r; dz++)
        for (int dx = -r; dx <= r; dx++) {
          pos.set(c.getX() + dx, c.getY() + dy, c.getZ() + dz);
          var state = l.getBlockState(pos);
          if (state.getBlock() instanceof DoorBlock door
              && state.is(BlockTags.WOODEN_DOORS)
              && state.getValue(DoorBlock.OPEN)
              && state.getValue(DoorBlock.HALF) == net.minecraft.world.level.block.state.properties.DoubleBlockHalf.LOWER) {
            door.setOpen(null, l, state, pos.immutable(), false);
            n++;
          }
        }
    return n;
  }

  // ------------------------------------------------------------------ the goals of a resident

  /** Is the resident already where the step wants it? */
  static boolean arrived(Denizens.Denizen d, BlockPos t) {
    double dx = d.getX() - (t.getX() + .5), dz = d.getZ() - (t.getZ() + .5);
    return dx * dx + dz * dz <= 6.25 && Math.abs(d.getY() - t.getY()) <= 2.5;
  }

  /**
   * Walks to the place the utility step chose. It never thinks: it reads the mind, asks the navigation for one path, and
   * rests for two seconds before it asks again (ten seconds when there is no path), so a town of residents costs no
   * path-finding storm. Fleeing and mustering go at a run.
   */
  static final class GoToSlotGoal extends Goal {
    final Denizens.Denizen d;
    boolean failed;

    GoToSlotGoal(Denizens.Denizen d) {
      this.d = d;
      setFlags(EnumSet.of(Flag.MOVE));
    }

    @Override
    public boolean canUse() {
      var m = d.mind;
      return m.target != null && d.level().getGameTime() >= m.pathAt && !arrived(d, m.target);
    }

    @Override
    public boolean canContinueToUse() {
      var m = d.mind;
      return !failed && m.target != null && !arrived(d, m.target) && !d.getNavigation().isDone();
    }

    @Override
    public void start() {
      var m = d.mind;
      boolean run = m.slot == Slot.SHELTER || m.slot == Slot.MUSTER;
      long pt = Perf.t();
      failed = !d.getNavigation().moveTo(m.target.getX() + .5, m.target.getY(), m.target.getZ() + .5, run ? 1.0 : .55);
      Perf.end(">NpcBrain.moveTo", pt);
    }

    @Override
    public void stop() {
      d.mind.pathAt = d.level().getGameTime() + (failed ? 200 : 40);
      failed = false;
    }
  }

  /** At its post, a resident drifts a few blocks now and then instead of standing like a statue. Resting and sheltering ones stay put. */
  static final class LingerGoal extends Goal {
    final Denizens.Denizen d;

    LingerGoal(Denizens.Denizen d) {
      this.d = d;
      setFlags(EnumSet.of(Flag.MOVE));
    }

    private boolean idle() {
      var m = d.mind;
      return m.target != null && (m.slot == Slot.WORK || m.slot == Slot.GATHER || m.slot == Slot.WATCH) && arrived(d, m.target);
    }

    @Override
    public boolean canUse() {
      if (!idle() || d.getRandom().nextInt(90) != 0) return false;
      var t = d.mind.target;
      var to = t.offset(d.getRandom().nextInt(7) - 3, 0, d.getRandom().nextInt(7) - 3);
      return d.getNavigation().moveTo(to.getX() + .5, to.getY(), to.getZ() + .5, .35);
    }

    @Override
    public boolean canContinueToUse() {
      return idle() && !d.getNavigation().isDone();
    }
  }

  // ------------------------------------------------------------------ senses

  /** What a body counts as a danger to the folk of faction f: monsters that are not the faction's own guards or kin, never the bosses of arenas. */
  static boolean threat(Entity e, int faction) {
    if (!(e instanceof Monster) || !e.isAlive() || e instanceof Dread.Boss) return false;
    if (e instanceof Raider r) {
      if (Parties.enemyOf(faction, r)) return true; // a host of a faction at war with this one, whatever its clan
      if (isGuard(r) || Clans.faction(r) == Denizens.FACTIONS[faction].clan()) return false;
    }
    return true;
  }

  /** Is this player showing the beast (a bat, wolf or the like) that mortals fear? */
  static boolean inForm(ServerPlayer p) {
    int path = get(p, "path");
    return (path == 1 || path == 2) && (Noctis.active(p, "end") || Noctis.active(p, "formend"));
  }

  /** How a body of pact `bloc` (0 vampire, 1 wolf, 2 hunter) takes a player in beast form of pact `form`: 0 not at all, 1 wary, 2 panic or hostile. */
  static int formReaction(int bloc, int form) {
    if (bloc == 2) return 2;
    return bloc + 1 == form ? 0 : 1;
  }

  private static void sense(Denizens.Denizen d, Mind m, ServerLevel l, WorldBrain.Settlement s, long now) {
    int faction = d.faction();
    var near = l.getEntitiesOfClass(Monster.class, d.getBoundingBox().inflate(10, 4, 10), e -> threat(e, faction));
    if (!near.isEmpty()) {
      m.fear = Math.max(m.fear, 75);
      if (s != null) raise(l, s, Alarm.MONSTER, near.getFirst().blockPosition(), null, now);
    }
    var p = l.getNearestPlayer(d.getX(), d.getY(), d.getZ(), 14, true);
    if (p instanceof ServerPlayer sp && inForm(sp) && d.hasLineOfSight(sp)) {
      int react = formReaction(d.bloc(), get(sp, "path"));
      if (react > 0) {
        if (m.remember(Mem.FORM, sp.getUUID(), now, 20)) Ladder.beastSeen(l, sp, d, s, now);
        m.fear = Math.max(m.fear, react == 2 ? 85 : 40);
        if (s != null && react == 2) raise(l, s, Alarm.BEAST, sp.blockPosition(), sp.getUUID(), now);
      }
    }
  }

  // ------------------------------------------------------------------ witnesses

  /**
   * Everyone of the settlement near a place who can see it: residents within 16 blocks with a clear line, and the guards
   * on their posts. They remember the deed (kind, severity) about the player. Returns the number of witnesses.
   */
  static int witness(ServerLevel l, WorldBrain.Settlement s, ServerPlayer p, BlockPos at, Mem kind, int severity, long now) {
    if (s == null) return 0;
    var g = group(s.id);
    if (g == null) return 0;
    int n = 0;
    double r2 = 16.0 * 16.0;
    for (int i = 0; i < g.folk.size(); i++) {
      var d = g.folk.get(i);
      if (!d.isAlive() || d.isSleeping() || d.distanceToSqr(at.getX() + .5, at.getY() + .5, at.getZ() + .5) > r2 || !d.hasLineOfSight(p)) continue;
      d.mind.remember(kind, p.getUUID(), now, severity);
      if (kind != Mem.MET && kind != Mem.TRADED) d.mind.fear = Math.max(d.mind.fear, kind == Mem.HARMED || kind == Mem.CRIME ? 70 : 50);
      n++;
    }
    for (int i = 0; i < g.guards.size(); i++) {
      var r = g.guards.get(i);
      if (!r.isAlive() || r.distanceToSqr(at.getX() + .5, at.getY() + .5, at.getZ() + .5) > r2 * 2 || !r.hasLineOfSight(p)) continue;
      n++;
    }
    return n;
  }

  /** Counts the witnesses of the Masquerade near a player without touching anybody's memory (the Veil calls this when it counts mortals). */
  static int watchers(ServerPlayer p) {
    var l = p.level();
    if (!(l instanceof ServerLevel sl)) return 0;
    int n = 0;
    for (var d : sl.getEntitiesOfClass(Denizens.Denizen.class, p.getBoundingBox().inflate(12), e -> e.isAlive() && !e.isSleeping() && e.hasLineOfSight(p))) n++;
    for (var f : sl.getEntitiesOfClass(TownFolk.class, p.getBoundingBox().inflate(12), e -> e.isAlive() && e.hasLineOfSight(p))) n++;
    return n;
  }

  // ------------------------------------------------------------------ guards (the clan raiders at war posts)

  static boolean isGuard(Entity e) {
    return e instanceof Raider && e.getPersistentData().getIntOr("noctisGuard", 0) == 1;
  }

  /** The faction (index into {@link Denizens#FACTIONS}) a guard serves, or -1. */
  static int guardFaction(Entity e) {
    return e.getPersistentData().getIntOr("noctisFaction", -1);
  }

  static UUID guardSettlement(Entity e) {
    var s = e.getPersistentData().getStringOr("noctisSite", "");
    try {
      return s.isEmpty() ? null : UUID.fromString(s);
    } catch (IllegalArgumentException ex) {
      return null;
    }
  }

  static BlockPos guardPost(Entity e) {
    var a = e.getPersistentData().getIntArray("noctisPost").orElse(null);
    return a == null || a.length < 3 ? e.blockPosition() : new BlockPos(a[0], a[1], a[2]);
  }

  /** The clan the three raider kinds stand for (1 vampire, 2 werewolf, 3 hunter) mapped to the original faction of that pact. */
  static final int[] CLAN_FACTION = {-1, 0, 1, 2};

  /**
   * Marks a freshly spawned clan raider as a guard of its post: records the post, the faction (the settlement of that clan
   * it stands in, else the original clan faction) and the settlement. The goals follow when the entity joins the level.
   */
  static void guard(Raider r, BlockPos post, int clan) {
    var tag = r.getPersistentData();
    tag.putInt("noctisGuard", 1);
    tag.putIntArray("noctisPost", new int[] {post.getX(), post.getY(), post.getZ()});
    int faction = CLAN_FACTION[Math.clamp(clan, 1, 3)];
    if (r.level() instanceof ServerLevel l) {
      var b = WorldBrain.get(l);
      var id = l.dimension().identifier();
      WorldBrain.Settlement best = null;
      double bd = Double.MAX_VALUE;
      int d = b.dimIfKnown(id);
      for (var s : b.settlements.values()) {
        if (s.dim != d || Denizens.FACTIONS[s.faction].clan() != clan) continue;
        double dx = s.x - post.getX(), dz = s.z - post.getZ(), edge = Math.sqrt(dx * dx + dz * dz) - s.radius;
        if (edge <= 40 && edge < bd) {
          bd = edge;
          best = s;
        }
      }
      if (best != null) {
        faction = best.faction;
        tag.putString("noctisSite", best.id.toString());
      }
    }
    tag.putInt("noctisFaction", faction);
    armGuard(r);
  }

  /** Gives a guard its goals once (the entity may join a level more than once). */
  static void armGuard(Raider r) {
    for (var w : r.goalSelector.getAvailableGoals()) if (w.getGoal() instanceof GuardGoal) return;
    r.goalSelector.addGoal(5, new GuardGoal(r));
    r.targetSelector.addGoal(3, new NearestAttackableTargetGoal<>(r, Monster.class, 10, true, false, (e, lv) -> threat(e, Math.max(0, guardFaction(r)))));
    registerGuard(r);
  }

  /** Holds the post, patrols it, and marches to an alarm. All the thinking is staggered; the goal only walks. */
  static final class GuardGoal extends Goal {
    final Raider g;
    long nextThink;
    long pathAt;
    BlockPos dest;
    double speed = .6;

    GuardGoal(Raider g) {
      this.g = g;
      this.nextThink = g.tickCount + Math.floorMod(g.getId(), THINK);
      setFlags(EnumSet.of(Flag.MOVE));
    }

    @Override
    public boolean canUse() {
      long t = g.tickCount;
      if (t >= nextThink && g.level() instanceof ServerLevel l) {
        nextThink = t + THINK;
        think(l, l.getGameTime());
      }
      return dest != null && g.getTarget() == null && t >= pathAt && g.blockPosition().distSqr(dest) > 9;
    }

    @Override
    public boolean canContinueToUse() {
      return dest != null && g.getTarget() == null && !g.getNavigation().isDone();
    }

    @Override
    public void start() {
      g.getNavigation().moveTo(dest.getX() + .5, dest.getY(), dest.getZ() + .5, speed);
    }

    @Override
    public void stop() {
      pathAt = g.tickCount + 60;
    }

    void think(ServerLevel l, long now) {
      long t0 = System.nanoTime();
      thinkGuard(this, l, now);
      long dt = System.nanoTime() - t0;
      statThinks++;
      statNanos += dt;
      if (dt > statMaxNanos) statMaxNanos = dt;
    }
  }

  static void thinkGuard(GuardGoal goal, ServerLevel l, long now) {
    var g = goal.g;
    int faction = Math.max(0, guardFaction(g));
    int bloc = WorldBrain.bloc(faction);
    var post = guardPost(g);
    var b = WorldBrain.get(l);
    var site = guardSettlement(g);
    var s = site == null ? null : b.settlements.get(site);
    if (s != null) calm(s, now);
    // what the guard is fighting becomes the settlement's alarm
    var target = g.getTarget();
    if (s != null && target != null && now % 200 < THINK) {
      if (target instanceof ServerPlayer p) raise(l, s, Alarm.CRIME, p.blockPosition(), p.getUUID(), now);
      else if (threat(target, faction)) raise(l, s, Alarm.MONSTER, target.blockPosition(), null, now);
    }
    if (target == null) Ladder.challenge(l, g, faction, s, now);
    int level = s == null ? 0 : hearing(s, g.getX(), g.getZ(), now, true);
    goal.speed = level >= 2 ? .95 : .55;
    if (level >= 1) {
      int ax = s.alertKind == Alarm.PACK.ordinal() && s.rallied ? s.rallyX : s.alertX, az = s.alertKind == Alarm.PACK.ordinal() && s.rallied ? s.rallyZ : s.alertZ;
      var at = new BlockPos(ax, s.alertY, az);
      goal.dest = g.blockPosition().distSqr(at) > 36 ? at : null; // stand where the trouble is
      return;
    }
    long t = Math.floorMod(l.getDefaultClockTime(), 24000L);
    boolean night = l.dimensionType().hasFixedTime() || t >= 12500 && t < 23000;
    // hunters walk the walls all day; vampires stand sentry by day and prowl by night; wolves roam by night
    boolean patrol = bloc == 2 || night && (bloc == 0 || bloc == 1);
    if (patrol) {
      double radius = bloc == 2 ? 12 : bloc == 1 ? 14 : 8;
      double a = (now / 200) * .9 + g.getId();
      goal.dest = post.offset((int) Math.round(Math.cos(a) * radius), 0, (int) Math.round(Math.sin(a) * radius));
    } else goal.dest = g.blockPosition().distSqr(post) > 25 ? post : null;
  }
}
