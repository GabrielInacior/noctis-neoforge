package br.noctis;

import br.noctis.NemesisData.Mem;
import br.noctis.NemesisData.Rec;
import com.google.gson.JsonObject;
import com.google.gson.JsonParser;
import java.io.IOException;
import java.io.InputStreamReader;
import java.nio.charset.StandardCharsets;
import java.util.ArrayDeque;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.Random;
import java.util.UUID;
import net.minecraft.network.chat.Component;
import net.minecraft.network.chat.MutableComponent;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;

/**
 * What a Nemesis says (docs/NEMESIS.md section 11, docs/DIALOGUE.md section 11). The text lives in {@code data/noctis/nemesis/lines.json}
 * (written by tools/nemesis_lines.py with the {@code noctis.nem.*} keys of the language files): per pact (house, pack, order) a pool
 * for each occasion, and a few lines for each faction. A line is chosen from memory: what happened between the two, how long ago, and
 * what the player held. A player is not told the same line twice while the pool has others (a rolling memory of the last 48), the
 * voice of the Nemesis (its tic, and now and then one of its two catchphrases) is put on top, and everything is a translation key, so a
 * client reads it in its own language. Common side, no client imports.
 */
final class NemesisLines {
  private NemesisLines() {}

  /** How many catchphrases a pact has (the persona picks two). */
  static final int CATCH = 24;
  static final String[] BLOC = {"house", "pack", "order"};
  /** How many different lines a player is not shown again, per Nemesis kind of speaker. */
  static final int RECENT = 48;

  private static Map<String, Map<String, List<String>>> pools;

  private static synchronized Map<String, Map<String, List<String>>> pools() {
    if (pools != null) return pools;
    var out = new LinkedHashMap<String, Map<String, List<String>>>();
    var log = org.slf4j.LoggerFactory.getLogger("noctis");
    try (var in = NemesisLines.class.getResourceAsStream("/data/noctis/nemesis/lines.json")) {
      if (in == null) throw new IllegalStateException("Missing nemesis/lines.json");
      JsonObject root = JsonParser.parseReader(new InputStreamReader(in, StandardCharsets.UTF_8)).getAsJsonObject();
      for (var b : root.entrySet()) {
        var cats = new LinkedHashMap<String, List<String>>();
        for (var c : b.getValue().getAsJsonObject().entrySet()) {
          var keys = new ArrayList<String>();
          for (var k : c.getValue().getAsJsonArray()) keys.add(k.getAsString());
          cats.put(c.getKey(), List.copyOf(keys));
        }
        out.put(b.getKey(), cats);
      }
    } catch (IOException | RuntimeException e) {
      log.error("[NemesisLines] the lines do not load", e);
    }
    pools = out;
    return out;
  }

  /** The keys of one occasion for one pact ({@code faction} lines use the faction index as the occasion). */
  static List<String> pool(int bloc, String cat) {
    return pools().getOrDefault(BLOC[Math.clamp(bloc, 0, 2)], Map.of()).getOrDefault(cat, List.of());
  }

  static List<String> flavour(int faction) {
    return pools().getOrDefault("faction", Map.of()).getOrDefault(String.valueOf(faction), List.of());
  }

  /** How many lines the whole book holds (the tests count them). */
  static int size() {
    int n = 0;
    for (var b : pools().values()) for (var c : b.values()) n += c.size();
    return n;
  }

  static int size(int bloc) {
    int n = 0;
    for (var c : pools().getOrDefault(BLOC[Math.clamp(bloc, 0, 2)], Map.of()).values()) n += c.size();
    return n;
  }

  // ------------------------------------------------------------------ what the lines are told

  /** The things a line may mention. {@code days} is -1 when unknown, {@code note} empty when the Nemesis does not know what the player held. */
  record Ctx(String player, int days, String note, Component place, String friend, Component weapon) {
    static Ctx of(Rec n, String player) {
      return new Ctx(player, -1, "", NemesisLife.place(n), "", NemesisPersona.weapon(n));
    }

    Ctx withMemory(NemesisData.Memory m, long now) {
      return new Ctx(player, m == null ? -1 : (int) Math.clamp((now - m.time) / Nemesis.DAY, 0, 9999), m == null ? "" : m.note, place, friend, weapon);
    }

    Ctx friend(String f) {
      return new Ctx(player, days, note, place, f, weapon);
    }

    Object[] args() {
      return new Object[] {player, when(days), note.isEmpty() ? "?" : note, place, friend.isEmpty() ? "?" : friend, weapon};
    }
  }

  static Component when(int days) {
    return days <= 0 ? T.tr("today") : days == 1 ? T.tr("yesterday") : T.tr("%s days ago", days);
  }

  // ------------------------------------------------------------------ choosing

  private static final Map<UUID, ArrayDeque<String>> SEEN = new HashMap<>();

