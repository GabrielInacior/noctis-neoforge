package br.noctis;

import static br.noctis.Noctis.*;

import java.util.*;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.network.FriendlyByteBuf;
import net.minecraft.network.codec.StreamCodec;
import net.minecraft.network.protocol.common.custom.CustomPacketPayload;
import net.minecraft.resources.Identifier;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.world.effect.MobEffects;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.ai.attributes.AttributeModifier;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.entity.player.Player;
import net.neoforged.neoforge.common.NeoForge;
import net.neoforged.neoforge.event.entity.living.LivingDamageEvent;
import net.neoforged.neoforge.event.entity.living.LivingIncomingDamageEvent;
import net.neoforged.neoforge.event.tick.PlayerTickEvent;

/**
 * The Blood Web: a large passive constellation that works as the RPG attribute system. Blood
 * Level rises from every kill up to 100 and each level is one point. Nodes connect outward from
 * the Origin; a node can be taken when it touches a node already taken. Six spokes, each with
 * minor nodes, named notables and a keystone at the rim, joined by rings so builds can mix.
 */
final class Web {
  /** A point is worth 0.7 of what it was when the cap gave 153 of them: the web now has 2.2 points a level and about 219 nodes. */
  static final double POWER = .7;

  enum Stat {
    HEALTH(T.n("Max Health"), 2, ""), DAMAGE(T.n("Melee Damage"), 4, "%"), RANGED(T.n("Ranged Damage"), 5, "%"),
    CRIT_CHANCE(T.n("Critical Chance"), 2, "%"), CRIT_DAMAGE(T.n("Critical Damage"), 8, "%"),
    ARMOR(T.n("Armor"), 1.5, ""), TOUGHNESS(T.n("Armor Toughness"), 1, ""), SPEED(T.n("Movement Speed"), 2, "%"),
    ATTACK_SPEED(T.n("Attack Speed"), 3, "%"), LIFESTEAL(T.n("Lifesteal"), 1, "%"),
    ENERGY_CAP(T.n("Energy Capacity"), 6, ""), ENERGY_REGEN(T.n("Energy Gain"), 6, "%"),
    ART_POWER(T.n("Art Power"), 6, "%"), COOLDOWN(T.n("Cooldown Recovery"), 3, "%"),
    REGEN(T.n("Health Regeneration"), .1, "/s"), KNOCKBACK(T.n("Knockback Resistance"), 4, "%");

    final String label, unit;
    final double minor;

    Stat(String label, double minor, String unit) {
      this.label = label;
      this.minor = Math.round(minor * POWER * 100) / 100.0;
      this.unit = unit;
    }
  }

  /**
   * TALENT: a pact talent (the old Passives tab, bit n of "tree"). ACTIVE: one of the four
   * innate powers a pact unlocks. ART: a slot for one of the player's library arts; which art
   * it holds depends on the pact and the sworn bloodline (see {@link #arts}).
   */
  enum Kind { ORIGIN, MINOR, NOTABLE, KEYSTONE, BOON, TALENT, ACTIVE, ART }

  /**
   * Boon nodes grant a permanent effect. effects[0] applies to every pact unless the pact's own
   * entry (index 1..3) is set, so the same node can be Sunshield for a vampire and Fire
   * Resistance for a hunter. Amplifier 0 means level I.
   */
  record Boon(String name, String[] effects, int amp) {}

  static final java.util.Map<Integer, Boon> BOONS = new java.util.HashMap<>();
  static final Boon[][] SPOKE_BOONS = {
    {new Boon(T.n("Undying Pulse"), new String[] {"minecraft:regeneration", null, null, null}, 0),
     new Boon(T.n("Lifeblood"), new String[] {"minecraft:health_boost", "noctis:crimson_vigor", "noctis:wildheart", "minecraft:health_boost"}, 0)},
    {new Boon(T.n("Iron Sinew"), new String[] {"minecraft:strength", null, null, null}, 0),
     new Boon(T.n("Inner Beast"), new String[] {"minecraft:strength", "noctis:bloodlust", "noctis:beast_strength", "noctis:stormheart"}, 0)},
    {new Boon(T.n("Night Eyes"), new String[] {"minecraft:night_vision", null, null, "noctis:owlsight"}, 0),
     new Boon(T.n("Quick Hands"), new String[] {"minecraft:haste", null, "noctis:moonfury", null}, 0)},
    {new Boon(T.n("Sun's Denial"), new String[] {"minecraft:fire_resistance", "noctis:sunshield", "minecraft:fire_resistance", "minecraft:fire_resistance"}, 0),
     new Boon(T.n("Deep Lungs"), new String[] {"minecraft:water_breathing", null, null, "noctis:garlic_ward"}, 0)},
    {new Boon(T.n("Ward"), new String[] {"minecraft:resistance", null, "noctis:barkskin", null}, 0),
     new Boon(T.n("Unburnt"), new String[] {"minecraft:fire_resistance", null, null, null}, 0)},
    {new Boon(T.n("Fleet"), new String[] {"minecraft:speed", null, null, null}, 0),
     new Boon(T.n("Light Step"), new String[] {"minecraft:jump_boost", "noctis:mistform", "minecraft:jump_boost", "minecraft:slow_falling"}, 0)}
  };

  static String boonEffect(Boon b, int pact) {
    return pact >= 1 && pact <= 3 && b.effects[pact] != null ? b.effects[pact] : b.effects[0];
  }

