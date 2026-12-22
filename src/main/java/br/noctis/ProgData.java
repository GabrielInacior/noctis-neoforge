package br.noctis;

import com.google.gson.JsonArray;
import com.google.gson.JsonObject;
import com.google.gson.JsonParser;
import java.io.InputStreamReader;
import java.nio.charset.StandardCharsets;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;

/**
 * The progression layer's tables and the pure functions over them (docs/PROGRESSION.md "Depth round"). Everything here is read from
 * {@code data/noctis/progression/*.json}, written by {@code tools/prog_data.py}, which tools/rpg_sim.py also reads, so the simulator and the
 * game cannot drift apart. Nothing in this class touches a world or a player: the server state lives in {@link Progress}, the screen reads
 * the same functions from the synced numbers.
 *
 * <p>Every bonus the layer gives is a vector indexed by {@link Web.Stat#ordinal()} in the units of the Web (percent, points, per second), is
 * bounded by a table, and is added to the Web's own total in {@link Web#stat}. None of it is a new attribute.
 */
final class ProgData {
  private ProgData() {}

  static final int STATS = Web.Stat.values().length;

  /** {@code verb} is null for tier I; otherwise the trigger and numbers of the doctrine's verb (tools/verb_data.py, {@link Verbs}). */
  record Doctrine(String id, double[] stats, JsonObject verb) {}

  record Glyph(String id, boolean attack, JsonObject num) {
    double n(String key) {
      return num.has(key) ? num.get(key).getAsDouble() : 0;
    }
  }

  record Feat(String id, String kind, String key, int target, int points, int renown, boolean title) {}

  record Rank(int need, int hue, int points) {}

  record Track(String id, Web.Stat stat, double per) {}

  static final int[] DOC_LEVEL, DOC_COST, GLYPH_RANK;
  static final int GLYPH_REBIND;
  /** [pact 1..3][tier 0..2][option 0..2]. */
  static final Doctrine[][][] DOCTRINE = new Doctrine[4][3][3];
  static final List<Glyph> GLYPHS = new ArrayList<>();
  static final Map<String, Integer> GLYPH_AT = new HashMap<>();
  static final List<Feat> FEATS = new ArrayList<>();
  static final Map<String, Integer> FEAT_AT = new HashMap<>();
  static final List<Rank> RANKS = new ArrayList<>();
  static final List<Track> TRACKS = new ArrayList<>();
  static final Map<String, Integer> GEAR_TAG = new HashMap<>();
  static final JsonObject PARAGON, TORMENT, RENOWN, RESONANCE;
  static final int[] RES_AT;
  static final Web.Stat[] RES_STAT = new Web.Stat[6];
  static final double[][] RES_VALUE = new double[6][];
  static final int BONUS_POINT_CAP, FREE_MAX, FREE_EVERY, RESPEC_BASE, RESPEC_FREE_BELOW;
  static final int TRACK_MAX, PAR_BASE, PAR_STEP, TORMENT_MAX, TORMENT_FROM, TORMENT_STEP;
  static final double T_MOB, T_BOSS, T_DMG, T_REWARD, T_ELITE;

  private static JsonObject read(String name) {
    try (var in = ProgData.class.getResourceAsStream("/data/noctis/progression/" + name + ".json")) {
      if (in == null) throw new IllegalStateException("Missing data/noctis/progression/" + name + ".json (python tools/prog_data.py)");
      return JsonParser.parseReader(new InputStreamReader(in, StandardCharsets.UTF_8)).getAsJsonObject();
    } catch (java.io.IOException e) {
      throw new IllegalStateException(e);
    }
  }

  private static int[] ints(JsonArray a) {
    int[] out = new int[a.size()];
    for (int i = 0; i < out.length; i++) out[i] = a.get(i).getAsInt();
    return out;
  }

