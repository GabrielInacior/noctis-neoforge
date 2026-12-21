package br.noctis;

import com.google.gson.JsonElement;
import com.google.gson.JsonObject;
import com.google.gson.JsonParser;
import java.io.InputStreamReader;
import java.nio.charset.StandardCharsets;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.HashSet;
import java.util.List;
import java.util.Map;
import java.util.Set;
import net.minecraft.network.chat.Component;
import net.minecraft.network.chat.MutableComponent;

/**
 * The place-name generator (docs/PLACE_NAMES.md): pure and deterministic, common code with no server or client types
 * beyond Component. The same world seed, structure id and start chunk always give the same proper noun, pattern and
 * title; tools/place_names.py is the mirror of this class with the same integer arithmetic, and PlaceNamesTest compares
 * the two on docs/data/place_names_golden.json.
 *
 * <p>A name is a proper noun (never translated), a pattern index of its kind ("Castle %s", "Castelo %s") and an optional
 * title ("of the Ashen Court"). The lexicon is data/noctis/places/lexicon.json, written by tools/place_names.py from
 * tools/place_lex_words.py and tools/place_lex_text.py; the descriptors, titles and founding lines are the lang keys
 * noctis.place.*.
 */
final class PlaceGen {
  private PlaceGen() {}

  static final int TITLE_PERCENT = 30, MAX_ATTEMPTS = 24;
  private static final long GOLD = 0x9E3779B97F4A7C15L;

  record Form(int weight, char kind, String[] parts) {}

  /** {@code art} is the Portuguese article the descriptor takes in a sentence (o, a, os, as, or empty for a bare proper noun). */
  record Pat(String en, char flag, String art) {}

  record Kind(boolean title, Pat[] pats, String noun) {}

  /** What the generator decided for a structure start. {@code gender} is 'm', 'f' or 0 (a saint's name needs it in Portuguese). */
  record Gen(String proper, int pat, int title, char gender, long seed, String culture, String kind, int attempt) {}

  static final class Lex {
    final Map<String, Map<String, String[]>> words = new HashMap<>();
    final Map<String, Form[]> forms = new HashMap<>();
    final Map<String, Kind> kinds = new HashMap<>();
    final Map<String, String[]> struct = new HashMap<>();
    final Map<String, String[]> titles = new HashMap<>();
    final Map<String, String[]> found = new HashMap<>();
    final Map<String, String> sub = new HashMap<>();
    final Map<String, Integer> hue = new HashMap<>();
    String[] blockSub = new String[0], blockWord = new String[0];
    /** Kinds that are many and small (shipwrecks, mineshafts, ruined portals): at most {@link PlaceNames#MAX_MINOR} of them are named per world. */
    final Set<String> minor = new HashSet<>();
    /** Kinds that are found only by standing near them in all three dimensions (a hoard under the sand, a mineshaft under a hill). */
    final Set<String> hidden = new HashSet<>();
    /** The Portuguese article (o, a, os, as) of the name of each settlement type of the world brain, for a place that has no name of its own yet. */
    final Map<String, String> siteArt = new HashMap<>();
  }

  private static volatile Lex lex;

  static Lex lex() {
    var l = lex;
    if (l == null) {
      synchronized (PlaceGen.class) {
        if (lex == null) lex = load();
        l = lex;
      }
    }
    return l;
  }

  private static String[] strings(JsonElement e) {
    var a = e.getAsJsonArray();
    var out = new String[a.size()];
    for (int i = 0; i < out.length; i++) out[i] = a.get(i).getAsString();
    return out;
  }

