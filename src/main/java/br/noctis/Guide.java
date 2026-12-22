package br.noctis;

import static br.noctis.Noctis.*;

import com.google.gson.JsonArray;
import com.google.gson.JsonObject;
import com.google.gson.JsonParser;
import java.io.InputStream;
import java.io.InputStreamReader;
import java.nio.charset.StandardCharsets;
import java.util.*;
import net.minecraft.locale.Language;
import net.minecraft.network.FriendlyByteBuf;
import net.minecraft.network.chat.Component;
import net.minecraft.network.chat.MutableComponent;
import net.minecraft.network.chat.Style;
import net.minecraft.network.codec.StreamCodec;
import net.minecraft.network.protocol.common.custom.CustomPacketPayload;
import net.minecraft.resources.Identifier;
import net.minecraft.server.level.ServerPlayer;

/**
 * The data side of the in-game encyclopedia (docs/GUIDE.md). Common code: no client imports, so the
 * GameTest and the dedicated server can read and validate the same pages the screen shows.
 *
 * <p>Pages are JSON under {@code assets/noctis/guide}: {@code index.json} lists the categories and
 * page headers, {@code pages/<id>.json} holds the typed blocks of one page and {@code recipes.json}
 * maps a result item to the recipe files that make it. Every piece of prose is a lang key
 * ({@code noctis.guide.<page>.<n>}) with the English text inline as the fallback, so
 * tools/i18n.py extracts it and the other languages translate it.
 */
final class Guide {
  private Guide() {}

  /** Blocks whose text is looked up in the language files. */
  static final String PREFIX = "noctis.guide.";

  /** Ids of the milestones the checklist can show. The index is the bit in {@link Sync#mask()}. */
  static final String[] MILESTONES = {
    "atlas", "pact", "oath", "seal", "rite", "form", "signature", "trial", "stage2", "elder", "sovereigns", "stage3",
    "vharn", "nyx", "gehena", "kings", "seraph", "feed", "coffin", "rune", "alchemy", "contract", "bounty",
    "thrall", "anvil", "amulet", "keystone"
  };

  record Header(String id, String category, String icon, String title, String summary, int unlock, String banner, List<String> see) {}

  record Category(String id, String icon, String title, String summary, List<Header> pages) {}

  /** One typed block. {@code index} is its position on the page, the base of its lang keys. */
  record Block(String type, int index, JsonObject json) {
    String str(String field, String fallback) {
      var e = json.get(field);
      return e == null || !e.isJsonPrimitive() ? fallback : e.getAsString();
    }

    int num(String field, int fallback) {
      var e = json.get(field);
      return e == null || !e.isJsonPrimitive() ? fallback : e.getAsInt();
    }

    boolean flag(String field) {
      var e = json.get(field);
      return e != null && e.isJsonPrimitive() && e.getAsBoolean();
    }

    JsonArray arr(String field) {
      var e = json.get(field);
      return e != null && e.isJsonArray() ? e.getAsJsonArray() : new JsonArray();
    }
  }

  record Page(String id, List<Block> blocks) {}

  /** Where the JSON comes from: the client's resource manager in game, the class path in tests and tools. */
  interface Source {
    InputStream open(String path);
  }

  static final Source CLASSPATH = path -> Guide.class.getResourceAsStream("/assets/noctis/guide/" + path);
  static volatile Source source = CLASSPATH;

  static JsonObject read(String path) {
    try (var in = source.open(path)) {
      if (in == null) return null;
      return JsonParser.parseReader(new InputStreamReader(in, StandardCharsets.UTF_8)).getAsJsonObject();
    } catch (Exception ex) {
      return null;
    }
  }

  // ---------------------------------------------------------------------------------------- index

  static final class Index {
    final List<Category> categories = new ArrayList<>();
    final Map<String, Header> pages = new LinkedHashMap<>();
    final Map<String, String[]> milestones = new LinkedHashMap<>();
    final String[] start = new String[4];
    final Map<String, JsonObject> pageJson = new HashMap<>();
  }

  private static Index cached;

