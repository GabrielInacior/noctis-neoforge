package br.noctis;

import com.google.gson.JsonObject;
import com.google.gson.JsonParser;
import java.io.InputStreamReader;
import java.nio.charset.StandardCharsets;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;

/**
 * The catalogues (docs/TRADE.md): {@code data/noctis/trade/trade.json}, written by {@code tools/trade_data.py}. What every item is worth
 * ({@link Value}, in silver pennies) and what every shop sells ({@link Ware}) and buys (groups of values).
 */
final class TradeData {
  private TradeData() {}

  /** {@code buy}: what a shop asks is built on it. {@code sell}: what a shop pays is built on it (never above buy). */
  record Value(double buy, double sell, String group) {}

  /**
   * One line of a shop: a bundle of {@code n}, {@code stock} bundles that come back {@code restock} at a time every {@code every} days.
   * {@code rot} 1 to 4 is a line that is only on the shelf one turn in four (0: always); {@code spec} is the house's own trade.
   */
  record Ware(String item, int n, int stock, int restock, int every, int tier, int level, String cost, int costCount, int pact, int rot,
      boolean spec) {}

  record Shop(String key, List<Ware> wares, List<String> wants, List<String> favour, List<String> taboo) {}

  static final Map<String, Value> VALUES = new HashMap<>();
  static final Map<String, Shop> SHOPS = new HashMap<>();

  static {
    var in = TradeData.class.getResourceAsStream("/data/noctis/trade/trade.json");
    if (in == null) throw new IllegalStateException("trade.json is missing");
    try (var r = new InputStreamReader(in, StandardCharsets.UTF_8)) {
      var root = JsonParser.parseReader(r).getAsJsonObject();
      for (var e : root.getAsJsonObject("values").entrySet()) {
        var a = e.getValue().getAsJsonArray();
        VALUES.put(full(e.getKey()), new Value(a.get(0).getAsDouble(), a.get(1).getAsDouble(), a.get(2).getAsString()));
      }
      for (var e : root.getAsJsonObject("shops").entrySet()) {
        var s = e.getValue().getAsJsonObject();
        var wares = new ArrayList<Ware>();
        for (var x : s.getAsJsonArray("wares")) wares.add(ware(x.getAsJsonObject()));
        SHOPS.put(e.getKey(), new Shop(e.getKey(), List.copyOf(wares), strings(s, "wants", false), strings(s, "favour", true), strings(s, "taboo", true)));
      }
    } catch (java.io.IOException ex) {
      throw new IllegalStateException(ex);
    }
  }

  private static Ware ware(JsonObject o) {
    return new Ware(full(o.get("item").getAsString()), o.get("n").getAsInt(), o.get("stock").getAsInt(), o.get("restock").getAsInt(), o.get("every").getAsInt(),
        o.get("tier").getAsInt(), o.get("level").getAsInt(), o.has("cost") ? full(o.get("cost").getAsString()) : null,
        o.has("costCount") ? o.get("costCount").getAsInt() : 0, o.has("pact") ? o.get("pact").getAsInt() : 0,
        o.has("rot") ? o.get("rot").getAsInt() : 0, o.has("spec") && o.get("spec").getAsBoolean());
  }

  private static List<String> strings(JsonObject o, String key, boolean items) {
    var out = new ArrayList<String>();
    for (var x : o.getAsJsonArray(key)) out.add(items ? full(x.getAsString()) : x.getAsString());
    return List.copyOf(out);
  }

  /** Every id in these maps carries its namespace. */
  static String full(String id) {
    return id.indexOf(':') >= 0 ? id : "noctis:" + id;
  }

  static Shop shop(String key) {
    return SHOPS.get(key);
  }
}