  private static Lex load() {
    try (var in = PlaceGen.class.getResourceAsStream("/data/noctis/places/lexicon.json")) {
      if (in == null) throw new IllegalStateException("data/noctis/places/lexicon.json is missing");
      var root = JsonParser.parseReader(new InputStreamReader(in, StandardCharsets.UTF_8)).getAsJsonObject();
      var l = new Lex();
      for (var c : root.getAsJsonObject("words").entrySet()) {
        var m = new HashMap<String, String[]>();
        for (var e : c.getValue().getAsJsonObject().entrySet()) m.put(e.getKey(), strings(e.getValue()));
        l.words.put(c.getKey(), m);
      }
      for (var c : root.getAsJsonObject("forms").entrySet()) {
        var a = c.getValue().getAsJsonArray();
        var f = new Form[a.size()];
        for (int i = 0; i < f.length; i++) {
          var row = a.get(i).getAsJsonArray();
          String kind = row.get(1).getAsString();
          f[i] = new Form(row.get(0).getAsInt(), kind.isEmpty() ? 0 : kind.charAt(0), strings(row.get(2)));
        }
        l.forms.put(c.getKey(), f);
      }
      var nouns = root.getAsJsonObject("nouns");
      for (var k : root.getAsJsonObject("kinds").entrySet()) {
        var o = k.getValue().getAsJsonObject();
        var pa = o.getAsJsonArray("pat");
        var pats = new Pat[pa.size()];
        for (int i = 0; i < pats.length; i++) {
          var row = pa.get(i).getAsJsonArray();
          String flag = row.get(1).getAsString();
          pats[i] = new Pat(row.get(0).getAsString(), flag.isEmpty() ? 0 : flag.charAt(0), row.size() > 2 ? row.get(2).getAsString() : "");
        }
        l.kinds.put(k.getKey(), new Kind(o.get("t").getAsBoolean(), pats, nouns.get(k.getKey()).getAsString()));
      }
      for (var s : root.getAsJsonObject("struct").entrySet()) l.struct.put(s.getKey(), strings(s.getValue()));
      for (var s : root.getAsJsonObject("titles").entrySet()) l.titles.put(s.getKey(), strings(s.getValue()));
      for (var s : root.getAsJsonObject("found").entrySet()) l.found.put(s.getKey(), strings(s.getValue()));
      for (var s : root.getAsJsonObject("sub").entrySet()) l.sub.put(s.getKey(), s.getValue().getAsString());
      for (var s : root.getAsJsonObject("hue").entrySet()) l.hue.put(s.getKey(), s.getValue().getAsInt());
      l.blockSub = strings(root.getAsJsonObject("block").get("sub"));
      l.blockWord = strings(root.getAsJsonObject("block").get("word"));
      for (var k : strings(root.get("minor"))) l.minor.add(k);
      for (var k : strings(root.get("hidden"))) l.hidden.add(k);
      for (var e : root.getAsJsonObject("siteart").entrySet()) l.siteArt.put(e.getKey(), e.getValue().getAsString());
      return l;
    } catch (java.io.IOException e) {
      throw new IllegalStateException("cannot read the place-name lexicon", e);
    }
  }

  // ------------------------------------------------------------------ the arithmetic (the same as place_names.py)

  static long mix(long z) {
    z += GOLD;
    z = (z ^ (z >>> 30)) * 0xBF58476D1CE4E5B9L;
    z = (z ^ (z >>> 27)) * 0x94D049BB133111EBL;
    return z ^ (z >>> 31);
  }

  static long fnv(String s) {
    long h = 0xcbf29ce484222325L;
    for (byte b : s.getBytes(StandardCharsets.UTF_8)) {
      h ^= b & 0xff;
      h *= 0x100000001b3L;
    }
    return h;
  }

  static final class Rng {
    long s;

    Rng(long seed) {
      s = seed;
    }

    long next() {
      s += GOLD;
      long z = s;
      z = (z ^ (z >>> 30)) * 0xBF58476D1CE4E5B9L;
      z = (z ^ (z >>> 27)) * 0x94D049BB133111EBL;
      return z ^ (z >>> 31);
    }

    int below(int n) {
      return (int) Long.remainderUnsigned(next(), n);
    }
  }