  static {
    var doc = read("doctrines");
    DOC_LEVEL = ints(doc.getAsJsonArray("levels"));
    DOC_COST = ints(doc.getAsJsonArray("cost"));
    for (var pe : doc.getAsJsonObject("pacts").entrySet()) {
      int pact = Integer.parseInt(pe.getKey());
      var tiers = pe.getValue().getAsJsonArray();
      for (int t = 0; t < 3; t++) {
        var row = tiers.get(t).getAsJsonArray();
        for (int o = 0; o < 3; o++) {
          var obj = row.get(o).getAsJsonObject();
          double[] v = new double[STATS];
          for (var se : obj.getAsJsonObject("stats").entrySet()) v[Web.Stat.valueOf(se.getKey()).ordinal()] = se.getValue().getAsDouble();
          DOCTRINE[pact][t][o] = new Doctrine(obj.get("id").getAsString(), v, obj.has("verb") ? obj.getAsJsonObject("verb") : null);
        }
      }
    }
    var gl = read("glyphs");
    GLYPH_RANK = ints(gl.getAsJsonArray("ranks"));
    GLYPH_REBIND = gl.get("rebind").getAsInt();
    for (var el : gl.getAsJsonArray("list")) {
      var o = el.getAsJsonObject();
      GLYPH_AT.put(o.get("id").getAsString(), GLYPHS.size());
      GLYPHS.add(new Glyph(o.get("id").getAsString(), o.get("kinds").getAsString().equals("A"), o));
    }
    for (var el : read("feats").getAsJsonArray("feats")) {
      var o = el.getAsJsonObject();
      FEAT_AT.put(o.get("id").getAsString(), FEATS.size());
      FEATS.add(new Feat(o.get("id").getAsString(), o.get("kind").getAsString(), o.get("key").getAsString(), o.get("target").getAsInt(),
          o.get("points").getAsInt(), o.get("renown").getAsInt(), o.get("title").getAsBoolean()));
    }
    var meta = read("meta");
    for (var el : meta.getAsJsonArray("ranks")) {
      var o = el.getAsJsonObject();
      RANKS.add(new Rank(o.get("need").getAsInt(), o.get("hue").getAsInt(), o.get("points").getAsInt()));
    }
    for (var el : meta.getAsJsonArray("tracks")) {
      var o = el.getAsJsonObject();
      TRACKS.add(new Track(o.get("id").getAsString(), Web.Stat.valueOf(o.get("stat").getAsString()), o.get("per").getAsDouble()));
    }
    for (var e : meta.getAsJsonObject("gearTags").entrySet()) GEAR_TAG.put(e.getKey(), e.getValue().getAsInt());
    PARAGON = meta.getAsJsonObject("paragon");
    TORMENT = meta.getAsJsonObject("torment");
    RENOWN = meta.getAsJsonObject("renown");
    RESONANCE = meta.getAsJsonObject("resonance");
    RES_AT = ints(RESONANCE.getAsJsonArray("threshold"));
    int s = 0;
    for (var el : RESONANCE.getAsJsonArray("spokes")) {
      var o = el.getAsJsonObject();
      RES_STAT[s] = Web.Stat.valueOf(o.get("stat").getAsString());
      var arr = o.getAsJsonArray("values");
      RES_VALUE[s] = new double[arr.size()];
      for (int i = 0; i < arr.size(); i++) RES_VALUE[s][i] = arr.get(i).getAsDouble();
      s++;
    }
    BONUS_POINT_CAP = RENOWN.get("bonusPointCap").getAsInt();
    FREE_MAX = RENOWN.get("freeMax").getAsInt();
    FREE_EVERY = RENOWN.get("freeEvery").getAsInt();
    RESPEC_BASE = RENOWN.get("respecBase").getAsInt();
    RESPEC_FREE_BELOW = RENOWN.get("respecFreeBelow").getAsInt();
    TRACK_MAX = PARAGON.get("perTrack").getAsInt();
    PAR_BASE = PARAGON.get("xpBase").getAsInt();
    PAR_STEP = PARAGON.get("xpStep").getAsInt();
    TORMENT_MAX = TORMENT.get("max").getAsInt();
    TORMENT_FROM = TORMENT.get("levelFrom").getAsInt();
    TORMENT_STEP = TORMENT.get("levelStep").getAsInt();
    T_MOB = TORMENT.get("mobHp").getAsDouble();
    T_BOSS = TORMENT.get("bossHp").getAsDouble();
    T_DMG = TORMENT.get("dmg").getAsDouble();
    T_REWARD = TORMENT.get("reward").getAsDouble();
    T_ELITE = TORMENT.get("elite").getAsDouble();
  }

  // ------------------------------------------------------------------ doctrines

  /** The option (0..2) chosen at a tier from the packed picks (two bits a tier, 0 meaning none), or -1. */
  static int pick(int picks, int tier) {
    return (picks >> (2 * tier) & 3) - 1;
  }

  static int withPick(int picks, int tier, int option) {
    return picks & ~(3 << (2 * tier)) | (option + 1) << (2 * tier);
  }

  /** Doctrine tiers open to a character of this Blood Level: 0 to 3. */
  static int tiersOpen(int level) {
    int n = 0;
    for (int lv : DOC_LEVEL) if (level >= lv) n++;
    return n;
  }

  /** The vector a pact's doctrine choices give. A pick above the open tiers, or a pick of the wrong pact, gives nothing. */
  static double[] doctrine(int pact, int picks, int level) {
    double[] out = new double[STATS];
    if (pact < 1 || pact > 3) return out;
    int open = tiersOpen(level);
    for (int t = 0; t < open; t++) {
      int o = pick(picks, t);
      if (o < 0 || o > 2) continue;
      var v = DOCTRINE[pact][t][o].stats;
      for (int i = 0; i < STATS; i++) out[i] += v[i];
    }
    return out;
  }