  static void forget() {
    SEEN.clear();
  }

  /** A key from a pool that this player has not just been shown, else any; the chosen one is remembered. */
  static String choose(List<String> pool, UUID player, Random rng) {
    if (pool.isEmpty()) return null;
    var seen = player == null ? new ArrayDeque<String>() : SEEN.computeIfAbsent(player, k -> new ArrayDeque<>());
    String pick = null;
    int start = rng.nextInt(pool.size());
    for (int i = 0; i < pool.size() && pick == null; i++) {
      var k = pool.get((start + i) % pool.size());
      if (!seen.contains(k)) pick = k;
    }
    if (pick == null) {
      // all of them were told lately: the one told longest ago comes back first
      for (var k : seen) if (pool.contains(k)) {
        pick = k;
        break;
      }
      if (pick == null) pick = pool.get(start);
    }
    if (player != null) {
      seen.remove(pick);
      seen.addLast(pick);
      while (seen.size() > RECENT) seen.removeFirst();
      if (SEEN.size() > 64) SEEN.keySet().removeIf(k -> !k.equals(player) && SEEN.size() > 64);
    }
    return pick;
  }

  /**
   * One line of an occasion, in the voice of the Nemesis: from its pact's pool, a quarter of the time from its faction's own, with its tic in
   * front a third of the time and, for the closing occasions, one of its catchphrases after. Null when the pact has no line for the occasion.
   */
  static MutableComponent say(Rec n, String cat, Ctx c, UUID player, Random rng) {
    lastKey = "";
    var pact = pool(n.bloc(), cat);
    var key = choose(pact, player, rng);
    if (key == null) return null;
    boolean open = cat.equals("first") || cat.startsWith("again.") || cat.startsWith("rematch.");
    if (open && rng.nextInt(4) == 0) {
      var f = choose(flavour(n.faction), player, rng);
      if (f != null) key = f;
    }
    lastKey = key;
    MutableComponent out = Component.translatable(key, c.args());
    if (rng.nextInt(3) == 0 && !cat.equals("last") && !cat.startsWith("bribe")) out = Component.empty().append(NemesisPersona.voice(n)).append(" ").append(out);
    if ((cat.equals("gloat") || cat.equals("respect") || cat.equals("last")) && rng.nextInt(8) == 0) {
      var p = NemesisPersona.of(n);
      var catches = pool(n.bloc(), "catch");
      if (!catches.isEmpty()) out = Component.empty().append(out).append(" ").append(Component.translatable(catches.get(Math.floorMod(rng.nextBoolean() ? p.catchA() : p.catchB(), catches.size())), c.args()));
    }
    return out;
  }

  /** The key of the line {@link #say} chose last (the server thread says one thing at a time); empty when it chose none. */
  static String lastKey = "";

  /** The occasions worth remembering word for word: a bark in a fight is not. */
  static boolean quotable(String cat) {
    return !(cat.startsWith("bark.") || cat.startsWith("bribe") || cat.startsWith("duel.") || cat.equals("catch") || cat.equals("deal") || cat.equals("paid") || cat.equals("freed"));
  }

  /**
   * Keeps the line {@link #say} chose last as one of the last {@link NemesisData#QUOTES} things this Nemesis said to a player, with what filled
   * it. The dossier reads them back, translated into the reader's language. A line is kept once.
   */
  static void quote(Rec n, UUID player, String cat, Ctx c, long now) {
    if (player == null || lastKey.isEmpty() || !quotable(cat)) return;
    for (var q : n.quotes) if (q.key.equals(lastKey) && player.equals(q.who)) return;
    var q = new NemesisData.Quote();
    q.day = Math.max(0, now / Nemesis.DAY);
    q.who = player;
    q.key = lastKey;
    q.note = c.note.length() > 40 ? c.note.substring(0, 40) : c.note;
    q.friend = c.friend.length() > 40 ? c.friend.substring(0, 40) : c.friend;
    n.quotes.addLast(q);
    while (n.quotes.size() > NemesisData.QUOTES) n.quotes.removeFirst();
  }

  /** A kept quote in the words of the reader: the same line, filled with the same things, dated from now. */
  static Component quoted(Rec n, NemesisData.Quote q, Object reader, long nowDay) {
    return Component.translatable(q.key, reader, when((int) Math.clamp(nowDay - q.day, 0, 9999)), q.note.isEmpty() ? "?" : q.note, NemesisLife.place(n), q.friend.isEmpty() ? "?" : q.friend, NemesisPersona.weapon(n));
  }

  static boolean has(Rec n, String cat) {
    return !pool(n.bloc(), cat).isEmpty();
  }

  /** The category of a memory ({@code again.KILLED_YOU}). */
  static String again(Mem kind) {
    return "again." + kind.name();
  }