  static long placeSeed(long worldSeed, String sid, int cx, int cz, long attempt) {
    long h = mix(worldSeed);
    h = mix(h ^ fnv(sid));
    h = mix(h ^ (((long) cx & 0xFFFFFFFFL) << 32 | ((long) cz & 0xFFFFFFFFL)));
    return mix(h ^ attempt);
  }

  private static boolean vowel(char c) {
    return c == 'a' || c == 'e' || c == 'i' || c == 'o' || c == 'u' || c == 'y';
  }

  /** True when a lowercase word is hard to say or too long. */
  static boolean ugly(String w) {
    int n = w.length();
    if (n < 4 || n > 11) return true;
    boolean any = false;
    for (int i = 0; i < n; i++) any |= vowel(w.charAt(i));
    if (!any) return true;
    int run = 0;
    int kind = -1;
    for (int i = 0; i < n; i++) {
      char c = w.charAt(i);
      if (i >= 2 && c == w.charAt(i - 1) && c == w.charAt(i - 2)) return true;
      int v = vowel(c) ? 1 : 0;
      if (v == kind) run++;
      else {
        kind = v;
        run = 1;
      }
      if (kind == 0 && run > 3) return true;
      if (kind == 1 && run > 2) return true;
    }
    int half = n / 2;
    return n % 2 == 0 && w.substring(0, half).equals(w.substring(half));
  }

  static boolean blocked(Lex l, String proper) {
    String low = proper.toLowerCase(java.util.Locale.ROOT);
    String flat = low.replace(" ", "");
    for (var s : l.blockSub) if (flat.contains(s)) return true;
    for (var w : low.split(" ")) for (var b : l.blockWord) if (w.equals(b)) return true;
    return false;
  }

  static String cap(String s) {
    return s.isEmpty() ? s : Character.toUpperCase(s.charAt(0)) + s.substring(1);
  }

  private static String flags(Kind k) {
    var sb = new StringBuilder();
    for (var p : k.pats) if (p.flag != 0 && sb.indexOf(String.valueOf(p.flag)) < 0) sb.append(p.flag);
    return sb.toString();
  }

  /** One name for a structure start. Pure: no state, no clock. */
  static Gen generate(Lex l, long worldSeed, String sid, int cx, int cz, int attempt) {
    var cr = l.struct.get(sid);
    if (cr == null) return null;
    String culture = cr[0], kindId = cr[1];
    var kind = l.kinds.get(kindId);
    var rng = new Rng(placeSeed(worldSeed, sid, cx, cz, attempt));
    String fl = flags(kind);
    var usable = new ArrayList<Form>();
    int total = 0;
    for (var f : l.forms.get(culture)) {
      boolean ok = f.kind == 0 || (f.kind == 'p' && fl.indexOf('p') >= 0) || (f.kind == 's' && (fl.indexOf('m') >= 0 || fl.indexOf('f') >= 0));
      if (ok) {
        usable.add(f);
        total += f.weight;
      }
    }
    String proper = "";
    char gender = 0;
    Form form = usable.get(0);
    for (int tries = 0; tries < 64; tries++) {
      int roll = rng.below(total);
      for (var f : usable) {
        form = f;
        roll -= f.weight;
        if (roll < 0) break;
      }
      var sb = new StringBuilder();
      var cur = new StringBuilder();
      gender = 0;
      for (var part : form.parts) {
        boolean fused = part.startsWith("~");
        var list = l.words.get(culture).get(fused ? part.substring(1) : part);
        String entry = list[rng.below(list.length)];
        int colon = entry.indexOf(':');
        if (colon >= 0) {
          gender = entry.charAt(colon + 1);
          entry = entry.substring(0, colon);
        }
        if (fused && cur.length() > 0) {
          if (cur.charAt(cur.length() - 1) == entry.charAt(0)) entry = entry.substring(1);
          cur.append(entry);
        } else {
          if (cur.length() > 0) {
            if (sb.length() > 0) sb.append(' ');
            sb.append(cap(cur.toString()));
          }
          cur = new StringBuilder(entry);
        }
      }
      if (sb.length() > 0) sb.append(' ');
      sb.append(cap(cur.toString()));
      proper = sb.toString();
      boolean bad = proper.length() > 26 || blocked(l, proper);
      if (!bad) for (var w : proper.toLowerCase(java.util.Locale.ROOT).split(" ")) bad |= ugly(w);
      if (!bad) break;
    }
    char need = form.kind == 'p' ? 'p' : form.kind == 's' ? gender : 0;
    var pats = new ArrayList<Integer>();
    for (int i = 0; i < kind.pats.length; i++) if (kind.pats[i].flag == need) pats.add(i);
    int pat = pats.get(rng.below(pats.size()));
    int title = -1;
    var titles = l.titles.get(culture);
    if (kind.title && titles != null && rng.below(100) < TITLE_PERCENT) {
      title = rng.below(titles.length);
      if (titleClash(titles[title], kind.pats[pat].en, proper)) title = -1;
    }
    return new Gen(proper, pat, title, gender, rng.next(), culture, kindId, 0);
  }

