package br.noctis;

import br.noctis.NemesisData.Mem;
import br.noctis.NemesisData.Rec;
import com.google.gson.JsonObject;
import com.google.gson.JsonParser;
import java.io.IOException;
import java.io.InputStreamReader;
import java.nio.charset.StandardCharsets;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.Random;
import java.util.UUID;
import net.minecraft.core.BlockPos;
import net.minecraft.network.chat.Component;
import net.minecraft.network.chat.MutableComponent;

/**
 * What a Nemesis says when it remembers (docs/NEMESIS.md, "Depth round"): not a line from a book, but a few sentences built from slots, each
 * filled from the record: an opener of its pact, a clause about what happened (18 kinds of memory, 3 or 4 variants each) with when and where
 * said in words, up to two riders (its temperament, a counter it has learned, a bond it has, a mark it wears) and a close that follows the
 * tone of the memory. The text lives in {@code data/noctis/nemesis/grammar.json} and the {@code noctis.nemg.*} keys (written by
 * tools/nemesis_grammar.py); every piece is a translation key, so a client puts them together in its own language and the two languages
 * are never mixed in one message. Common side, pure: the same record, memory and dice give the same sentences.
 */
final class NemesisRecall {
  private NemesisRecall() {}

  /** The share of greetings, out of a hundred, that recall something when the Nemesis has something to recall. */
  static final int PERCENT = 55;

  /** Where the player stands now, so a memory can be put near or far. Null where it does not matter. */
  record Here(int dim, long pos) {}

  /** One fragment: its key, whether it needs the item the player held, whether it speaks of a place. */
  record Frag(String key, boolean note, boolean where) {}

  private static Map<String, Map<String, List<Frag>>> grammar;

  private static synchronized Map<String, Map<String, List<Frag>>> grammar() {
    if (grammar != null) return grammar;
    var out = new LinkedHashMap<String, Map<String, List<Frag>>>();
    try (var in = NemesisRecall.class.getResourceAsStream("/data/noctis/nemesis/grammar.json")) {
      if (in == null) throw new IllegalStateException("Missing nemesis/grammar.json");
      JsonObject root = JsonParser.parseReader(new InputStreamReader(in, StandardCharsets.UTF_8)).getAsJsonObject();
      for (var fam : root.entrySet()) {
        var subs = new LinkedHashMap<String, List<Frag>>();
        for (var sub : fam.getValue().getAsJsonObject().entrySet()) {
          var list = new ArrayList<Frag>();
          for (var f : sub.getValue().getAsJsonArray()) {
            var o = f.getAsJsonObject();
            list.add(new Frag(o.get("k").getAsString(), o.has("n"), o.has("w")));
          }
          subs.put(sub.getKey(), List.copyOf(list));
        }
        out.put(fam.getKey(), subs);
      }
    } catch (IOException | RuntimeException e) {
      org.slf4j.LoggerFactory.getLogger("noctis").error("[NemesisRecall] the grammar does not load", e);
    }
    grammar = out;
    return out;
  }

  static List<Frag> pool(String family, String sub) {
    return grammar().getOrDefault(family, Map.of()).getOrDefault(sub, List.of());
  }

  /** Every key of the grammar, for the tests and the tools. */
  static List<String> keys() {
    var out = new ArrayList<String>();
    for (var fam : grammar().values()) for (var sub : fam.values()) for (var f : sub) out.add(f.key());
    return out;
  }

  // ------------------------------------------------------------------ the fills

  /** How long ago, in words: a bucket of days, and sometimes the hour of the day it was. */
  static Component when(long then, long now, Random rng) {
    long days = Math.max(0, (now - then) / Nemesis.DAY);
    String sub;
    Object arg = days;
    if (days == 0) sub = "today";
    else if (days == 1) sub = "yesterday";
    else if (days < 7) sub = "days";
    else if (days < 14) sub = "week";
    else if (days < 60) {
      sub = "weeks";
      arg = days / 7;
    } else if (days < 180) {
      sub = "months";
      arg = days / 30;
    } else sub = "long";
    var base = Component.translatable(pool("when", sub).getFirst().key(), arg);
    if (rng.nextInt(100) >= 65) return base;
    return Component.translatable(pool("when", "both").getFirst().key(), base, Component.translatable(pool("when", band(then)).getFirst().key()));
  }

