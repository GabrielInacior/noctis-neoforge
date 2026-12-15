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
    HEALTH("Max Health", 2, ""), DAMAGE("Melee Damage", 4, "%"), RANGED("Ranged Damage", 5, "%"),
    CRIT_CHANCE("Critical Chance", 2, "%"), CRIT_DAMAGE("Critical Damage", 8, "%"),
    ARMOR("Armor", 1.5, ""), TOUGHNESS("Armor Toughness", 1, ""), SPEED("Movement Speed", 2, "%"),
    ATTACK_SPEED("Attack Speed", 3, "%"), LIFESTEAL("Lifesteal", 1, "%"),
    ENERGY_CAP("Energy Capacity", 6, ""), ENERGY_REGEN("Energy Gain", 6, "%"),
    ART_POWER("Art Power", 6, "%"), COOLDOWN("Cooldown Recovery", 3, "%"),
    REGEN("Health Regeneration", .1, "/s"), KNOCKBACK("Knockback Resistance", 4, "%");

    final String label, unit;
    final double minor;

    Stat(String label, double minor, String unit) {
      this.label = label;
      this.minor = minor;
      this.unit = unit;
    }
  }

  enum Kind { ORIGIN, MINOR, NOTABLE, KEYSTONE, BOON }

  /**
   * Boon nodes grant a permanent effect. effects[0] applies to every pact unless the pact's own
   * entry (index 1..3) is set, so the same node can be Sunshield for a vampire and Fire
   * Resistance for a hunter. Amplifier 0 means level I.
   */
  record Boon(String name, String[] effects, int amp) {}

  static final java.util.Map<Integer, Boon> BOONS = new java.util.HashMap<>();
  static final Boon[][] SPOKE_BOONS = {
    {new Boon("Undying Pulse", new String[] {"minecraft:regeneration", null, null, null}, 0),
     new Boon("Lifeblood", new String[] {"minecraft:health_boost", "noctis:crimson_vigor", "noctis:wildheart", "minecraft:health_boost"}, 0)},
    {new Boon("Iron Sinew", new String[] {"minecraft:strength", null, null, null}, 0),
     new Boon("Inner Beast", new String[] {"minecraft:strength", "noctis:bloodlust", "noctis:beast_strength", "noctis:stormheart"}, 0)},
    {new Boon("Night Eyes", new String[] {"minecraft:night_vision", null, null, "noctis:owlsight"}, 0),
     new Boon("Quick Hands", new String[] {"minecraft:haste", null, "noctis:moonfury", null}, 0)},
    {new Boon("Sun's Denial", new String[] {"minecraft:fire_resistance", "noctis:sunshield", "minecraft:fire_resistance", "minecraft:fire_resistance"}, 0),
     new Boon("Deep Lungs", new String[] {"minecraft:water_breathing", null, null, "noctis:garlic_ward"}, 0)},
    {new Boon("Ward", new String[] {"minecraft:resistance", null, "noctis:barkskin", null}, 0),
     new Boon("Unburnt", new String[] {"minecraft:fire_resistance", null, null, null}, 0)},
    {new Boon("Fleet", new String[] {"minecraft:speed", null, null, null}, 0),
     new Boon("Light Step", new String[] {"minecraft:jump_boost", "noctis:mistform", "minecraft:jump_boost", "minecraft:slow_falling"}, 0)}
  };

  static String boonEffect(Boon b, int pact) {
    return pact >= 1 && pact <= 3 && b.effects[pact] != null ? b.effects[pact] : b.effects[0];
  }

  record Node(int id, Kind kind, String name, float x, float y, Stat[] stats, double[] values, int spoke, String info) {}

  static final List<Node> NODES = new ArrayList<>();
  static final List<int[]> EDGES = new ArrayList<>();
  static final List<Set<Integer>> LINKS = new ArrayList<>();
  static final String[] SPOKES = {"Vitality", "Might", "Precision", "Arcana", "Guard", "Shadow"};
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
    {"Thick Blood", "Ancient Heart", "Iron Veins", "Deathless", "Red Harvest", "Old Wounds"},
    {"Brutality", "Butcher's Rhythm", "Heavy Hand", "Bloodlust", "Cleaver", "Ruin"},
    {"Steady Aim", "Eagle Eye", "Silver Rain", "Long Shadow", "Killshot", "Hawk's Patience"},
    {"Sanguine Font", "Old Words", "Deep Well", "Black Litany", "Hex Weaver", "Echoes"},
    {"Bulwark", "Ward of Iron", "Stone Skin", "Unyielding", "Rampart", "Oathplate"},
    {"Night Runner", "Leech", "Swift Death", "Gloaming", "Quickening", "Fang and Flight"}
  };
  static final String[] KEYSTONES = {"Undying Blood", "Executioner", "Deadeye", "Overflow", "Iron Covenant", "Bloodrush"};
  static final String[] KEYSTONE_INFO = {
    "Falling below 20% health restores 30% of it. Once a minute.",
    "Deal 50% more damage to creatures below 30% health.",
    "Ranged hits beyond 12 blocks always strike critically.",
    "When energy runs short, arts spend 1 health per 2 energy instead.",
    "Take 25% less damage. 10% slower.",
    "Kills grant Speed II and 15% lifesteal for 4 seconds."
  };
  static final int MAX_LEVEL = 100;
  static int[] KEY = new int[6];

  static {
    add(Kind.ORIGIN, "Origin", 0, 0, new Stat[0], new double[0], -1, "Where every bloodline begins.");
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
        int id = add(Kind.BOON, boon.name(), x, y, new Stat[0], new double[0], s, "Permanent effect");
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
    return 20 + level * 6 + level * level / 8;
  }

  static int spent(long[] bits) {
    int n = 0;
    for (long b : bits) n += Long.bitCount(b);
    return n - 1;
  }

  static int points(Player p) {
    return level(p) - spent(bits(p));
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
      say(p, "§c✦ Blood Level " + level + " §7• A point waits in the Blood Web (J)");
      p.level().playSound(null, p.blockPosition(), Sounds.get("level.up"), SoundSource.PLAYERS, 1, 1);
      p.level().sendParticles(ParticleTypes.DAMAGE_INDICATOR, p.getX(), p.getY() + 1, p.getZ(), 20, .4, .6, .4, .1);
      if (level >= 50) Deeds.award(p, "blood_50");
    }
    sync(p);
  }

  /** Experience for a kill scales with the victim's toughness. */
  static void kill(ServerPlayer p, LivingEntity victim) {
    int xp = (int) Math.max(3, victim.getMaxHealth() / 2);
    if (Dread.BOSS.get() == victim.getType()) xp *= 6;
    else if (Sovereigns.boss(victim) > 0) xp *= 5;
    else if (Veil.eclipsed(victim)) xp *= 2;
    gainXp(p, xp);
  }

  static boolean take(ServerPlayer p, int id) {
    if (id <= 0 || id >= NODES.size() || get(p, "path") == 0) return false;
    long[] bits = bits(p);
    if (has(bits, id) || points(p) <= 0) return false;
    boolean touches = false;
    for (int n : LINKS.get(id)) touches |= has(bits, n);
    if (!touches) return false;
    bits[id >> 6] |= 1L << (id & 63);
    data(p).putLongArray("web", bits);
    if (NODES.get(id).kind == Kind.KEYSTONE) Deeds.award(p, "keystone");
    apply(p);
    sync(p);
    return true;
  }

  static void reset(ServerPlayer p) {
    data(p).putLongArray("web", new long[] {1});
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
      say(p, "§cUndying Blood");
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
    if (!(e.getSource().getEntity() instanceof ServerPlayer p) || e.getNewDamage() <= 0 || get(p, "path") == 0) return;
    double steal = stat(p, Stat.LIFESTEAL) / 100 + (active(p, "bloodrush") ? .15 : 0);
    if (steal > 0) p.heal((float) (e.getNewDamage() * steal));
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
      return level - (n - 1);
    }
  }

  static void sync(ServerPlayer p) {
    Arts.sync(p);
    if (p.connection != null && p.connection.hasChannel(Sync.TYPE))
      PacketDistributor.sendToPlayer(p, new Sync(level(p), get(p, "bxp"), need(level(p)), bits(p)));
  }
}