  /**
   * True when a title does not suit the name: the pattern is only the proper noun (no kind noun to hang it on), the pattern already
   * says "of" (no "Citadel of X of the Y"), or the title repeats a word of the name ("Wenrose of the Waning Rose").
   * The same rule as title_clash in tools/place_names.py.
   */
  static boolean titleClash(String title, String patEn, String proper) {
    if (patEn.equals("%s")) return true;
    for (var w : words(patEn)) if (w.equals("of")) return true;
    String low = proper.toLowerCase(java.util.Locale.ROOT).replace(" ", "");
    for (var w : words(title.toLowerCase(java.util.Locale.ROOT))) if (!w.equals("the") && !w.equals("of") && !w.equals("and") && w.length() >= 4 && low.contains(w)) return true;
    return false;
  }

  /** The runs of letters a-z (any case) of a text. */
  private static List<String> words(String s) {
    var out = new ArrayList<String>();
    int i = 0, n = s.length();
    while (i < n) {
      while (i < n && !letter(s.charAt(i))) i++;
      int from = i;
      while (i < n && letter(s.charAt(i))) i++;
      if (i > from) out.add(s.substring(from, i).toLowerCase(java.util.Locale.ROOT));
    }
    return out;
  }

  private static boolean letter(char c) {
    return (c >= 'a' && c <= 'z') || (c >= 'A' && c <= 'Z');
  }

  static String roman(int n) {
    int[] v = {10, 9, 5, 4, 1};
    String[] s = {"X", "IX", "V", "IV", "I"};
    var sb = new StringBuilder();
    for (int i = 0; i < v.length; i++) while (n >= v[i]) {
      sb.append(s[i]);
      n -= v[i];
    }
    return sb.toString();
  }

  /** The name the registry gives: the first attempt whose proper noun is not in {@code used} (lowercase strings). */
  static Gen assign(Lex l, long worldSeed, String sid, int cx, int cz, Set<String> used) {
    for (int attempt = 0; attempt < MAX_ATTEMPTS; attempt++) {
      var g = generate(l, worldSeed, sid, cx, cz, attempt);
      if (g == null) return null;
      if (!used.contains(g.proper.toLowerCase(java.util.Locale.ROOT))) return new Gen(g.proper, g.pat, g.title, g.gender, g.seed, g.culture, g.kind, attempt);
    }
    var g = generate(l, worldSeed, sid, cx, cz, 0);
    int n = 2;
    while (used.contains((g.proper + " " + roman(n)).toLowerCase(java.util.Locale.ROOT))) n++;
    return new Gen(g.proper + " " + roman(n), g.pat, g.title, g.gender, g.seed, g.culture, g.kind, MAX_ATTEMPTS);
  }