  /** ring is the level ring of the node (Web.gateOf turns it into a Blood Level); x and y are only where it is drawn. */
  record Node(int id, Kind kind, String name, float x, float y, Stat[] stats, double[] values, int spoke, String info, double ring) {}

  static final List<Node> NODES = new ArrayList<>();
  static final List<int[]> EDGES = new ArrayList<>();
  static final List<Set<Integer>> LINKS = new ArrayList<>();
  /** Nodes that must all be taken before a node can be (besides touching a taken one): the talent prerequisites. */
  static final java.util.Map<Integer, int[]> REQ = new java.util.HashMap<>();
  private static final int[] NONE = {};

  /** The prerequisites of a node (a shared empty array when it has none: asked for every node on every frame). */
  static int[] req(int id) {
    return REQ.getOrDefault(id, NONE);
  }
  static final String[] SPOKES = {T.n("Vitality"), T.n("Might"), T.n("Precision"), T.n("Arcana"), T.n("Guard"), T.n("Shadow")};
  static final int[] SPOKE_HUE = {0xe0354f, 0xff8a1e, 0xffd84a, 0xa76bff, 0x7fa8d8, 0x58e0a0};
  static final Stat[][] THEME = {
    {Stat.HEALTH, Stat.REGEN, Stat.HEALTH, Stat.TOUGHNESS},
    {Stat.DAMAGE, Stat.ATTACK_SPEED, Stat.DAMAGE, Stat.CRIT_DAMAGE},
    {Stat.RANGED, Stat.CRIT_CHANCE, Stat.RANGED, Stat.CRIT_DAMAGE},
    {Stat.ART_POWER, Stat.ENERGY_CAP, Stat.ART_POWER, Stat.COOLDOWN},
    {Stat.ARMOR, Stat.TOUGHNESS, Stat.ARMOR, Stat.KNOCKBACK},
    {Stat.SPEED, Stat.LIFESTEAL, Stat.ENERGY_REGEN, Stat.CRIT_CHANCE}
  };
  static final String[][] NOTABLES = {
    {T.n("Thick Blood"), T.n("Ancient Heart"), T.n("Iron Veins"), T.n("Deathless"), T.n("Red Harvest"), T.n("Old Wounds")},
    {T.n("Brutality"), T.n("Butcher's Rhythm"), T.n("Heavy Hand"), T.n("Bloodlust"), T.n("Cleaver"), T.n("Ruin")},
    {T.n("Steady Aim"), T.n("Eagle Eye"), T.n("Silver Rain"), T.n("Long Shadow"), T.n("Killshot"), T.n("Hawk's Patience")},
    {T.n("Sanguine Font"), T.n("Old Words"), T.n("Deep Well"), T.n("Black Litany"), T.n("Hex Weaver"), T.n("Echoes")},
    {T.n("Bulwark"), T.n("Ward of Iron"), T.n("Stone Skin"), T.n("Unyielding"), T.n("Rampart"), T.n("Oathplate")},
    {T.n("Night Runner"), T.n("Leech"), T.n("Swift Death"), T.n("Gloaming"), T.n("Quickening"), T.n("Fang and Flight")}
  };
  static final String[] KEYSTONES = {T.n("Undying Blood"), T.n("Executioner"), T.n("Deadeye"), T.n("Overflow"), T.n("Iron Covenant"), T.n("Bloodrush")};
  static final String[] KEYSTONE_INFO = {
    T.n("Falling below 20% health restores 30% of it. Once a minute."),
    T.n("Deal 50% more damage to creatures below 30% health."),
    T.n("Ranged hits beyond 12 blocks always strike critically."),
    T.n("When energy runs short, arts spend 1 health per 2 energy instead."),
    T.n("Take 25% less damage. 10% slower."),
    T.n("Kills grant Speed II and 15% lifesteal for 4 seconds.")
  };
  /** Radius of the empty core inside the first ring (tools/web_layout.py owns the drawing). */
  static final int CORE = 130;
  /** Talent index (0..19, a bit of "tree") of each TALENT or ACTIVE node. */
  static final java.util.Map<Integer, Integer> TALENT_OF = new java.util.HashMap<>();
  /** Art slot (0..29) of each ART node, slot = 5 * spoke + depth; SLOT_NODE is the reverse. */
  static final java.util.Map<Integer, Integer> SLOT_OF = new java.util.HashMap<>();
  /** Art seals on each spoke, shallow to deep, and the total across the six spokes. */
  static final int PER = 5, SLOTS = 6 * PER;
  static final int[] SLOT_NODE = new int[SLOTS];

  /** Distance from the Origin to the farthest node, plus a margin: the most the map can be dragged. */
  static double radius() {
    double r = 0;
    for (var n : NODES) r = Math.max(r, Math.hypot(n.x(), n.y()));
    return r + 70;
  }

  static final int MAX_LEVEL = 100;
  static int[] KEY = new int[6];

  /** Boon node of each spoke: ids by spoke and side. */
  static final int[][] BOON_NODE = new int[6][2];

  /**
   * The level curve of the web. A ring r opens at Blood Level r squared times 0.55 (ring 3 at 5, ring 5 at 14, ring 8 at
   * 35, ring 11 at 67); a notable asks 2 more. Every node of the picture has a ring, so a gate is a function of depth and
   * kind and never a table. Art seals ask the Blood Level of the art they hold.
   */
  static final double RING_LEVEL = .55;

