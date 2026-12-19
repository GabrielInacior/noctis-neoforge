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
import net.neoforged.neoforge.network.PacketDistributor;

/**
 * The Blood Web: a large passive constellation that works as the RPG attribute system. Blood
 * Level rises from every kill up to 100 and each level is one point. Nodes connect outward from
 * the Origin; a node can be taken when it touches a node already taken. Six spokes, each with
 * minor nodes, named notables and a keystone at the rim, joined by rings so builds can mix.
 */
final class Web {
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
      this.minor = minor;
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

  record Node(int id, Kind kind, String name, float x, float y, Stat[] stats, double[] values, int spoke, String info) {}

  static final List<Node> NODES = new ArrayList<>();
  static final List<int[]> EDGES = new ArrayList<>();
  static final List<Set<Integer>> LINKS = new ArrayList<>();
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
  /** Radius added to every outer node so the pact core fits around the Origin. */
  static final int CORE = 130;
  /** Talent index (0..19, a bit of "tree") of each TALENT or ACTIVE node. */
  static final java.util.Map<Integer, Integer> TALENT_OF = new java.util.HashMap<>();
  /** Art slot (0..23) of each ART node; SLOT_NODE is the reverse. */
  static final java.util.Map<Integer, Integer> SLOT_OF = new java.util.HashMap<>();
  /** Art slots on each spoke, shallow to deep, and the total across the six spokes. */
  static final int PER = 5, SLOTS = 6 * PER;
  static final int[] SLOT_NODE = new int[SLOTS];
  /** Blood Level each core node needs. Art nodes need the art's own level. */
  static final java.util.Map<Integer, Integer> GATE = new java.util.HashMap<>();
  /** Art slots per spoke, from shallow to deep: radius in rings and angle from the spoke. */
  static final double[][] ART_SPOTS = {{3.2, -10}, {4.8, 13}, {7.5, -12}, {9.8, -28}, {11.6, 14}};

  /** Distance from the Origin to the farthest node, plus a margin: the most the map can be dragged. */
  static double radius() {
    double r = 0;
    for (var n : NODES) r = Math.max(r, Math.hypot(n.x(), n.y()));
    return r + 70;
  }

  static final int MAX_LEVEL = 100;
  static int[] KEY = new int[6];

  static {
    add(Kind.ORIGIN, T.n("Origin"), 0, 0, new Stat[0], new double[0], -1, T.n("Where every bloodline begins."));
    int[][] path = new int[6][12];
    for (int s = 0; s < 6; s++) {
      double angle = Math.toRadians(-90 + s * 60);
      int prev = 0;
      for (int r = 1; r <= 11; r++) {
        float x = (float) (Math.cos(angle) * r * 34), y = (float) (Math.sin(angle) * r * 34);
        int id;
        if (r == 11) {
          id = add(Kind.KEYSTONE, KEYSTONES[s], x, y, new Stat[0], new double[0], s, KEYSTONE_INFO[s]);
          KEY[s] = id;
        } else if (r == 4 || r == 8) {
          var t = THEME[s];
          id = add(Kind.NOTABLE, NOTABLES[s][r == 4 ? 0 : 1], x, y, new Stat[] {t[0], t[1]},
              new double[] {t[0].minor * 3, t[1].minor * 3}, s, null);
        } else {
          var stat = THEME[s][r % 4];
          id = add(Kind.MINOR, null, x, y, new Stat[] {stat}, new double[] {stat.minor}, s, null);
        }
        link(prev, id);
        path[s][r] = id;
        prev = id;
      }
      // Side branches: three-node forks that end in a notable.
      int fork = 2;
      for (int f : new int[] {2, 5, 7}) {
        int side = f == 5 ? -1 : 1;
        int last = path[s][f];
        for (int k = 1; k <= 3; k++) {
          // Stay between the connector rings. Preserve node IDs and all save bits.
          double offset = f == 2 ? 8 + 11*k : f == 5 ? 10*k : 1 + 8*k;
          double a = angle + side * Math.toRadians(offset);
          double rr = (f == 2 ? (k==2 ? 1.25 : 2.09) : f == 5 ? 5.25-.38*k : 7.05+.3*k) * 34;
          float x = (float) (Math.cos(a) * rr), y = (float) (Math.sin(a) * rr);
          int id;
          if (k == 3) {
            var t = THEME[s];
            Stat one = t[(fork + 1) % 4], two = t[(fork + 3) % 4];
            id = add(Kind.NOTABLE, NOTABLES[s][fork], x, y, new Stat[] {one, two},
                new double[] {one.minor * 3, two.minor * 3}, s, null);
          } else {
            var stat = THEME[s][(f + k) % 4];
            id = add(Kind.MINOR, null, x, y, new Stat[] {stat}, new double[] {stat.minor}, s, null);
          }
          link(last, id);
          last = id;
        }
        fork++;
      }
    }
    // Boons: two branches near the rim of every spoke, each ending in a permanent effect.
    for (int s = 0; s < 6; s++) {
      for (int side : new int[] {-1, 1}) {
        double a = Math.toRadians(-90 + s * 60) + side * Math.toRadians(11);
        float x = (float) (Math.cos(a) * 10.4 * 34), y = (float) (Math.sin(a) * 10.4 * 34);
        var boon = SPOKE_BOONS[s][side < 0 ? 0 : 1];
        int id = add(Kind.BOON, boon.name(), x, y, new Stat[0], new double[0], s, T.n("Permanent effect"));
        BOONS.put(id, boon);
        link(path[s][9], id);
      }
    }
    // Rings join neighbouring spokes so hybrid builds are possible.
    for (int s = 0; s < 6; s++) {
      int n = (s + 1) % 6;
      for (int r : new int[] {3, 6, 9}) {
        double a0 = Math.toRadians(-90 + s * 60), a1 = Math.toRadians(-90 + (s + 1) * 60);
        int last = path[s][r];
        for (int k = 1; k <= 2; k++) {
          double a = a0 + (a1 - a0) * k / 3.0;
          float x = (float) (Math.cos(a) * r * 34), y = (float) (Math.sin(a) * r * 34);
          var stat = k == 1 ? THEME[s][r % 4] : THEME[n][r % 4];
          int id = add(Kind.MINOR, null, x, y, new Stat[] {stat}, new double[] {stat.minor}, k == 1 ? s : n, null);
          link(last, id);
          last = id;
        }
        link(last, path[n][r]);
      }
    }
    core(path);
  }

