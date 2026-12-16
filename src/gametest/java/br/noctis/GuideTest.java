package br.noctis;

import com.google.gson.JsonObject;
import com.google.gson.JsonParser;
import java.io.InputStreamReader;
import java.nio.charset.StandardCharsets;
import java.util.HashSet;
import java.util.Set;
import java.util.regex.Pattern;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.resources.Identifier;
import net.minecraft.server.level.ServerPlayer;

/**
 * The Guide book (docs/GUIDE.md): every page parses, every link, item, entity, recipe and milestone it names exists, every
 * text has its English lang key and the search text of the whole book can be built. The same rules run without a game in
 * tools/guide_check.py; this class runs them against the real registries.
 */
final class GuideTest {
  private GuideTest() {}

  static final Pattern LINK = Pattern.compile("\\[\\[([a-z0-9_]+)(?:\\|[^\\]]*)?\\]\\]");

  static JsonObject lang(String name) {
    try (var in = GuideTest.class.getResourceAsStream("/assets/noctis/lang/" + name + ".json")) {
      return JsonParser.parseReader(new InputStreamReader(in, StandardCharsets.UTF_8)).getAsJsonObject();
    } catch (Exception ex) {
      throw new IllegalStateException("lang file " + name, ex);
    }
  }

  static Identifier id(String s) {
    return s.contains(":") ? Identifier.parse(s) : Identifier.fromNamespaceAndPath("noctis", s);
  }

  static void run(GameTestHelper test, ServerPlayer p) {
    Guide.reload();
    var idx = Guide.index();
    var en = lang("en_us");
    var pt = lang("pt_br");
    test.assertTrue(idx.pages.size() >= 120, "The Guide has at least 120 pages, found " + idx.pages.size());
    test.assertTrue(idx.categories.size() >= 15, "The Guide has its chapters");
    for (var c : idx.categories) {
      test.assertTrue(!c.pages().isEmpty(), "Guide chapter without pages: " + c.id());
      test.assertTrue(en.has(Guide.PREFIX + "cat." + c.id() + ".title"), "Guide chapter title key: " + c.id());
      test.assertTrue(pt.has(Guide.PREFIX + "cat." + c.id() + ".title"), "Guide chapter pt_br title key: " + c.id());
    }
    for (int i = 0; i < 4; i++) test.assertTrue(idx.pages.containsKey(idx.start[i]), "Guide start page " + i + ": " + idx.start[i]);
    Set<String> milestones = new HashSet<>(java.util.List.of(Guide.MILESTONES));
    for (var m : idx.milestones.keySet()) test.assertTrue(milestones.contains(m), "Guide milestone is known to the server: " + m);
    for (var m : Guide.MILESTONES) {
      test.assertTrue(idx.milestones.containsKey(m), "Guide milestone is in the index: " + m);
      Guide.reached(p, m); // every id is answered without an exception
    }

    int texts = 0;
    for (var h : idx.pages.values()) {
      test.assertTrue(!h.title().isBlank(), "Guide page has an English title: " + h.id());
      test.assertTrue(en.has(Guide.PREFIX + h.id() + ".title") || h.title().startsWith("="), "Guide title key: " + h.id());
      test.assertTrue(pt.has(Guide.PREFIX + h.id() + ".title"), "Guide pt_br title key: " + h.id());
      test.assertTrue(h.unlock() >= 0 && h.unlock() <= 100, "Guide unlock level: " + h.id());
      for (var s : h.see()) test.assertTrue(idx.pages.containsKey(s), "Guide see-also target of " + h.id() + ": " + s);
      var page = Guide.page(h.id());
      test.assertTrue(page != null && !page.blocks().isEmpty(), "Guide page parses: " + h.id());
      for (var b : page.blocks()) {
        String where = h.id() + " block " + b.index() + " (" + b.type() + ")";
        for (var e : Guide.texts(b).entrySet()) {
          texts++;
          String text = e.getValue();
          if (text.startsWith("=")) continue;
          var key = Guide.key(h.id(), b.index(), e.getKey());
          test.assertTrue(en.has(key) && en.get(key).getAsString().equals(text), "Guide English key matches the page: " + where + " " + key);
          test.assertTrue(pt.has(key), "Guide pt_br key: " + where + " " + key);
          var m = LINK.matcher(text);
          while (m.find()) test.assertTrue(idx.pages.containsKey(m.group(1)), "Guide link target: " + where + " -> " + m.group(1));
        }
        switch (b.type()) {
          case "link" -> test.assertTrue(idx.pages.containsKey(b.str("page", "")), "Guide link block target: " + where);
          case "index" -> test.assertTrue(idx.categories.stream().anyMatch(c -> c.id().equals(b.str("cat", ""))), "Guide index block chapter: " + where);
          case "item" -> test.assertTrue(BuiltInRegistries.ITEM.containsKey(id(b.str("id", ""))), "Guide item: " + where + " " + b.str("id", ""));
          case "items" -> {
            for (var e : b.arr("ids")) test.assertTrue(BuiltInRegistries.ITEM.containsKey(id(e.getAsString())), "Guide item: " + where + " " + e.getAsString());
          }
          case "entity" -> {
            if (b.num("boss", -1) >= 0) test.assertTrue(b.num("boss", -1) < Dread.KINDS.length, "Guide boss index: " + where);
            else test.assertTrue(BuiltInRegistries.ENTITY_TYPE.containsKey(id(b.str("id", ""))), "Guide entity: " + where + " " + b.str("id", ""));
          }
          case "fiend" -> test.assertTrue(BuiltInRegistries.ENTITY_TYPE.containsKey(id(b.str("id", ""))), "Guide fiend: " + where + " " + b.str("id", ""));
          case "boss" -> test.assertTrue(b.num("boss", -1) >= 0 && b.num("boss", -1) < Dread.KINDS.length, "Guide boss index: " + where);
          case "recipe" -> {
            if (b.json().has("result")) {
              var files = Guide.recipesFor(b.str("result", ""));
              test.assertTrue(!files.isEmpty(), "Guide recipe has a source: " + where + " " + b.str("result", ""));
              for (var f : files) test.assertTrue(Guide.recipeJson(f) != null, "Guide recipe file exists: " + where + " " + f);
              test.assertTrue(BuiltInRegistries.ITEM.containsKey(id(b.str("result", ""))), "Guide recipe result is an item: " + where);
            } else test.assertTrue(Guide.recipeJson(b.str("id", "")) != null, "Guide recipe file exists: " + where);
          }
          case "check" -> {
            for (var s : b.arr("steps")) {
              var step = s.getAsJsonObject().get("id").getAsString();
              test.assertTrue(milestones.contains(step), "Guide checklist milestone: " + where + " " + step);
            }
          }
          case "img" -> test.assertTrue(b.num("w", 0) > 0 && b.num("h", 0) > 0, "Guide picture size: " + where);
          default -> {}
        }
      }
    }
    test.assertTrue(texts > 1500, "The search index has text to find, found " + texts + " fields");
  }
}