  static synchronized Index index() {
    if (cached != null) return cached;
    var idx = new Index();
    var root = read("index.json");
    if (root != null) {
      var start = root.getAsJsonObject("start");
      for (int i = 0; i < 4; i++) idx.start[i] = start != null && start.has("" + i) ? start.get("" + i).getAsString() : "welcome";
      for (var ce : root.getAsJsonArray("categories")) {
        var c = ce.getAsJsonObject();
        var list = new ArrayList<Header>();
        String cat = c.get("id").getAsString();
        for (var pe : c.getAsJsonArray("pages")) {
          var p = pe.getAsJsonObject();
          var see = new ArrayList<String>();
          if (p.has("see")) for (var s : p.getAsJsonArray("see")) see.add(s.getAsString());
          var h = new Header(p.get("id").getAsString(), cat, p.get("icon").getAsString(), p.get("title").getAsString(),
              p.has("summary") ? p.get("summary").getAsString() : "", p.has("unlock") ? p.get("unlock").getAsInt() : 0,
              p.has("banner") ? p.get("banner").getAsString() : "", see);
          list.add(h);
          idx.pages.put(h.id(), h);
        }
        idx.categories.add(new Category(cat, c.get("icon").getAsString(), c.get("title").getAsString(),
            c.has("summary") ? c.get("summary").getAsString() : "", list));
      }
      var ms = root.getAsJsonObject("milestones");
      if (ms != null)
        for (var e : ms.entrySet()) {
          var o = e.getValue().getAsJsonObject();
          idx.milestones.put(e.getKey(), new String[] {o.get("label").getAsString(), o.has("hint") ? o.get("hint").getAsString() : ""});
        }
    }
    cached = idx;
    return idx;
  }

  /** Drops every cache (used when the resource packs reload). */
  static synchronized void reload() {
    cached = null;
    pages.clear();
    recipeIndex = null;
  }

  static final Map<String, Page> pages = new HashMap<>();

  /** A page's blocks, parsed on first use and cached. Null when the file is missing or broken. */
  static synchronized Page page(String id) {
    if (pages.containsKey(id)) return pages.get(id);
    var root = read("pages/" + id + ".json");
    Page page = null;
    if (root != null) {
      var blocks = new ArrayList<Block>();
      int i = 0;
      for (var e : root.getAsJsonArray("blocks")) {
        var o = e.getAsJsonObject();
        blocks.add(new Block(o.get("t").getAsString(), i++, o));
      }
      page = new Page(id, List.copyOf(blocks));
    }
    pages.put(id, page);
    return page;
  }

  // ------------------------------------------------------------------------------------- language

  static String lang(String key, String english) {
    var l = Language.getInstance();
    return l.has(key) ? l.getOrDefault(key) : english;
  }

  private static final java.util.Map<Header, String> TITLES = new java.util.IdentityHashMap<>();
  private static final java.util.Map<Category, String> CAT_TITLES = new java.util.IdentityHashMap<>();
  private static Language titlesIn;

  private static void fresh() { // callers hold the class lock
    var l = Language.getInstance();
    if (titlesIn != l) {
      TITLES.clear();
      CAT_TITLES.clear();
      titlesIn = l;
    }
  }

  /** The title of a page in the language now spoken; the screen asks for dozens of them every frame, so each is looked up once per language. */
  static synchronized String title(Header h) {
    fresh();
    var t = TITLES.get(h);
    if (t == null) TITLES.put(h, t = lang(PREFIX + h.id() + ".title", h.title()));
    return t;
  }

  static String summary(Header h) {
    return lang(PREFIX + h.id() + ".summary", h.summary());
  }

  static synchronized String title(Category c) {
    fresh();
    var t = CAT_TITLES.get(c);
    if (t == null) CAT_TITLES.put(c, t = lang(PREFIX + "cat." + c.id() + ".title", c.title()));
    return t;
  }

  static String summary(Category c) {
    return lang(PREFIX + "cat." + c.id() + ".summary", c.summary());
  }

  static String milestone(String id) {
    var m = index().milestones.get(id);
    return lang(PREFIX + "ms." + id, m == null ? id : m[0]);
  }

  static String hint(String id) {
    var m = index().milestones.get(id);
    return lang(PREFIX + "ms." + id + ".hint", m == null ? "" : m[1]);
  }

  /** Key of a text field of a block: {@code noctis.guide.<page>.<block>} plus a sub path. */
  static String key(String page, int block, String sub) {
    return PREFIX + page + "." + block + (sub.isEmpty() ? "" : "." + sub);
  }

  /** The text of a block field in the player's language. A leading {@code =} marks a literal that is never translated. */
  static String text(String page, Block b, String sub, String english) {
    if (english.startsWith("=")) return english.substring(1);
    return lang(key(page, b.index(), sub), english);
  }

  // --------------------------------------------------------------------------------- inline markup