  // ------------------------------------------------------------------ the pact core and arts

  static void core(int[][] path) {
    // 1. Push the constellation outward: every outer node keeps its angle and gains CORE.
    for (int i = 1; i < NODES.size(); i++) {
      var n = NODES.get(i);
      double r = Math.hypot(n.x, n.y), k = (r + CORE) / r;
      NODES.set(i, new Node(n.id, n.kind, n.name, (float) (n.x * k), (float) (n.y * k), n.stats, n.values, n.spoke, n.info));
    }
    // 2. The Origin no longer touches the spokes directly; the core sits between them.
    for (int s = 0; s < 6; s++) unlink(0, path[s][1]);
    // 3. Inner ring: the eight pact talents.
    int[] inner = new int[8];
    for (int i = 0; i < 8; i++) {
      double a = Math.toRadians(-90 + 22.5 + 45 * i);
      inner[i] = add(Kind.TALENT, null, (float) (Math.cos(a) * 48), (float) (Math.sin(a) * 48), new Stat[0], new double[0], -1, null);
      TALENT_OF.put(inner[i], i);
      GATE.put(inner[i], 1);
      link(0, inner[i]);
    }
    // 4. Outer core ring: the four innate powers, each followed by its upgrade, and four general talents.
    int[] ring = new int[12];
    for (int j = 0; j < 12; j++) {
      double deg = -90 + 15 + 30 * j, a = Math.toRadians(deg);
      int q = j / 3, role = j % 3, talent = role == 0 ? 8 + q : role == 1 ? 16 + q : 12 + q;
      ring[j] = add(role == 0 ? Kind.ACTIVE : Kind.TALENT, null, (float) (Math.cos(a) * 96), (float) (Math.sin(a) * 96), new Stat[0], new double[0], -1, null);
      TALENT_OF.put(ring[j], talent);
      GATE.put(ring[j], role == 0 ? new int[] {3, 8, 14, 20}[q] : role == 1 ? 25 : 10);
      if (role == 1) link(ring[j - 1], ring[j]);
      else link(inner[(int) Math.floorMod(Math.round((deg + 90 - 22.5) / 45), 8)], ring[j]);
    }
    // 5. Each spoke starts from the two core nodes beside it.
    for (int s = 0; s < 6; s++) {
      double deg = -90 + s * 60;
      for (int j = 0; j < 12; j++) {
        double d = Math.abs(((-90 + 15 + 30 * j) - deg + 540) % 360 - 180);
        if (d < 16) link(ring[j], path[s][1]);
      }
    }
    // 6. Art slots: four per spoke, deeper ones further out, each tied to its nearest node.
    int outer = NODES.size();
    for (int s = 0; s < 6; s++)
      for (int d = 0; d < PER; d++) {
        double a = Math.toRadians(-90 + s * 60 + ART_SPOTS[d][1]), r = ART_SPOTS[d][0] * 34 + CORE;
        float x = (float) (Math.cos(a) * r), y = (float) (Math.sin(a) * r);
        int best = -1;
        double dist = Double.MAX_VALUE;
        for (int i = 1; i < outer; i++) {
          var n = NODES.get(i);
          if (n.kind == Kind.TALENT || n.kind == Kind.ACTIVE) continue;
          double dd = Math.hypot(n.x - x, n.y - y);
          if (dd < dist) {
            dist = dd;
            best = i;
          }
        }
        int id = add(Kind.ART, null, x, y, new Stat[0], new double[0], s, null);
        SLOT_OF.put(id, s * PER + d);
        SLOT_NODE[s * PER + d] = id;
        link(best, id);
      }
  }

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