  // ------------------------------------------------------------------ paragon

  /** Experience for the next Paragon rank (the rank being earned counts from 1). */
  static int paragonCost(int nextRank) {
    return PAR_BASE + PAR_STEP * Math.max(0, nextRank - 1);
  }

  /** Points to spend: one a rank, at most one for every rank of every track. */
  static int paragonPoints(int rank) {
    return Math.min(rank, TRACKS.size() * TRACK_MAX);
  }

  static int spentOn(int[] tracks) {
    int n = 0;
    for (int t : tracks) n += t;
    return n;
  }

  static double[] paragon(int[] tracks) {
    double[] out = new double[STATS];
    for (int i = 0; i < TRACKS.size() && i < tracks.length; i++) out[TRACKS.get(i).stat.ordinal()] += TRACKS.get(i).per * Math.clamp(tracks[i], 0, TRACK_MAX);
    return out;
  }

  // ------------------------------------------------------------------ torment

  /** The highest Torment tier a Blood Level may choose: none under the first level, then one more every {@link #TORMENT_STEP} levels. */
  static int tormentAllowed(int level) {
    if (level < TORMENT_FROM) return 0;
    return Math.min(TORMENT_MAX, 1 + (level - TORMENT_FROM) / TORMENT_STEP);
  }

  static double mobHp(int tier) {
    return 1 + T_MOB * Math.clamp(tier, 0, TORMENT_MAX);
  }

  static double bossHp(int tier) {
    return 1 + T_BOSS * Math.clamp(tier, 0, TORMENT_MAX);
  }

  static double damage(int tier) {
    return 1 + T_DMG * Math.clamp(tier, 0, TORMENT_MAX);
  }

  static double reward(int tier) {
    return 1 + T_REWARD * Math.clamp(tier, 0, TORMENT_MAX);
  }

  // ------------------------------------------------------------------ renown ranks

  static int rankOf(int lifetime) {
    int r = 0;
    for (int i = 0; i < RANKS.size(); i++) if (lifetime >= RANKS.get(i).need) r = i;
    return r;
  }

  /** Renown a respec costs at this Blood Level, before any free respec: nothing while learning, then six plus the level. */
  static int respecCost(int level) {
    return level <= RESPEC_FREE_BELOW ? 0 : RESPEC_BASE + level;
  }

  // ------------------------------------------------------------------ resonance

  /** The stat vector of a set of resonance points (one per spoke): only the best {@code top} spokes at or over the first threshold count, ties to the lower spoke. */
  static double[] resonance(int[] points) {
    double[] out = new double[STATS];
    int top = RESONANCE.get("top").getAsInt();
    boolean[] used = new boolean[6];
    for (int k = 0; k < top; k++) {
      int best = -1;
      for (int s = 0; s < 6; s++) if (!used[s] && points[s] >= RES_AT[0] && (best < 0 || points[s] > points[best])) best = s;
      if (best < 0) break;
      used[best] = true;
      int step = 0;
      for (int i = 0; i < RES_AT.length; i++) if (points[best] >= RES_AT[i]) step = i;
      out[RES_STAT[best].ordinal()] += RES_VALUE[best][step];
    }
    return out;
  }

  /** How full a spoke's resonance is: 0 under the first threshold, then 1 to 3. */
  static int resonanceStep(int points) {
    int step = 0;
    for (int at : RES_AT) if (points >= at) step++;
    return step;
  }

  // ------------------------------------------------------------------ words

  static String key(String kind, String id, String field) {
    return "noctis.prog." + kind + "." + id + (field.isEmpty() ? "" : "." + field);
  }

  /** A name or text in the client's language (screens only). */
  static String str(String kind, String id, String field) {
    String k = key(kind, id, field);
    return T.sk(k, k);
  }

  /** The same as a Component, resolved by whoever reads it (the server sends it as is). */
  static net.minecraft.network.chat.MutableComponent text(String kind, String id, String field) {
    return net.minecraft.network.chat.Component.translatable(key(kind, id, field));
  }

  static String roman(int n) {
    return switch (n) {
      case 1 -> "I"; case 2 -> "II"; case 3 -> "III"; case 4 -> "IV"; case 5 -> "V"; case 6 -> "VI"; case 7 -> "VII"; case 8 -> "VIII"; case 9 -> "IX"; case 10 -> "X";
      default -> Integer.toString(n);
    };
  }

  /** One signed line of a stat vector: "+10% Melee Damage". */
  static String line(Web.Stat s, double v) {
    String num = Math.abs(v - Math.rint(v)) < .005 ? Integer.toString((int) Math.rint(v)) : String.format(java.util.Locale.ROOT, "%.1f", v);
    return (v > 0 ? "+" : "") + num + s.unit + " " + TC.s(s.label);
  }
}