  /**
   * Inline markup in prose: {@code **bold**}, {@code `key`} for a keycap word and {@code [[page|label]]} for a
   * link to another page (the label may be left out). Links carry the page id in the style's insertion.
   */
  static MutableComponent rich(String s, int base, int link, int bold, int code) {
    var out = Component.empty();
    int i = 0;
    var plain = new StringBuilder();
    boolean strong = false;
    while (i < s.length()) {
      if (s.startsWith("**", i)) {
        flush(out, plain, strong ? Style.EMPTY.withColor(bold) : Style.EMPTY.withColor(base));
        strong = !strong;
        i += 2;
      } else if (s.startsWith("[[", i) && s.indexOf("]]", i) > 0) {
        flush(out, plain, strong ? Style.EMPTY.withColor(bold) : Style.EMPTY.withColor(base));
        int end = s.indexOf("]]", i);
        String body = s.substring(i + 2, end);
        int bar = body.indexOf('|');
        String id = bar < 0 ? body : body.substring(0, bar);
        String label = bar < 0 ? pageTitle(id) : body.substring(bar + 1);
        out.append(Component.literal(label).withStyle(Style.EMPTY.withColor(link).withUnderlined(true).withInsertion("page:" + id)));
        i = end + 2;
      } else if (s.charAt(i) == '`' && s.indexOf('`', i + 1) > 0) {
        flush(out, plain, strong ? Style.EMPTY.withColor(bold) : Style.EMPTY.withColor(base));
        int end = s.indexOf('`', i + 1);
        String cap = s.substring(i + 1, end);
        // `key:name` is the key bound to key.noctis.name right now, so the book never names a letter that was moved
        Component shown = cap.startsWith("key:") ? Component.keybind("key.noctis." + cap.substring(4)) : Component.literal(cap);
        out.append(Component.literal("[").append(shown).append("]").withStyle(Style.EMPTY.withColor(code)));
        i = end + 1;
      } else plain.append(s.charAt(i++));
    }
    flush(out, plain, strong ? Style.EMPTY.withColor(bold) : Style.EMPTY.withColor(base));
    return out;
  }

  private static void flush(MutableComponent out, StringBuilder plain, Style style) {
    if (plain.isEmpty()) return;
    out.append(Component.literal(plain.toString()).withStyle(style));
    plain.setLength(0);
  }

  static String pageTitle(String id) {
    var h = index().pages.get(id);
    return h == null ? id : title(h);
  }

  private static final java.util.regex.Pattern LINK_LABELLED = java.util.regex.Pattern.compile("\\[\\[([^|\\]]*)\\|([^\\]]*)\\]\\]");
  private static final java.util.regex.Pattern LINK_PLAIN = java.util.regex.Pattern.compile("\\[\\[([^\\]]*)\\]\\]");

  /** Plain text of a piece of markup (for the search index). The patterns are compiled once: every block of every page used to compile two of them. */
  static String strip(String s) {
    if (s.indexOf('[') < 0 && s.indexOf('*') < 0 && s.indexOf('`') < 0) return s;
    return LINK_PLAIN.matcher(LINK_LABELLED.matcher(s).replaceAll("$2")).replaceAll("$1").replace("**", "").replace("`", "");
  }

  // ----------------------------------------------------------------------------------------- recipes

  private static Map<String, List<String>> recipeIndex;

  /** Recipe files (under data/noctis/recipe, without .json) that make the given result item id. */
  static synchronized List<String> recipesFor(String result) {
    if (recipeIndex == null) {
      recipeIndex = new HashMap<>();
      var root = read("recipes.json");
      if (root != null)
        for (var e : root.entrySet()) {
          var list = new ArrayList<String>();
          for (var r : e.getValue().getAsJsonArray()) list.add(r.getAsString());
          recipeIndex.put(e.getKey(), list);
        }
    }
    return recipeIndex.getOrDefault(result, List.of());
  }

  /** The JSON of a recipe shipped in the mod (the same files the server loads), or null. */
  static JsonObject recipeJson(String file) {
    try (var in = Guide.class.getResourceAsStream("/data/noctis/recipe/" + file + ".json")) {
      if (in == null) return null;
      return JsonParser.parseReader(new InputStreamReader(in, StandardCharsets.UTF_8)).getAsJsonObject();
    } catch (Exception ex) {
      return null;
    }
  }

  // ----------------------------------------------------------------------------------------- progress