  static int gateOf(Kind kind, double ring) {
    return Math.max(1, (int) Math.floor(RING_LEVEL * ring * ring + .5)) + (kind == Kind.NOTABLE ? 2 : 0);
  }

  /** The gate of a node that is not an art seal (arts: see {@link #gate}). */
  static int gateOf(int node) {
    var n = NODES.get(node);
    return n.kind == Kind.ORIGIN ? 1 : n.kind == Kind.ART ? 1 : gateOf(n.kind, n.ring);
  }

  static double value(double minor, int times) {
    return Math.round(minor * times * 100) / 100.0;
  }

  static {
    var root = layout();
    for (var el : root.getAsJsonArray("nodes")) {
      var o = el.getAsJsonObject();
      var kind = Kind.valueOf(o.get("k").getAsString());
      int s = o.get("s").getAsInt();
      float x = o.get("x").getAsFloat(), y = o.get("y").getAsFloat();
      double ring = o.get("r").getAsDouble();
      int id;
      switch (kind) {
        case ORIGIN -> id = add(kind, T.n("Origin"), x, y, new Stat[0], new double[0], -1, T.n("Where every bloodline begins."), 0);
        case MINOR -> {
          var stat = THEME[s][o.getAsJsonArray("t").get(0).getAsInt()];
          id = add(kind, null, x, y, new Stat[] {stat}, new double[] {stat.minor}, s, null, ring);
        }
        case NOTABLE -> {
          var t = o.getAsJsonArray("t");
          Stat one = THEME[s][t.get(0).getAsInt()], two = THEME[s][t.get(1).getAsInt()];
          id = add(kind, NOTABLES[s][o.get("n").getAsInt()], x, y, new Stat[] {one, two}, new double[] {value(one.minor, 3), value(two.minor, 3)}, s, null, ring);
        }
        case KEYSTONE -> {
          id = add(kind, KEYSTONES[s], x, y, new Stat[0], new double[0], s, KEYSTONE_INFO[s], ring);
          KEY[s] = id;
        }
        case BOON -> {
          int side = o.get("b").getAsInt();
          var boon = SPOKE_BOONS[s][side];
          id = add(kind, boon.name(), x, y, new Stat[0], new double[0], s, T.n("Permanent effect"), ring);
          BOONS.put(id, boon);
          BOON_NODE[s][side] = id;
        }
        case TALENT, ACTIVE -> {
          id = add(kind, null, x, y, new Stat[0], new double[0], -1, null, ring);
          TALENT_OF.put(id, o.get("talent").getAsInt());
        }
        default -> {
          id = add(kind, null, x, y, new Stat[0], new double[0], s, null, ring);
          int slot = o.get("slot").getAsInt();
          SLOT_OF.put(id, slot);
          SLOT_NODE[slot] = id;
        }
      }
      if (o.has("need")) {
        var need = o.getAsJsonArray("need");
        int[] r = new int[need.size()];
        for (int i = 0; i < r.length; i++) r[i] = need.get(i).getAsInt();
        REQ.put(id, r);
      }
    }
    for (var el : root.getAsJsonArray("edges")) {
      var e = el.getAsJsonArray();
      link(e.get(0).getAsInt(), e.get(1).getAsInt());
    }
  }

  private static com.google.gson.JsonObject layout() {
    try (var in = Web.class.getResourceAsStream("/data/noctis/web/layout.json")) {
      if (in == null) throw new IllegalStateException("Missing data/noctis/web/layout.json (python tools/web_layout.py)");
      return com.google.gson.JsonParser.parseReader(new java.io.InputStreamReader(in, java.nio.charset.StandardCharsets.UTF_8)).getAsJsonObject();
    } catch (java.io.IOException e) {
      throw new IllegalStateException(e);
    }
  }

  // ------------------------------------------------------------------ art seals

  /** The playstyle spoke an art belongs to: Vitality, Might, Precision, Arcana, Guard or Shadow. */
  static int style(Arts.Art a) {
    var spell = a.line() < 0 ? null : Spellcraft.of(a.id());
    return switch (a.kind()) {
      case BUFF -> 0;
      case TRAP -> 2;
      case SUMMON -> 3;
      case CONTROL -> 4;
      case FORM -> 5;
      case ATTACK -> {
        if (spell != null)
          yield switch (spell.shape()) {
            case DASH, BLINK, CONE, BURST -> 1;
            case BOLT, LANCE, CHAIN, TARGET -> a.pact() == 3 ? 2 : 3;
            default -> 3;
          };
        String info = a.info().toLowerCase();
        yield info.contains("heal") ? 0 : info.contains("bolt") || info.contains("arrow") || info.contains("thorn") ? 2
            : a.pact() == 2 ? 1 : a.pact() == 3 ? 2 : 3;
      }
    };
  }

  static final java.util.Map<Integer, int[]> ASSIGN = new java.util.concurrent.ConcurrentHashMap<>();

  /** Blood Level bands of the five seal depths: an art sits at the depth whose band holds its level. */
  static final int[] SEAL_FROM = {1, 9, 18, 28, 41};

  static int band(int level) {
    int b = 0;
    for (int d = 1; d < SEAL_FROM.length; d++) if (level >= SEAL_FROM[d]) b = d;
    return b;
  }

