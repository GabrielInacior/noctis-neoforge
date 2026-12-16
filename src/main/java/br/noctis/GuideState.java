package br.noctis;

import com.google.gson.Gson;
import com.google.gson.JsonArray;
import com.google.gson.JsonObject;
import com.google.gson.JsonParser;
import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.*;
import net.minecraft.client.Minecraft;

/**
 * What a player keeps of the Guide on this computer: up to eight bookmarks, the pages read most
 * recently and the last page open. Saved in {@code config/noctis-guide.json}, one entry per player
 * UUID, so a shared PC keeps each character's own notes. Client only.
 */
final class GuideState {
  static final int MAX_BOOKMARKS = 8, MAX_RECENT = 6;
  final List<String> bookmarks = new ArrayList<>();
  final List<String> recent = new ArrayList<>();
  String last = "";
  private final String uuid;

  private GuideState(String uuid) {
    this.uuid = uuid;
  }

  static Path file() {
    return Minecraft.getInstance().gameDirectory.toPath().resolve("config").resolve("noctis-guide.json");
  }

  static GuideState load() {
    var mc = Minecraft.getInstance();
    var s = new GuideState(mc.player == null ? "local" : mc.player.getUUID().toString());
    try {
      var f = file();
      if (Files.exists(f)) {
        var all = JsonParser.parseString(Files.readString(f, StandardCharsets.UTF_8)).getAsJsonObject();
        if (all.has(s.uuid)) {
          var o = all.getAsJsonObject(s.uuid);
          for (var e : o.getAsJsonArray("bookmarks")) if (s.bookmarks.size() < MAX_BOOKMARKS) s.bookmarks.add(e.getAsString());
          for (var e : o.getAsJsonArray("recent")) if (s.recent.size() < MAX_RECENT) s.recent.add(e.getAsString());
          if (o.has("last")) s.last = o.get("last").getAsString();
        }
      }
    } catch (IOException | RuntimeException ex) {
      // A damaged file only loses the bookmarks.
    }
    s.prune();
    return s;
  }

  /** Forgets pages that no longer exist (a pack or an update removed them). */
  void prune() {
    var pages = Guide.index().pages;
    bookmarks.removeIf(p -> !pages.containsKey(p));
    recent.removeIf(p -> !pages.containsKey(p));
    if (!pages.containsKey(last)) last = "";
  }

  void save() {
    try {
      var f = file();
      JsonObject all = new JsonObject();
      if (Files.exists(f)) {
        try {
          all = JsonParser.parseString(Files.readString(f, StandardCharsets.UTF_8)).getAsJsonObject();
        } catch (RuntimeException ex) {
          all = new JsonObject();
        }
      }
      var o = new JsonObject();
      o.add("bookmarks", arr(bookmarks));
      o.add("recent", arr(recent));
      o.addProperty("last", last);
      all.add(uuid, o);
      Files.createDirectories(f.getParent());
      Files.writeString(f, new Gson().toJson(all), StandardCharsets.UTF_8);
    } catch (IOException ex) {
      // Not being able to save is not worth interrupting the game.
    }
  }

  private static JsonArray arr(List<String> list) {
    var a = new JsonArray();
    for (var s : list) a.add(s);
    return a;
  }

  boolean marked(String page) {
    return bookmarks.contains(page);
  }

  /** Toggles a bookmark. Returns false when the page could not be added because eight are already set. */
  boolean toggle(String page) {
    if (bookmarks.remove(page)) {
      save();
      return true;
    }
    if (bookmarks.size() >= MAX_BOOKMARKS) return false;
    bookmarks.add(page);
    save();
    return true;
  }

  void visit(String page) {
    last = page;
    recent.remove(page);
    recent.addFirst(page);
    while (recent.size() > MAX_RECENT) recent.removeLast();
    save();
  }
}