  /** The part of the day a time falls in: a Minecraft day starts at sunrise. */
  static String band(long time) {
    long t = Math.floorMod(time, Nemesis.DAY);
    if (t >= 22500 || t < 1000) return "dawn";
    if (t < 5000) return "morning";
    if (t < 8000) return "midday";
    if (t < 12000) return "afternoon";
    if (t < 14000) return "dusk";
    return "night";
  }

  /** Where it happened, relative to where the player is: this ground, a short walk, far, or another world. Null when it is not known. */
  static String whereKey(NemesisData.Memory m, Here here) {
    if (here == null || m.pos == 0 || m.dim < 0) return null;
    if (m.dim != here.dim()) return "other";
    var a = BlockPos.of(m.pos);
    var b = BlockPos.of(here.pos());
    double d2 = (double) (a.getX() - b.getX()) * (a.getX() - b.getX()) + (double) (a.getZ() - b.getZ()) * (a.getZ() - b.getZ());
    return d2 < 40 * 40 ? "here" : d2 < 300 * 300 ? "near" : "far";
  }

  /** The tone of a memory: what the close of the recall sounds like. */
  static String tone(Mem kind) {
    return switch (kind) {
      case SPARED, FAVOUR, HONOURED, BRIBED -> "respect";
      case KILLED_YOU, YOU_FLED, HUMILIATED, YOU_KILLED_KIN, BETRAYED, STOLE_FROM, KILLED_FRIEND, BROKE_PROMISE, USED_SILVER, USED_FIRE, USED_GARLIC, DECLINED, BLACKMAILED, TOOK_FROM_YOU -> "threat";
    };
  }

  /** A person this Nemesis has a tie to that is worth a sentence, by kind of tie: the key of {@code bond} and the name. Null when none. */
  record Tie(String sub, String name) {}

  static Tie tie(NemesisData d, Rec n, Random rng) {
    var found = new ArrayList<Tie>();
    for (var e : NemesisBonds.edges(d, List.of(n))) {
      boolean mine = e.a().equals(n.id);
      var other = d.get(mine ? e.b() : e.a());
      if (other == null) continue;
      switch (e.kind()) {
        case ALLY -> found.add(new Tie("ALLY", other.name));
        case HATE -> {
          if (mine) found.add(new Tie("HATE", other.name));
        }
        case DEBT -> {
          if (mine) found.add(new Tie("DEBT", other.name));
        }
        case MENTOR -> {
          if (!mine) found.add(new Tie("MENTOR", other.name));
        }
        case RIVAL -> found.add(new Tie("RIVAL", other.name));
        default -> {}
      }
    }
    var lost = NemesisFate.lost(n);
    if (!lost.isEmpty()) found.add(new Tie("LOST", lost));
    return found.isEmpty() ? null : found.get(rng.nextInt(found.size()));
  }

  // ------------------------------------------------------------------ the composition

  private static Frag pick(List<Frag> pool, UUID player, Random rng, boolean note, boolean where) {
    var ok = new ArrayList<String>();
    var by = new HashMap<String, Frag>();
    for (var f : pool) {
      if (f.note() && !note || f.where() && !where) continue;
      ok.add(f.key());
      by.put(f.key(), f);
    }
    var key = NemesisLines.choose(ok, player, rng);
    return key == null ? null : by.get(key);
  }