  /**
   * Which art each of the 30 seals holds for a pact and bloodline. Seal 5 s + d is depth d of spoke s, and depth is
   * level: an art goes to the depth whose band holds its level (1-8, 9-17, 18-27, 28-40, 41+) on the spoke of its
   * playstyle, or the nearest place with room (an optimal assignment, so no art sits far from its level or its spoke).
   * The arts of the pact are placed first and alone, so they keep their seals when a bloodline is sworn. Seals stay -1
   * when nothing sits there, and -1 everywhere when the player has no pact.
   */
  static int[] arts(int pact, int line) {
    return ASSIGN.computeIfAbsent(pact * 32 + line + 1, key -> {
      int[] out = new int[SLOTS];
      java.util.Arrays.fill(out, -1);
      if (pact <= 0) return out;
      place(out, Arts.of(pact).stream().filter(a -> a.line() < 0).toList());
      if (line >= 0) place(out, Arts.of(pact, line).stream().filter(a -> a.line() >= 0).toList());
      return out;
    });
  }

  /** Cost of putting an art on a seal: depth against level counts most, the spoke of its playstyle next. */
  static int cost(Arts.Art art, int slot) {
    int spoke = slot / PER, depth = slot % PER, want = style(art);
    int around = Math.abs(spoke - want);
    return 100 * Math.abs(band(art.level()) - depth) + 12 * Math.min(around, 6 - around);
  }

  static void place(int[] out, List<Arts.Art> arts) {
    var list = new ArrayList<>(arts);
    list.sort(java.util.Comparator.comparingInt(Arts.Art::level).thenComparing(Arts.Art::id));
    var free = new ArrayList<Integer>();
    for (int k = 0; k < SLOTS; k++) if (out[k] < 0) free.add(k);
    int n = free.size();
    long[][] c = new long[n + 1][n + 1];
    for (int i = 0; i < list.size(); i++)
      for (int j = 0; j < n; j++) c[i + 1][j + 1] = cost(list.get(i), free.get(j)) * 64L + ((i * 31 + j * 17) & 63);
    // Hungarian method (rows are arts, spare rows cost nothing).
    long[] u = new long[n + 1], v = new long[n + 1];
    int[] p = new int[n + 1], way = new int[n + 1];
    for (int i = 1; i <= n; i++) {
      p[0] = i;
      int j0 = 0;
      long[] minv = new long[n + 1];
      java.util.Arrays.fill(minv, Long.MAX_VALUE);
      boolean[] used = new boolean[n + 1];
      do {
        used[j0] = true;
        int i0 = p[j0], j1 = 0;
        long delta = Long.MAX_VALUE;
        for (int j = 1; j <= n; j++)
          if (!used[j]) {
            long cur = c[i0][j] - u[i0] - v[j];
            if (cur < minv[j]) {
              minv[j] = cur;
              way[j] = j0;
            }
            if (minv[j] < delta) {
              delta = minv[j];
              j1 = j;
            }
          }
        for (int j = 0; j <= n; j++)
          if (used[j]) {
            u[p[j]] += delta;
            v[j] -= delta;
          } else minv[j] -= delta;
        j0 = j1;
      } while (p[j0] != 0);
      do {
        int j1 = way[j0];
        p[j0] = p[j1];
        j0 = j1;
      } while (j0 != 0);
    }
    for (int j = 1; j <= n; j++) if (p[j] >= 1 && p[j] <= list.size()) out[free.get(j - 1)] = Arts.ALL.indexOf(list.get(p[j] - 1));
  }

  /** The art (index into Arts.ALL) an ART node holds for this player, or -1. */
  static int artOf(int node, int pact, int line) {
    Integer slot = SLOT_OF.get(node);
    return slot == null ? -1 : arts(pact, line)[slot];
  }

  /** Whether the player has taken the node that holds this art. */
  static boolean knows(Player p, int art) {
    int[] a = arts(get(p, "path"), Bloodline.line(p));
    long[] bits = bits(p);
    for (int k = 0; k < SLOTS; k++) if (a[k] == art && has(bits, SLOT_NODE[k])) return true;
    return false;
  }

  /** Blood Level needed to take a node. */
  static int gate(Player p, int node) {
    return gateFor(get(p, "path"), Bloodline.line(p), node);
  }

  /** Blood Level needed to take a node of a build: the ring's level, or the level of the art on a seal (never for an empty seal). */
  static int gateFor(int pact, int line, int node) {
    if (SLOT_OF.containsKey(node)) {
      int art = artOf(node, pact, line);
      return art < 0 ? Integer.MAX_VALUE : Arts.ALL.get(art).level();
    }
    return gateOf(node);
  }

  /** The talent bits implied by the taken core nodes. */
  static int talents(long[] bits) {
    int t = 0;
    for (var e : TALENT_OF.entrySet()) if (has(bits, e.getKey())) t |= 1 << e.getValue();
    return t;
  }

  static void unlink(int a, int b) {
    EDGES.removeIf(e -> e[0] == a && e[1] == b || e[0] == b && e[1] == a);
    LINKS.get(a).remove(b);
    LINKS.get(b).remove(a);
  }

  static int add(Kind kind, String name, float x, float y, Stat[] stats, double[] values, int spoke, String info, double ring) {
    int id = NODES.size();
    NODES.add(new Node(id, kind, name, x, y, stats, values, spoke, info, ring));
    LINKS.add(new HashSet<>());
    return id;
  }

  static void link(int a, int b) {
    EDGES.add(new int[] {a, b});
    LINKS.get(a).add(b);
    LINKS.get(b).add(a);
  }

  // ------------------------------------------------------------------ player data

