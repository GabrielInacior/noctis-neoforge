package br.noctis;

import com.google.gson.JsonArray;
import com.google.gson.JsonElement;
import com.google.gson.JsonObject;
import com.google.gson.JsonParser;
import java.io.IOException;
import java.io.InputStreamReader;
import java.io.Reader;
import java.nio.charset.StandardCharsets;
import java.util.ArrayList;
import java.util.Collections;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

/**
 * The compiled dialogue data (data/noctis/dialogue, written by tools/dialogue_build.py): scripts, tone tables and the quest text
 * banks. Read once, from the mod's own resources, and immutable afterwards. Text fields hold translation keys.
 */
final class DialogueScripts {
  private DialogueScripts() {}

  record Option(String text, String go, List<String> cond, List<String> effects, QuestData.Weight weight, boolean show, String why, String confirm) {}

  record Node(String id, String line, List<Option> options, boolean end, String speaker) {}

  record Script(String id, String speaker, List<String> tags, Map<String, Node> nodes) {
    boolean has(String tag) {
      return tags.contains(tag);
    }

    /** The value of the first tag with this prefix ("char:", "arc:", "kind:"), or "". */
    String tag(String prefix) {
      for (var t : tags) if (t.startsWith(prefix)) return t.substring(prefix.length());
      return "";
    }
  }

  private static Map<String, Script> scripts;
  private static Map<String, Map<String, List<String>>> tones;
  private static Map<String, Map<String, Map<String, List<String>>>> quests;

  /**
   * Reads the 386 dialogue files on a thread of their own while the server starts: the first line spoken used to stall a tick for about 150 ms
   * (docs/PERFORMANCE.md). The story tables and the list of delivered scenes are built there too, as the first Story step of the first player cost 2.7 to 5 ms.
   */
  static void preload() {
    var t = new Thread(() -> {
      load();
      Story.load();
      Story.delivered();
    }, "noctis-dialogue-load");
    t.setDaemon(true);
    t.start();
  }

  static Map<String, Script> scripts() {
    load();
    return scripts;
  }

  static Script get(String id) {
    return scripts().get(id);
  }

  /** The variants of a rule-built line, or an empty list. */
  static List<String> tone(String tone, String topic) {
    load();
    return tones.getOrDefault(tone, Map.of()).getOrDefault(topic, List.of());
  }

  /** The variants of a quest text: family, tone (house, pack, order), part (title, premise, ...). */
  static List<String> questText(String family, String tone, String part) {
    load();
    return quests.getOrDefault(family, Map.of()).getOrDefault(tone, Map.of()).getOrDefault(part, List.of());
  }

  private static JsonObject read(String name) {
    var in = DialogueScripts.class.getResourceAsStream("/data/noctis/dialogue/" + name);
    if (in == null) throw new IllegalStateException("Missing dialogue file " + name);
    try (Reader r = new InputStreamReader(in, StandardCharsets.UTF_8)) {
      return JsonParser.parseReader(r).getAsJsonObject();
    } catch (IOException e) {
      throw new IllegalStateException(e);
    }
  }

  private static List<String> strings(JsonElement e) {
    if (e == null || !e.isJsonArray()) return List.of();
    var out = new ArrayList<String>();
    for (var x : e.getAsJsonArray()) out.add(x.getAsString());
    return List.copyOf(out);
  }

  private static String str(JsonObject o, String key) {
    var e = o.get(key);
    return e == null ? "" : e.getAsString();
  }

  private static synchronized void load() {
    if (scripts != null) return;
    var all = new LinkedHashMap<String, Script>();
    var log = org.slf4j.LoggerFactory.getLogger("noctis");
    try {
      for (var idEl : read("index.json").getAsJsonArray("scripts")) {
        var id = idEl.getAsString();
        try {
          var j = read(id + ".json");
          var nodes = new LinkedHashMap<String, Node>();
          for (var ne : j.getAsJsonObject("nodes").entrySet()) {
            var n = ne.getValue().getAsJsonObject();
            var options = new ArrayList<Option>();
            JsonArray os = n.has("options") ? n.getAsJsonArray("options") : new JsonArray();
            for (var oe : os) {
              var o = oe.getAsJsonObject();
              var w =
                  switch (str(o, "weight")) {
                    case "major" -> QuestData.Weight.MAJOR;
                    case "defining" -> QuestData.Weight.DEFINING;
                    default -> QuestData.Weight.MINOR;
                  };
              options.add(new Option(str(o, "text"), str(o, "go"), strings(o.get("if")), strings(o.get("do")), w, o.has("show") && o.get("show").getAsBoolean(), str(o, "why"), str(o, "confirm")));
            }
            nodes.put(ne.getKey(), new Node(ne.getKey(), str(n, "line"), List.copyOf(options), n.has("end") && n.get("end").getAsBoolean(), str(n, "speaker")));
          }
          all.put(id, new Script(id, str(j, "speaker"), strings(j.get("tags")), Collections.unmodifiableMap(nodes)));
        } catch (RuntimeException e) {
          log.error("[Dialogue] script {} does not load", id, e);
        }
      }
      var t = new LinkedHashMap<String, Map<String, List<String>>>();
      for (var tone : read("tones.json").entrySet()) {
        var topics = new LinkedHashMap<String, List<String>>();
        for (var topic : tone.getValue().getAsJsonObject().entrySet()) topics.put(topic.getKey(), strings(topic.getValue()));
        t.put(tone.getKey(), topics);
      }
      var q = new LinkedHashMap<String, Map<String, Map<String, List<String>>>>();
      for (var fam : read("quest_text.json").entrySet()) {
        var byTone = new LinkedHashMap<String, Map<String, List<String>>>();
        for (var tone : fam.getValue().getAsJsonObject().entrySet()) {
          var parts = new LinkedHashMap<String, List<String>>();
          for (var part : tone.getValue().getAsJsonObject().entrySet()) parts.put(part.getKey(), strings(part.getValue()));
          byTone.put(tone.getKey(), parts);
        }
        q.put(fam.getKey(), byTone);
      }
      tones = t;
      quests = q;
    } catch (RuntimeException e) {
      log.error("[Dialogue] the dialogue data does not load", e);
      tones = Map.of();
      quests = Map.of();
    }
    scripts = Collections.unmodifiableMap(all);
  }
}
