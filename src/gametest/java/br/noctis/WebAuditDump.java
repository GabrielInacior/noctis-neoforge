package br.noctis;

import com.google.gson.JsonArray;
import com.google.gson.JsonObject;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;

/**
 * Writes the Blood Web as JSON for tools/web_audit.py when the environment variable NOCTIS_WEB_AUDIT names a file.
 * It runs inside the required GameTest, so the audit reads the real Java data (nodes, links, gates, art assignment
 * of every pact and bloodline, art numbers, point and experience curves) and never a hand mirror.
 */
final class WebAuditDump {
  private WebAuditDump() {}

  static void run() {
    String target = System.getenv("NOCTIS_WEB_AUDIT");
    if (target == null || target.isBlank()) return;
    var root = new JsonObject();
    root.addProperty("maxLevel", Web.MAX_LEVEL);
    root.addProperty("startPoints", Web.START_POINTS);
    root.addProperty("slots", Web.SLOTS);
    root.addProperty("per", Web.PER);
    root.addProperty("core", Web.CORE);
    var points = new JsonArray();
    var need = new JsonArray();
    for (int l = 1; l <= Web.MAX_LEVEL; l++) {
      points.add(Web.earned(l));
      need.add(Web.need(l));
    }
    root.add("earned", points);
    root.add("need", need);
    var spokes = new JsonArray();
    for (var s : Web.SPOKES) spokes.add(s);
    root.add("spokes", spokes);

    var nodes = new JsonArray();
    for (var n : Web.NODES) {
      var o = new JsonObject();
      o.addProperty("id", n.id());
      o.addProperty("kind", n.kind().name());
      o.addProperty("name", n.name() == null ? "" : n.name());
      o.addProperty("spoke", n.spoke());
      o.addProperty("x", n.x());
      o.addProperty("y", n.y());
      var stats = new JsonArray();
      for (int i = 0; i < n.stats().length; i++) {
        var st = new JsonObject();
        st.addProperty("stat", n.stats()[i].name());
        st.addProperty("value", n.values()[i]);
        stats.add(st);
      }
      o.add("stats", stats);
      var links = new JsonArray();
      for (int m : Web.LINKS.get(n.id())) links.add(m);
      o.add("links", links);
      o.addProperty("gate", Web.gateOf(n.id()));
      if (Web.TALENT_OF.containsKey(n.id())) o.addProperty("talent", Web.TALENT_OF.get(n.id()));
      if (Web.SLOT_OF.containsKey(n.id())) o.addProperty("slot", Web.SLOT_OF.get(n.id()));
      extra(o, n);
      nodes.add(o);
    }
    root.add("nodes", nodes);

    var arts = new JsonArray();
    for (var a : Arts.ALL) {
      var o = new JsonObject();
      o.addProperty("id", a.id());
      o.addProperty("name", a.name());
      o.addProperty("pact", a.pact());
      o.addProperty("line", a.line());
      o.addProperty("kind", a.kind().name());
      o.addProperty("level", a.level());
      o.addProperty("cost", a.cost());
      o.addProperty("cooldown", a.cooldown());
      o.addProperty("archetype", a.archetype());
      o.addProperty("style", Web.style(a));
      o.addProperty("info", a.info());
      var sp = a.line() < 0 ? null : Spellcraft.of(a.id());
      if (sp != null) {
        o.addProperty("shape", sp.shape().name());
        o.addProperty("dmg", sp.dmg());
        o.addProperty("count", sp.count());
        o.addProperty("size", sp.size());
        o.addProperty("dur", sp.dur());
        var fx = new JsonArray();
        for (var f : sp.fx()) fx.add(f);
        o.add("fx", fx);
        var self = new JsonArray();
        for (var f : sp.self()) self.add(f);
        o.add("self", self);
      }
      arts.add(o);
    }
    root.add("arts", arts);

    // The art held by each of the 30 slots, for every pact and bloodline.
    var builds = new JsonArray();
    for (int pact = 1; pact <= 3; pact++)
      for (int line : Bloodline.linesOf(pact)) {
        var o = new JsonObject();
        o.addProperty("pact", pact);
        o.addProperty("line", line);
        o.addProperty("lineId", Bloodline.LINES[line].id());
        var slots = new JsonArray();
        for (int a : Web.arts(pact, line)) slots.add(a < 0 ? "" : Arts.ALL.get(a).id());
        o.add("slots", slots);
        builds.add(o);
      }
    root.add("builds", builds);
    try {
      Path out = Path.of(target);
      if (out.getParent() != null) Files.createDirectories(out.getParent());
      Files.writeString(out, root.toString(), StandardCharsets.UTF_8);
    } catch (java.io.IOException e) {
      throw new IllegalStateException("Cannot write the Web audit: " + e.getMessage());
    }
  }

  /** Fields only the redesigned Web has: the level ring and the nodes that must be taken first. */
  static void extra(JsonObject o, Web.Node n) {
    o.addProperty("ring", n.ring());
    var req = new JsonArray();
    for (int r : Web.REQ.getOrDefault(n.id(), new int[0])) req.add(r);
    o.add("req", req);
  }
}