  /** The words a Nemesis opens with: what it remembers of this player (the newest thing, with its detail), else a first meeting. */
  static MutableComponent greeting(NemesisData d, Rec n, UUID player, String pname, long now, Random rng) {
    return greeting(d, n, player, pname, now, rng, null);
  }

  /** As above; with the place the player stands in, so that what it remembers can be put near or far. */
  static MutableComponent greeting(NemesisData d, Rec n, UUID player, String pname, long now, Random rng, NemesisRecall.Here here) {
    var last = NemesisBody.newest(n, player);
    if (last == null) return say(n, "first", Ctx.of(n, pname), player, rng);
    // most of the time a Nemesis that remembers builds its words from what it remembers, instead of reading a line (NemesisRecall)
    if (d != null && rng.nextInt(100) < NemesisRecall.PERCENT) {
      var built = NemesisRecall.compose(d, n, player, pname, now, here, rng);
      if (built != null) return built;
    }
    var c = Ctx.of(n, pname).withMemory(last, now);
    String cat = again(last.kind);
    if (!last.note.isEmpty() && has(n, cat + "+w") && rng.nextInt(5) < 3) cat += "+w";
    var line = say(n, cat, c, player, rng);
    if (line == null) {
      cat = "first";
      line = say(n, cat, c, player, rng);
    }
    if (d != null && line != null) quote(n, player, cat, c, now);
    return line;
  }

  /** A rematch scene: what it said about the last fight between them, when there was one worth returning to. Null when there was not. */
  static MutableComponent rematch(NemesisData d, Rec n, UUID player, String pname, long now, Random rng) {
    var last = NemesisBody.newest(n, player);
    if (last == null || !(last.kind == Mem.KILLED_YOU || last.kind == Mem.YOU_FLED || last.kind == Mem.SPARED)) return null;
    return say(n, "rematch." + last.kind.name(), Ctx.of(n, pname).withMemory(last, now), player, rng);
  }

  // ------------------------------------------------------------------ in the fight

  /** What the player holds, in the words a bark answers to. */
  static String weaponClass(ItemStack s) {
    if (s.isEmpty()) return "bare";
    var path = net.minecraft.core.registries.BuiltInRegistries.ITEM.getKey(s.getItem()).getPath();
    if (path.contains("silver") || path.contains("moonsteel")) return "silver";
    if (s.is(Items.FLINT_AND_STEEL) || s.is(Items.LAVA_BUCKET) || s.is(Items.FIRE_CHARGE) || s.is(Items.BLAZE_ROD) || s.is(Items.TORCH) || path.contains("flame") || path.contains("ember") || path.contains("cinder")) return "fire";
    if (path.contains("bow") || path.contains("gun") || path.contains("pistol") || path.contains("rifle")) return "bow";
    if (path.contains("axe") || path.contains("cleaver")) return "axe";
    return "sword";
  }

  /** The categories a bark may be drawn from right now: the player's health, build, hands and armour, the Nemesis' own health, the hour. */
  static List<String> barks(ServerPlayer p, Mob m, boolean minions) {
    var out = new ArrayList<String>();
    float ph = p.getHealth() / p.getMaxHealth(), mh = m.getHealth() / m.getMaxHealth();
    if (ph < .35f) {
      out.add("bark.hurt_low");
      out.add("bark.hurt_low");
    } else if (ph > .85f) out.add("bark.hurt_high");
    if (mh < .4f) out.add("bark.self_low");
    if (minions) out.add("bark.minions");
    int path = Noctis.get(p, "path");
    out.add(path == 1 ? "bark.vampire" : path == 2 ? "bark.wolf" : path == 3 ? "bark.hunter" : "bark.mortal");
    out.add("bark." + weaponClass(p.getMainHandItem()));
    if (p.getOffhandItem().is(Items.SHIELD)) out.add("bark.shield");
    if (p.getArmorValue() >= 14) out.add("bark.armour");
    out.add(((ServerLevel) p.level()).isBrightOutside() ? "bark.day" : "bark.night");
    return out;
  }

  /** The next bark for a player in a fight, or null: one at most every eight to fourteen seconds, never the same occasion twice in a row. */
  static MutableComponent bark(Rec n, ServerPlayer p, Mob m, NemesisBody.Live lv, long gt, Random rng) {
    if (gt < lv.barkAt) return null;
    lv.barkAt = gt + 160 + rng.nextInt(120);
    var options = barks(p, m, !lv.minions.isEmpty() && lv.called != 0);
    options.removeIf(c -> c.equals(lv.lastBark) || !has(n, c));
    if (options.isEmpty()) return null;
    var cat = options.get(rng.nextInt(options.size()));
    lv.lastBark = cat;
    return say(n, cat, Ctx.of(n, p.getPlainTextName()), p.getUUID(), rng);
  }
}