  /**
   * The recall of a Nemesis for a player: up to five short sentences. Null when it remembers nothing of them, or the grammar has no clause
   * for what it remembers.
   */
  static MutableComponent compose(NemesisData d, Rec n, UUID player, String pname, long now, Here here, Random rng) {
    var mine = new ArrayList<NemesisData.Memory>();
    for (var m : n.memory) if (player.equals(m.player)) mine.add(m);
    if (mine.isEmpty()) return null;
    // the newest thing most of the time, now and then an older one, so it does not always say the same
    var m = mine.getLast();
    if (mine.size() > 1 && rng.nextInt(100) < 30) m = mine.get(rng.nextInt(mine.size()));
    String whereKey = whereKey(m, here);
    boolean note = !m.note.isEmpty();
    var ev = pick(pool("ev", m.kind.name()), player, rng, note, whereKey != null);
    if (ev == null) return null;
    int bloc = n.bloc();
    var parts = new ArrayList<Component>();
    var riders = riders(d, n, m, rng);
    var fills = new Object[] {
      pname, when(m.time, now, rng), note ? m.note : "?", NemesisLife.place(n), "?", NemesisPersona.weapon(n), whereKey == null ? "" : Component.translatable(pool("where", whereKey).getFirst().key())
    };
    if (rng.nextInt(100) < 80) {
      var open = NemesisLines.choose(keys(pool("open", NemesisLines.BLOC[bloc])), player, rng);
      if (open != null) parts.add(Component.translatable(open, fills));
    }
    parts.add(Component.translatable(ev.key(), fills));
    for (var r : riders) {
      var f = pick(pool(r.family(), r.sub()), player, rng, false, false);
      if (f == null) continue;
      var a = fills.clone();
      if (r.friend() != null) a[4] = r.friend();
      parts.add(Component.translatable(f.key(), a));
    }
    if (rng.nextInt(100) < 60) {
      String sub = (rng.nextInt(100) < 20 ? "plain" : tone(m.kind)) + "." + NemesisLines.BLOC[bloc];
      var close = pick(pool("close", sub), player, rng, false, false);
      if (close != null) parts.add(Component.translatable(close.key(), fills));
    }
    var out = Component.empty();
    for (int i = 0; i < parts.size(); i++) {
      if (i > 0) out.append(" ");
      out.append(parts.get(i));
    }
    return out;
  }

  private static List<String> keys(List<Frag> pool) {
    var out = new ArrayList<String>();
    for (var f : pool) out.add(f.key());
    return out;
  }

  /** One rider: the family and sub-family of the fragment, and the name that fills %5$s when it is about a person. */
  record Rider(String family, String sub, String friend) {}

  /** Up to two riders, by weight: a quarter of the time none, most of the time one. */
  static List<Rider> riders(NemesisData d, Rec n, NemesisData.Memory m, Random rng) {
    var options = new ArrayList<Rider>();
    var weights = new ArrayList<Integer>();
    options.add(new Rider("arc", NemesisArc.of(n).name(), null));
    weights.add(3);
    int best = -1;
    for (int c = 0; c < NemesisArc.CLASSES; c++) if (NemesisArc.level(n, c) > 0 && (best < 0 || NemesisArc.level(n, c) > NemesisArc.level(n, best))) best = c;
    if (best >= 0) {
      options.add(new Rider("learn", new String[] {"BARE", "SWORD", "AXE", "BOW", "SILVER", "FIRE", "ARTS"}[best], null));
      weights.add(6);
    }
    var tie = tie(d, n, rng);
    if (tie != null) {
      options.add(new Rider("bond", tie.sub(), tie.name()));
      weights.add(5);
    }
    if (n.scarMask != 0) {
      options.add(new Rider("mark", "SCAR", null));
      weights.add(2);
    }
    if (!n.lootName.isEmpty() || (n.marks & NemesisArc.CLOAK) != 0) {
      options.add(new Rider("mark", "CLOAK", null));
      weights.add(4);
    }
    if (n.kills > 0 || (n.marks & NemesisArc.BRAND) != 0) {
      options.add(new Rider("mark", "BRAND", null));
      weights.add(3);
    }
    int roll = rng.nextInt(100);
    int count = roll < 25 ? 0 : roll < 80 ? 1 : 2;
    var out = new ArrayList<Rider>();
    for (int i = 0; i < count && !options.isEmpty(); i++) {
      int total = 0;
      for (int w : weights) total += w;
      int at = rng.nextInt(total), k = 0;
      while (at >= weights.get(k)) at -= weights.get(k++);
      out.add(options.remove(k));
      weights.remove(k);
    }
    return out;
  }

  /** One extra sentence for the scenes (an ambush, a rematch): what it remembers, in a clause, to be put after the line of the scene. Null when it has nothing. */
  static MutableComponent clause(NemesisData d, Rec n, UUID player, String pname, long now, Here here, Random rng) {
    var m = NemesisBody.newest(n, player);
    if (m == null) return null;
    String whereKey = whereKey(m, here);
    boolean note = !m.note.isEmpty();
    var ev = pick(pool("ev", m.kind.name()), player, rng, note, whereKey != null);
    if (ev == null) return null;
    return Component.translatable(ev.key(), pname, when(m.time, now, rng), note ? m.note : "?", NemesisLife.place(n), "?", NemesisPersona.weapon(n), whereKey == null ? "" : Component.translatable(pool("where", whereKey).getFirst().key()));
  }
}