  static long[] bits(Player p) {
    long[] out = new long[(NODES.size() + 63) / 64];
    var arr = data(p).getLongArray("web").orElse(new long[0]);
    System.arraycopy(arr, 0, out, 0, Math.min(arr.length, out.length));
    out[0] |= 1;
    return out;
  }

  static boolean has(long[] bits, int id) {
    return (bits[id >> 6] & (1L << (id & 63))) != 0;
  }

  static int level(Player p) {
    return Math.max(1, get(p, "blevel"));
  }

  static int need(int level) {
    // A long road: level 8 is about 85 kills, level 28 about 25,000 XP, level 100 a campaign of dozens of hours.
    return 40 + level * 20 + level * level * 7 / 5;
  }

  static int spent(long[] bits) {
    int n = 0;
    for (long b : bits) n += Long.bitCount(b);
    return n - 1;
  }

  /** Points to spend: two per Blood Level and a third every fifth level (224 at the cap for the 219 nodes a build can take). */
  static int earned(int level) {
    return START_POINTS + 2 * level + level / 5;
  }

  /** A bound player begins with a few points already, so the web is open from the first minute. */
  static final int START_POINTS = 4;

  static int points(Player p) {
    return earned(level(p)) + Progress.bonusPoints(p) - spent(bits(p));
  }

  static void gainXp(ServerPlayer p, int xp) {
    if (get(p, "path") == 0) return;
    if (level(p) >= MAX_LEVEL) {
      Progress.paragonXp(p, xp);
      return;
    }
    int total = get(p, "bxp") + xp, level = level(p);
    int from = level;
    boolean up = false;
    while (level < MAX_LEVEL && total >= need(level)) {
      total -= need(level);
      level++;
      up = true;
    }
    put(p, "bxp", total);
    put(p, "blevel", level);
    if (up) {
      say(p, T.tr("§c✦ Blood Level %s §7• A point waits in the Blood Web (Pact Menu, %s)", level, net.minecraft.network.chat.Component.keybind("key.noctis.book")));
      p.level().playSound(null, p.blockPosition(), Sounds.get("level.up"), SoundSource.PLAYERS, 1, 1);
      p.level().sendParticles(ParticleTypes.DAMAGE_INDICATOR, p.getX(), p.getY() + 1, p.getZ(), 20, .4, .6, .4, .1);
      if (level >= 50) Deeds.award(p, "blood_50");
      milestone(p, level);
      for (int l = from + 1; l <= level; l++) Progress.leveled(p, l);
    }
    sync(p);
  }

  /** One line at each level that opens something, so the next goal is never a mystery. */
  static void milestone(ServerPlayer p, int level) {
    String line = switch (level) {
      case Noctis.FIRST_STEPS -> T.n("§6The altars answer you now • Take a Seal, or craft the Threshold Mirror");
      case Noctis.TRIALS -> T.n("§6The Trials are open • Call one at a Pact Altar");
      case Noctis.STAGE_2 -> T.n("§6Your blood stirs • Win a Trial to awaken Stage II");
      case Noctis.ELDERS -> T.n("§6The elders have noticed you • Their challenges are open at a Pact Altar");
      case Noctis.STAGE_3 -> T.n("§6Your blood is ripe • Fell the Sovereigns of the Limiar: one opens the road to Gehena, three give Stage III");
      case Noctis.VHARN -> T.n("§6The Nether stirs • Vharn will answer the Rite of Cinders");
      case Noctis.NYX -> T.n("§6The void turns toward you • Nyx will answer the Rite of the Void");
      case Noctis.GEHENA -> T.n("§6The Crimson Gate will open for you • Attune the Pilgrim Key first");
      case Noctis.GEHENA_KINGS -> T.n("§6The kings of Gehena will answer your challenge");
      case Noctis.SERAPH -> T.n("§6The Hollow Seraph wakes for you • The Rite of Ascension is open");
      default -> null;
    };
    if (line != null) say(p, T.tr(line));
  }

  /** Boss slot used to remember first kills: Dread elders and trials 0..9, Threshold sovereigns 16+f, Gehena kings 32+f; -1 for anything else. */
  static int bossKey(LivingEntity victim) {
    if (victim instanceof Dread.Boss b) return b.kind();
    int f = Sovereigns.boss(victim);
    return f > 0 ? (victim.getPersistentData().getIntOr("ancient", 0) == 1 ? 32 : 16) + f : -1;
  }

  /** Spawn reasons that make a kill cheap: nothing a player can build or summon at will should feed the level. */
  static boolean cheapSpawn(LivingEntity victim) {
    if (victim.getPersistentData().contains("noctisChoir")) return true;
    if (!(victim instanceof net.minecraft.world.entity.Mob m) || m.getSpawnType() == null) return false;
    return switch (m.getSpawnType()) {
      case SPAWNER, TRIAL_SPAWNER, MOB_SUMMONED, REINFORCEMENT, JOCKEY, BREEDING, COMMAND, DISPENSER, SPAWN_ITEM_USE, BUCKET -> true;
      default -> false;
    };
  }

  /** A boss pays this share of the level being climbed the first time a player fells it, and a twentieth of that afterwards. */
  static final double BOSS_SHARE = .8, REPEAT_SHARE = .05;

  /** Kills allowed per minute at full value; beyond that a grinder pays half, then five percent. */
  static final int FARM_RATE = 14;
  static final double FARM_TAIL = .05;