  static final java.util.Map<Integer, int[]> ASSIGN = new java.util.HashMap<>();

  /**
   * Which art each of the 24 slots holds for a pact and bloodline: every art goes to the spoke of
   * its playstyle (overflowing to the nearest spoke with room), cheaper arts nearer the core.
   * Slots stay -1 when the player has not sworn a bloodline.
   */
  static int[] arts(int pact, int line) {
    return ASSIGN.computeIfAbsent(pact * 32 + line + 1, key -> {
      int[] out = new int[SLOTS];
      java.util.Arrays.fill(out, -1);
      if (pact <= 0) return out;
      // Pact arts always sit at depths 0 and 2 of a spoke and bloodline arts at 1 and 3, so an art
      // learned before the Oath keeps its seal afterwards.
      place(out, Arts.of(pact).stream().filter(a -> a.line() < 0).toList(), new int[] {0, 2, 4});
      if (line >= 0) place(out, Arts.of(pact, line).stream().filter(a -> a.line() >= 0).toList(), new int[] {1, 3});
      return out;
    });
  }

  static void place(int[] out, List<Arts.Art> arts, int[] depths) {
    var list = new ArrayList<>(arts);
    list.sort(java.util.Comparator.comparingInt(Arts.Art::level).thenComparing(Arts.Art::id));
    var bySpoke = new ArrayList<List<Arts.Art>>();
    for (int s = 0; s < 6; s++) bySpoke.add(new ArrayList<>());
    for (var art : list) {
      int want = style(art);
      for (int step = 0; step < 6; step++) {
        int s = Math.floorMod(want + (step % 2 == 0 ? step / 2 : -(step + 1) / 2), 6);
        if (bySpoke.get(s).size() < depths.length) {
          bySpoke.get(s).add(art);
          break;
        }
      }
    }
    for (int s = 0; s < 6; s++) {
      var here = bySpoke.get(s);
      here.sort(java.util.Comparator.comparingInt(Arts.Art::level));
      for (int d = 0; d < here.size(); d++) out[s * PER + depths[d]] = Arts.ALL.indexOf(here.get(d));
    }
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
    if (SLOT_OF.containsKey(node)) {
      int art = artOf(node, get(p, "path"), Bloodline.line(p));
      return art < 0 ? Integer.MAX_VALUE : Arts.ALL.get(art).level();
    }
    return GATE.getOrDefault(node, 1);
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

  static int add(Kind kind, String name, float x, float y, Stat[] stats, double[] values, int spoke, String info) {
    int id = NODES.size();
    NODES.add(new Node(id, kind, name, x, y, stats, values, spoke, info));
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

  /** Points to spend: one per Blood Level and one more every second level. */
  static int earned(int level) {
    return START_POINTS + level + level / 2;
  }

  /** A bound player begins with a few points already, so the web is open from the first minute. */
  static final int START_POINTS = 4;

  static int points(Player p) {
    return earned(level(p)) - spent(bits(p));
  }

  static void gainXp(ServerPlayer p, int xp) {
    if (get(p, "path") == 0 || level(p) >= MAX_LEVEL) return;
    int total = get(p, "bxp") + xp, level = level(p);
    boolean up = false;
    while (level < MAX_LEVEL && total >= need(level)) {
      total -= need(level);
      level++;
      up = true;
    }
    put(p, "bxp", total);
    put(p, "blevel", level);
    if (up) {
      say(p, T.tr("§c✦ Blood Level %s §7• A point waits in the Blood Web (J)", level));
      p.level().playSound(null, p.blockPosition(), Sounds.get("level.up"), SoundSource.PLAYERS, 1, 1);
      p.level().sendParticles(ParticleTypes.DAMAGE_INDICATOR, p.getX(), p.getY() + 1, p.getZ(), 20, .4, .6, .4, .1);
      if (level >= 50) Deeds.award(p, "blood_50");
      milestone(p, level);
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
      case Noctis.STAGE_3 -> T.n("§6Your blood is ripe • Defeat the three Sovereigns to ascend to Stage III");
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
    double xp = Math.max(3, victim.getMaxHealth() / 2);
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
    bits[id >> 6] |= 1L << (id & 63);
    data(p).putLongArray("web", bits);
    if (TALENT_OF.containsKey(id)) put(p, "tree", talents(bits));
    if (SLOT_OF.containsKey(id)) Arts.sync(p);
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

  static void reset(ServerPlayer p) {
    data(p).putLongArray("web", new long[] {1});
    put(p, "tree", 0);
    grantInnate(p);
    Arts.sync(p);
    apply(p);
    sync(p);
  }

  // ------------------------------------------------------------------ effects

  static double stat(Player p, Stat stat) {
    long[] bits = bits(p);
    double sum = 0;
    for (var n : NODES)
      if (has(bits, n.id))
        for (int i = 0; i < n.stats.length; i++) if (n.stats[i] == stat) sum += n.values[i];
    return sum;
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
    bus.addListener(Web::tick);
    bus.addListener(Web::outgoing);
    bus.addListener(Web::incoming);
    bus.addListener(Web::dealt);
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
      double regen = stat(p, Stat.REGEN);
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
    double chance = stat(p, Stat.CRIT_CHANCE) / 100;
    boolean crit = p.getRandom().nextDouble() < chance || keystone(p, 2) && ranged && p.distanceTo(target) > 12;
    if (crit) {
      amount *= 1.5f + stat(p, Stat.CRIT_DAMAGE) / 100;
      p.level().sendParticles(ParticleTypes.CRIT, target.getX(), target.getEyeY(), target.getZ(), 10, .3, .3, .3, .3);
    }
    if (keystone(p, 1) && target.getHealth() < target.getMaxHealth() * .3f) amount *= 1.5f;
    e.setAmount(amount);
  }

  static void incoming(LivingIncomingDamageEvent e) {
    if (e.getEntity() instanceof ServerPlayer p && keystone(p, 4)) e.setAmount(e.getAmount() * .75f);
  }

  static void dealt(LivingDamageEvent.Post e) {
    if (!(e.getSource().getEntity() instanceof ServerPlayer p) || e.getHealthDamage() <= 0 || get(p, "path") == 0) return;
    double steal = stat(p, Stat.LIFESTEAL) / 100 + (active(p, "bloodrush") ? .15 : 0);
    if (steal > 0) p.heal((float) (e.getHealthDamage() * steal));
  }

  static void killed(ServerPlayer p) {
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

  record Sync(int level, int xp, int need, long[] bits) implements CustomPacketPayload {
    static final Type<Sync> TYPE = new Type<>(Identifier.fromNamespaceAndPath("noctis", "web"));
    static final StreamCodec<FriendlyByteBuf, Sync> CODEC =
        StreamCodec.of(
            (b, s) -> {
              b.writeVarInt(s.level);
              b.writeVarInt(s.xp);
              b.writeVarInt(s.need);
              b.writeLongArray(s.bits);
            },
            b -> new Sync(b.readVarInt(), b.readVarInt(), b.readVarInt(), b.readLongArray()));

    public Type<Sync> type() {
      return TYPE;
    }

    int points() {
      int n = 0;
      for (long x : bits) n += Long.bitCount(x);
      return earned(level) - (n - 1);
    }
  }

  static void sync(ServerPlayer p) {
    Arts.sync(p);
    if (p.connection != null && p.connection.hasChannel(Sync.TYPE))
      PacketDistributor.sendToPlayer(p, new Sync(level(p), get(p, "bxp"), need(level(p)), bits(p)));
  }
}