  /** Founder, year and founding line of a place, from the seed the generator stored. */
  record Blurb(String founder, int year, int template) {}

  static Blurb blurb(Lex l, String culture, long seed) {
    var rng = new Rng(seed);
    var w = l.words.get(culture);
    String given = w.get("given")[rng.below(w.get("given").length)];
    int colon = given.indexOf(':');
    if (colon >= 0) given = given.substring(0, colon);
    String sur = w.get("surn")[rng.below(w.get("surn").length)];
    boolean with = rng.below(100) < 60;
    String founder = cap(given) + (with && !sur.isEmpty() ? " " + cap(sur) : "");
    int year = 100 + rng.below(900);
    int tpl = rng.below(l.found.get(culture).length);
    return new Blurb(founder, year, tpl);
  }

  // ------------------------------------------------------------------ text

  static MutableComponent noun(Lex l, String kind) {
    return Component.translatableWithFallback("noctis.place.noun." + kind, l.kinds.get(kind).noun);
  }

  /** The descriptor and the proper noun: "Castle Vharndale" / "Castelo Vharndale". */
  static MutableComponent name(Lex l, String kind, int pat, String proper) {
    var k = l.kinds.get(kind);
    return Component.translatableWithFallback("noctis.place." + kind + "." + pat, k.pats[Math.clamp(pat, 0, k.pats.length - 1)].en, Component.literal(proper));
  }

  /**
   * The descriptor as it reads inside a sentence: the same name with the article Portuguese needs ("o Castelo Vharndale", "a Capela de
   * Santa Orsa"), so a sentence can contract it ("do", "na", "ao", "pelo"); in English only a leading "The" loses its capital.
   * A name that is only the proper noun stays bare. The key is the name's own with ".t" (tools/place_names.py writes both).
   */
  static MutableComponent text(Lex l, String kind, int pat, String proper) {
    var k = l.kinds.get(kind);
    String en = k.pats[Math.clamp(pat, 0, k.pats.length - 1)].en;
    return Component.translatableWithFallback("noctis.place." + kind + "." + pat + ".t", en.startsWith("The ") ? "the " + en.substring(4) : en, Component.literal(proper));
  }

  static MutableComponent title(Lex l, String culture, int title) {
    return Component.translatableWithFallback("noctis.place.title." + culture + "." + title, l.titles.get(culture)[title]);
  }

  static MutableComponent subtitle(Lex l, String culture, String kind) {
    return Component.translatableWithFallback("noctis.place.sub." + culture, l.sub.get(culture), noun(l, kind));
  }

  static MutableComponent founding(Lex l, String culture, String kind, int pat, String proper, long seed) {
    var b = blurb(l, culture, seed);
    String[] texts = l.found.get(culture);
    int t = Math.clamp(b.template, 0, texts.length - 1);
    // %1$s the name with its article (after a verb), %4$s the proper noun alone (after de, em, a, por: grammatical with any descriptor)
    return Component.translatableWithFallback("noctis.place.found." + culture + "." + t, texts[t], text(l, kind, pat, proper), Component.literal(b.founder), Component.literal(Integer.toString(b.year)), Component.literal(proper));
  }

  /**
   * The article class of the name of a settlement type that has no place name yet ("hunter_village" is "a" for "a Aldeia dos Caçadores"), or "n"
   * (no article: English, and a type the Portuguese table does not know). It picks the wrapper key of {@link PlaceNames#in}.
   */
  static String siteArt(String type) {
    return lex().siteArt.getOrDefault(type, "n");
  }

  /** Every structure id the generator names. */
  static Set<String> structures() {
    return new HashSet<>(lex().struct.keySet());
  }

  static List<String> cultures() {
    return new ArrayList<>(lex().words.keySet());
  }
}