  /** Multiplier for the kill about to count: 1 up to FARM_RATE kills in a rolling minute, .5 up to twice that, .15 beyond. */
  static double saturation(ServerPlayer p) {
    long t = now(p);
    if (t - data(p).getLongOr("farmwin", 0) >= 1200) {
      data(p).putLong("farmwin", t);
      put(p, "farmkills", 0);
    }
    int n = get(p, "farmkills") + 1;
    put(p, "farmkills", n);
    return n <= FARM_RATE ? 1 : n <= 2 * FARM_RATE ? .5 : FARM_TAIL;
  }

  /**
   * Experience for a kill scales with the victim's toughness. A boss pays four fifths of the level being
   * climbed, and only the first time a player fells it; later kills pay a twentieth of that, so summoning a
   * cheap trial again and again is for the drops and never for levels.
   */
  static void kill(ServerPlayer p, LivingEntity victim) {
    double xp = Math.max(3, Might.xpHealth(victim) / 2);
    int key = bossKey(victim);
    if (key >= 0) {
      xp = need(level(p)) * BOSS_SHARE;
      long seen = data(p).getLongOr("bossxp", 0);
      if ((seen & (1L << key)) != 0) xp *= REPEAT_SHARE;
      else data(p).putLong("bossxp", seen | (1L << key));
    } else {
      xp *= window(level(p), victim.level().dimension());
      if (Veil.eclipsed(victim)) xp *= 1.5;
      if (cheapSpawn(victim)) xp *= .1;
      xp *= saturation(p);
    }
    gainXp(p, Math.max(1, (int) Math.round(xp)));
  }

  /**
   * Each dimension is worth the most while a player is the level it was made for, and fades to a
   * tenth afterwards, so the road keeps leading outward: the Overworld teaches up to about level 35,
   * the Nether (worth more) to 55, the End (worth double) to 70, and Gehena never fades.
   */
  static double window(int level, net.minecraft.resources.ResourceKey<net.minecraft.world.level.Level> dim) {
    // Gehena's monsters carry 8 to 16 times the health of the tables, so each kill there counts for less.
    if (dim == Gehena.KEY) return .4;
    double from = 18, to = 40, bonus = 1;
    if (dim == net.minecraft.world.level.Level.NETHER) {
      from = 25; to = 60; bonus = 1.5;
    } else if (dim == net.minecraft.world.level.Level.END) {
      from = 40; to = 75; bonus = 2;
    }
    return bonus * Math.clamp(1 - (level - from) / (to - from), .25, 1);
  }

  static boolean take(ServerPlayer p, int id) {
    if (id <= 0 || id >= NODES.size() || get(p, "path") == 0) return false;
    if (Bloodline.line(p) < 0) {
      Noctis.schoolless(p);
      return false;
    }
    long[] bits = bits(p);
    if (has(bits, id) || points(p) <= 0) return false;
    boolean touches = false;
    for (int n : LINKS.get(id)) touches |= has(bits, n);
    if (!touches || level(p) < gate(p, id)) return false;
    for (int r : req(id)) if (!has(bits, r)) return false;
    var tiers = totals(p).tier;
    bits[id >> 6] |= 1L << (id & 63);
    data(p).putLongArray("web", bits);
    if (TALENT_OF.containsKey(id)) put(p, "tree", talents(bits));
    if (SLOT_OF.containsKey(id)) Arts.sync(p);
    var now = totals(p).tier;
    for (int s = 0; s < 6; s++)
      if (now[s] > tiers[s]) say(p, T.tr("§6Calling awakened • %s: %s", T.tr(SPOKES[s]), T.tr(Callings.name(s, now[s]))));
    p.level().playSound(null, p.blockPosition(), Sounds.get("ui.web_take"), SoundSource.PLAYERS, .7f, 1);
    if (NODES.get(id).kind == Kind.KEYSTONE) Deeds.award(p, "keystone");
    apply(p);
    sync(p);
    return true;
  }

  /** Sets a node without paying or walking a path (tests and operators). */
  static void grant(ServerPlayer p, int id) {
    long[] bits = bits(p);
    bits[id >> 6] |= 1L << (id & 63);
    data(p).putLongArray("web", bits);
    put(p, "tree", talents(bits));
    Arts.sync(p);
  }

  /** Every sworn character owns the pact's innate form from the first minute: its node comes free (the extra start point pays for it). */
  static void grantInnate(ServerPlayer p) {
    int pact = get(p, "path"), line = Bloodline.line(p);
    if (pact < 1 || pact > 3 || line < 0) return;
    int innate = Arts.index(Forms.INNATE[pact]);
    int[] slots = arts(pact, line);
    for (int k = 0; k < SLOTS; k++) if (slots[k] == innate) grant(p, SLOT_NODE[k]);
  }

  /** Ticks to wait between respecs: a few seconds while the character is learning (Blood Level 10 or less), then a minute that grows by six seconds a level, ten minutes at the cap. */
  static int respecCooldown(int level) {
    return level <= 10 ? 100 : Math.min(12000, 1200 + 120 * (level - 10));
  }

  static void reset(ServerPlayer p) {
    data(p).putLongArray("web", new long[] {1});
    put(p, "tree", 0);
    grantInnate(p);
    Arts.sync(p);
    apply(p);
    sync(p);
  }

  // ------------------------------------------------------------------ effects

  /** Everything a set of nodes gives, summed once: the stat totals, the nodes taken on each spoke and the tier of each Calling. */
  record Totals(long[] bits, double[] stat, int[] spoke, int[] tier) {}