  /** What the server tells the client about its player: milestone bits and the numbers the pages gate on. */
  record Sync(long mask, int level, int pact, int line, int stage) implements CustomPacketPayload {
    static final Type<Sync> TYPE = new Type<>(Identifier.fromNamespaceAndPath("noctis", "guide"));
    static final StreamCodec<FriendlyByteBuf, Sync> CODEC =
        StreamCodec.of(
            (b, s) -> {
              b.writeLong(s.mask);
              b.writeVarInt(s.level);
              b.writeVarInt(s.pact);
              b.writeVarInt(s.line + 1);
              b.writeVarInt(s.stage);
            },
            b -> new Sync(b.readLong(), b.readVarInt(), b.readVarInt(), b.readVarInt() - 1, b.readVarInt()));

    public Type<Sync> type() {
      return TYPE;
    }

    boolean done(String milestone) {
      for (int i = 0; i < MILESTONES.length; i++) if (MILESTONES[i].equals(milestone)) return (mask >> i & 1) != 0;
      return false;
    }
  }

  /** The player's state as last sent by the server (client only; null before the first sync). */
  static volatile Sync progress;

  private static boolean deed(ServerPlayer p, String id) {
    var holder = p.level().getServer().getAdvancements().get(Identifier.fromNamespaceAndPath("noctis", id));
    return holder != null && p.getAdvancements().getOrStartProgress(holder).isDone();
  }

  /** Whether the player has reached a milestone. Every id of {@link #MILESTONES} is answered here. */
  static boolean reached(ServerPlayer p, String id) {
    return switch (id) {
      case "atlas" -> deed(p, "codex");
      case "pact" -> get(p, "path") != 0;
      case "oath" -> Bloodline.line(p) >= 0;
      case "seal" -> get(p, "seal") != 0;
      case "rite" -> deed(p, "rite");
      case "form" -> deed(p, "form");
      case "signature" -> deed(p, "signature");
      case "trial" -> get(p, "trials") != 0;
      case "stage2" -> stage(p) >= 2;
      case "elder" -> deed(p, "elder");
      case "sovereigns" -> get(p, "wins") == 7;
      case "stage3" -> stage(p) >= 3;
      case "vharn" -> get(p, "gateStage") >= 2;
      case "nyx" -> get(p, "gateStage") >= 3;
      case "gehena" -> deed(p, "gehena");
      case "kings" -> get(p, "royals") == 7;
      case "seraph" -> deed(p, "seraph");
      case "feed" -> deed(p, "feed");
      case "coffin" -> deed(p, "coffin");
      case "rune" -> deed(p, "rune");
      case "alchemy" -> deed(p, "alchemy");
      case "contract" -> deed(p, "contract");
      case "bounty" -> deed(p, "bounty");
      case "thrall" -> deed(p, "thrall");
      case "anvil" -> deed(p, "anvil");
      case "amulet" -> deed(p, "amulet");
      case "keystone" -> deed(p, "keystone");
      default -> false;
    };
  }

  static Sync snapshot(ServerPlayer p) {
    long mask = 0;
    for (int i = 0; i < MILESTONES.length; i++) if (reached(p, MILESTONES[i])) mask |= 1L << i;
    return new Sync(mask, rank(p), get(p, "path"), Bloodline.line(p), stage(p));
  }

  static void send(ServerPlayer p) {
    if (p.connection != null && p.connection.hasChannel(Sync.TYPE)) Perf.send(p, snapshot(p));
  }

  /** Blood Levels still missing before a page opens (0 when it is open). */
  static int gate(Header h, int level) {
    return Math.max(0, h.unlock() - level);
  }

  /** Every text field of a block, for search and validation: {sub path -> english}. */
  static Map<String, String> texts(Block b) {
    var out = new LinkedHashMap<String, String>();
    var j = b.json();
    for (String f : new String[] {"text", "cap", "title"}) if (j.has(f) && j.get(f).isJsonPrimitive()) out.put(f.equals("text") ? "" : f, j.get(f).getAsString());
    if (j.has("items")) {
      int n = 0;
      for (var e : j.getAsJsonArray("items")) out.put("" + n++, e.getAsString());
    }
    if (j.has("steps")) {
      int n = 0;
      for (var e : j.getAsJsonArray("steps")) {
        var o = e.getAsJsonObject();
        if (o.has("text")) out.put("" + n, o.get("text").getAsString());
        n++;
      }
    }
    if (j.has("head")) {
      int n = 0;
      for (var e : j.getAsJsonArray("head")) out.put("h" + n++, e.getAsString());
    }
    if (j.has("rows")) {
      int r = 0;
      for (var row : j.getAsJsonArray("rows")) {
        int c = 0;
        for (var cell : row.getAsJsonArray()) out.put(r + "." + c++, cell.getAsString());
        r++;
      }
    }
    return out;
  }
}