  private static final java.util.Map<java.util.UUID, Totals> TOTALS = new java.util.concurrent.ConcurrentHashMap<>();

  /** Totals of a set of nodes, not cached (the screen uses it for the nodes the server synced). */
  static Totals totals(long[] bits) {
    var stat = new double[Stat.values().length];
    var spoke = new int[6];
    for (var n : NODES) {
      if (!has(bits, n.id)) continue;
      for (int i = 0; i < n.stats.length; i++) stat[n.stats[i].ordinal()] += n.values[i];
      if (n.spoke >= 0 && n.spoke < 6 && (n.kind == Kind.MINOR || n.kind == Kind.NOTABLE || n.kind == Kind.KEYSTONE || n.kind == Kind.BOON)) spoke[n.spoke]++;
    }
    var tier = new int[6];
    for (int s = 0; s < 6; s++) tier[s] = Callings.tierOf(spoke[s]);
    return new Totals(bits, stat, spoke, tier);
  }

  /** Totals of a player, kept until the nodes change: a hit reads half a dozen stats. */
  static Totals totals(Player p) {
    long[] bits = bits(p);
    var t = TOTALS.get(p.getUUID());
    if (t != null && java.util.Arrays.equals(t.bits, bits)) return t;
    t = totals(bits);
    TOTALS.put(p.getUUID(), t);
    return t;
  }

  static double stat(Player p, Stat stat) {
    double v = totals(p).stat[stat.ordinal()];
    if (!(p instanceof ServerPlayer)) return v;
    double extra = Progress.bonus(p, stat);
    if (extra != 0) v = Math.max(0, v + extra); // a doctrine that takes cannot take a stat under zero
    return switch (stat) {
      case KNOCKBACK -> v + Callings.knockback(p);
      case ARMOR -> Callings.armor(p, v);
      case SPEED -> v + Callings.speed(p);
      case LIFESTEAL -> v + Callings.lifesteal(p);
      case COOLDOWN -> v + Callings.cooldown(p);
      case ENERGY_REGEN -> v + Callings.energy(p);
      case CRIT_CHANCE -> v + Callings.crit(p);
      default -> v;
    };
  }

  static boolean keystone(Player p, int spoke) {
    return has(bits(p), KEY[spoke]);
  }

  static void apply(ServerPlayer p) {
    var add = AttributeModifier.Operation.ADD_VALUE;
    var mul = AttributeModifier.Operation.ADD_MULTIPLIED_BASE;
    boolean bound = get(p, "path") != 0;
    float before = p.getMaxHealth();
    Bloodline.modifier(p, Attributes.MAX_HEALTH, "web_health", bound ? stat(p, Stat.HEALTH) : 0, add);
    Bloodline.modifier(p, Attributes.ARMOR, "web_armor", bound ? stat(p, Stat.ARMOR) : 0, add);
    Bloodline.modifier(p, Attributes.ARMOR_TOUGHNESS, "web_toughness", bound ? stat(p, Stat.TOUGHNESS) : 0, add);
    Bloodline.modifier(p, Attributes.MOVEMENT_SPEED, "web_speed",
        bound ? stat(p, Stat.SPEED) / 100 - (keystone(p, 4) ? .1 : 0) : 0, mul);
    Bloodline.modifier(p, Attributes.ATTACK_SPEED, "web_haste", bound ? stat(p, Stat.ATTACK_SPEED) / 100 : 0, mul);
    Bloodline.modifier(p, Attributes.ATTACK_DAMAGE, "web_might", bound ? stat(p, Stat.DAMAGE) / 100 : 0, mul);
    Bloodline.modifier(p, Attributes.KNOCKBACK_RESISTANCE, "web_anchor", bound ? Math.min(1, stat(p, Stat.KNOCKBACK) / 100) : 0, add);
    if (p.getMaxHealth() < before && p.getHealth() > p.getMaxHealth()) p.setHealth(p.getMaxHealth());
  }

  static void init() {
    var bus = NeoForge.EVENT_BUS;
    bus.addListener(net.neoforged.neoforge.event.tick.PlayerTickEvent.Post.class, Perf.w("Web.tick", Web::tick));
    bus.addListener(Web::outgoing);
    bus.addListener(Web::incoming);
    bus.addListener(Web::dealt);
    bus.addListener((net.neoforged.neoforge.event.entity.player.PlayerEvent.PlayerLoggedOutEvent e) -> TOTALS.remove(e.getEntity().getUUID()));
  }

  static net.minecraft.core.Holder<net.minecraft.world.effect.MobEffect> effect(String id) {
    return net.minecraft.core.registries.BuiltInRegistries.MOB_EFFECT
        .get(net.minecraft.resources.Identifier.parse(id)).map(h -> (net.minecraft.core.Holder<net.minecraft.world.effect.MobEffect>) h).orElse(null);
  }

  /** Refreshes every boon the player owns. */
  static void boons(ServerPlayer p) {
    long[] bits = bits(p);
    for (var entry : BOONS.entrySet()) {
      if (!has(bits, entry.getKey())) continue;
      var holder = effect(boonEffect(entry.getValue(), get(p, "path")));
      if (holder != null)
        p.addEffect(new net.minecraft.world.effect.MobEffectInstance(holder, holder.value() == net.minecraft.world.effect.MobEffects.NIGHT_VISION.value() ? 400 : 60, entry.getValue().amp(), true, false, true));
    }
  }

  static void tick(PlayerTickEvent.Post e) {
    if (!(e.getEntity() instanceof ServerPlayer p) || get(p, "path") == 0) return;
    if (p.tickCount % 20 == 9) {
      apply(p);
      boons(p);
      double regen = Callings.regen(p, stat(p, Stat.REGEN));
      if (regen > 0 && p.getHealth() < p.getMaxHealth()) p.heal((float) regen);
    }
    if (keystone(p, 0) && p.getHealth() < p.getMaxHealth() * .2f && !active(p, "undying")) {
      p.heal(p.getMaxHealth() * .3f);
      data(p).putLong("undying", now(p) + 1200);
      p.level().sendParticles(ParticleTypes.TOTEM_OF_UNDYING, p.getX(), p.getY() + 1, p.getZ(), 30, .4, .6, .4, .3);
      say(p, T.tr("§cUndying Blood"));
    }
  }

  /** Arts mark the moment they strike so Art Power applies only to them. */
  static void casting(ServerPlayer p) {
    data(p).putLong("artcast", now(p));
  }

  static void outgoing(LivingIncomingDamageEvent e) {
    if (!(e.getSource().getEntity() instanceof ServerPlayer p) || get(p, "path") == 0) return;
    var target = e.getEntity();
    float amount = e.getAmount();
    boolean ranged = e.getSource().is(net.minecraft.tags.DamageTypeTags.IS_PROJECTILE) || e.getSource().getDirectEntity() != p;
    boolean art = data(p).getLongOr("artcast", -1) == now(p);
    if (art) amount *= 1 + stat(p, Stat.ART_POWER) / 100;
    else if (ranged) amount *= 1 + stat(p, Stat.RANGED) / 100;
    double chance = stat(p, Stat.CRIT_CHANCE) / 100 + Might.critChance(p);
    boolean crit = p.getRandom().nextDouble() < chance || keystone(p, 2) && ranged && p.distanceTo(target) > 12;
    if (crit) {
      amount *= 1.5f + (float) (stat(p, Stat.CRIT_DAMAGE) / 100 + Might.critDamage(p));
      p.level().sendParticles(ParticleTypes.CRIT, target.getX(), target.getEyeY(), target.getZ(), 10, .3, .3, .3, .3);
    }
    if (keystone(p, 1) && target.getHealth() < target.getMaxHealth() * .3f) amount *= 1.5f;
    amount = Callings.damage(p, target, amount, art, ranged, crit);
    e.setAmount(amount);
  }

  static void incoming(LivingIncomingDamageEvent e) {
    if (!(e.getEntity() instanceof ServerPlayer p) || get(p, "path") == 0) return;
    float amount = e.getAmount();
    if (keystone(p, 4)) amount *= .75f;
    e.setAmount(Callings.taken(p, e.getSource(), amount));
  }

  static void dealt(LivingDamageEvent.Post e) {
    if (!(e.getSource().getEntity() instanceof ServerPlayer p) || e.getHealthDamage() <= 0 || get(p, "path") == 0) return;
    double steal = stat(p, Stat.LIFESTEAL) / 100 + (active(p, "bloodrush") ? .15 : 0);
    if (steal > 0) p.heal((float) (e.getHealthDamage() * steal));
  }

  static void killed(ServerPlayer p) {
    Callings.killed(p);
    if (keystone(p, 5)) {
      data(p).putLong("bloodrush", now(p) + 80);
      buff(p, MobEffects.SPEED, 80, 1);
    }
  }

  static int capacity(Player p) {
    return (int) stat(p, Stat.ENERGY_CAP);
  }

  static int energy(Player p, int n) {
    return n > 0 ? (int) Math.round(n * (1 + stat(p, Stat.ENERGY_REGEN) / 100)) : n;
  }

  static double cooldown(Player p) {
    return Math.max(.5, 1 - stat(p, Stat.COOLDOWN) / 100);
  }

  // ------------------------------------------------------------------ network

  record Sync(int level, int xp, int need, long[] bits, int bonus) implements CustomPacketPayload {
    /** Points that feats and Renown ranks paid on top of the levels (see {@link Progress}); a client counts them with the rest. */
    Sync(int level, int xp, int need, long[] bits) {
      this(level, xp, need, bits, 0);
    }

    static final Type<Sync> TYPE = new Type<>(Identifier.fromNamespaceAndPath("noctis", "web"));
    static final StreamCodec<FriendlyByteBuf, Sync> CODEC =
        StreamCodec.of(
            (b, s) -> {
              b.writeVarInt(s.level);
              b.writeVarInt(s.xp);
              b.writeVarInt(s.need);
              b.writeLongArray(s.bits);
              b.writeVarInt(s.bonus);
            },
            b -> new Sync(b.readVarInt(), b.readVarInt(), b.readVarInt(), b.readLongArray(), b.readVarInt()));

    public Type<Sync> type() {
      return TYPE;
    }

    int points() {
      int n = 0;
      for (long x : bits) n += Long.bitCount(x);
      return earned(level) + bonus - (n - 1);
    }
  }

  static void sync(ServerPlayer p) {
    Arts.sync(p);
    if (p.connection != null && p.connection.hasChannel(Sync.TYPE))
      Perf.send(p, new Sync(level(p), get(p, "bxp"), need(level(p)), bits(p), Progress.bonusPoints(p)));
  }
}
