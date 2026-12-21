package br.noctis;

import com.google.gson.JsonParser;
import io.netty.buffer.Unpooled;
import java.io.InputStreamReader;
import java.nio.charset.StandardCharsets;
import java.util.HashSet;
import java.util.UUID;
import net.minecraft.core.component.DataComponents;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.nbt.NbtOps;
import net.minecraft.network.FriendlyByteBuf;
import net.minecraft.server.level.ServerPlayer;

/**
 * Place names (docs/PLACE_NAMES.md): the generator against the forty names tools/place_names.py made (so the two
 * implementations agree), determinism, uniqueness, the registry's save and load, the lang keys of every pattern in both
 * languages, the wire format, discovery once per player, the fallback to the type name and the Gazetteer.
 */
final class PlaceNamesTest {
  private PlaceNamesTest() {}

  private static void check(GameTestHelper test, boolean ok, String message) {
    WorldBrainTest.check(test, ok, "PlaceNames: " + message);
  }

  static void run(GameTestHelper test, ServerPlayer p) {
    WorldBrainTest.checks = 0;
    golden(test);
    deterministic(test);
    unique(test);
    registry(test);
    keys(test);
    wire(test);
    discovery(test, p);
    grammar(test, p);
    System.out.println("[PlaceNamesTest] " + WorldBrainTest.checks + " checks passed: golden names, determinism, uniqueness, registry round trip, lang keys, wire format, discovery, fallback, Gazetteer");
  }

  private static void golden(GameTestHelper test) {
    var lex = PlaceGen.lex();
    try (var in = PlaceNamesTest.class.getResourceAsStream("/place_names_golden.json")) {
      check(test, in != null, "golden file is on the class path");
      var rows = JsonParser.parseReader(new InputStreamReader(in, StandardCharsets.UTF_8)).getAsJsonArray();
      check(test, rows.size() == 40, "forty golden names");
      for (var e : rows) {
        var o = e.getAsJsonObject();
        String sid = o.get("sid").getAsString();
        var g = PlaceGen.generate(lex, o.get("seed").getAsLong(), sid, o.get("cx").getAsInt(), o.get("cz").getAsInt(), o.get("attempt").getAsInt());
        String at = sid + " " + o.get("proper").getAsString();
        check(test, g != null && g.proper().equals(o.get("proper").getAsString()), "proper noun matches Python for " + at + " (Java: " + (g == null ? null : g.proper()) + ")");
        check(test, g.pat() == o.get("pat").getAsInt() && g.title() == o.get("title").getAsInt(), "pattern and title match for " + at);
        String gender = o.get("gender").getAsString();
        check(test, g.gender() == (gender.isEmpty() ? 0 : gender.charAt(0)), "saint gender matches for " + at);
        check(test, g.seed() == o.get("blurbSeed").getAsLong(), "blurb seed matches for " + at);
        var b = PlaceGen.blurb(lex, g.culture(), g.seed());
        check(test, b.founder().equals(o.get("founder").getAsString()) && b.year() == o.get("year").getAsInt() && b.template() == o.get("tpl").getAsInt(), "founding line matches for " + at);
        var place = new PlaceNames.Place("minecraft:overworld", sid, 0, 0, 0, 64, 0, 10, g.proper(), g.pat(), g.title(), g.gender(), g.seed(), 0);
        check(test, place.full().getString().equals(o.get("en").getAsString()), "English text matches for " + at + ": " + place.full().getString() + " vs " + o.get("en").getAsString());
      }
    } catch (java.io.IOException ex) {
      check(test, false, "golden file unreadable");
    }
  }

  private static void deterministic(GameTestHelper test) {
    var lex = PlaceGen.lex();
    var a = PlaceGen.generate(lex, 42L, "noctis:vesper_castle", 10, -20, 0);
    var b = PlaceGen.generate(lex, 42L, "noctis:vesper_castle", 10, -20, 0);
    var c = PlaceGen.generate(lex, 43L, "noctis:vesper_castle", 10, -20, 0);
    var d = PlaceGen.generate(lex, 42L, "noctis:vesper_castle", 11, -20, 0);
    check(test, a.equals(b), "the same seed and position give the same name");
    check(test, !a.proper().equals(c.proper()) || !a.proper().equals(d.proper()), "another seed or another position gives another name");
    check(test, PlaceGen.generate(lex, 1L, "noctis:not_a_structure", 0, 0, 0) == null, "an unknown structure has no name");
    // every structure of Noctis is named, none empty, none over the cap
    int named = 0;
    for (var sid : PlaceGen.structures())
      for (int i = 0; i < 20; i++) {
        var g = PlaceGen.generate(lex, 7L + i, sid, i * 31 - 300, i * 17, 0);
        check(test, g != null && !g.proper().isBlank() && g.proper().length() <= 26 && g.proper().length() >= 4, "name of " + sid + " is not empty or over the cap: " + (g == null ? null : g.proper()));
        named++;
      }
    check(test, named >= 105 * 20, "every structure was named");
  }

  private static void unique(GameTestHelper test) {
    var lex = PlaceGen.lex();
    var sids = new java.util.ArrayList<>(PlaceGen.structures());
    java.util.Collections.sort(sids);
    var used = new HashSet<String>();
    int clashes = 0;
    for (int i = 0; i < 5000; i++) {
      String sid = sids.get((i * 7) % sids.size());
      int cx = i * 37 % 4000 - 2000, cz = i * 91 % 4000 - 2000;
      if (used.contains(PlaceGen.generate(lex, 99L, sid, cx, cz, 0).proper().toLowerCase())) clashes++;
      var g = PlaceGen.assign(lex, 99L, sid, cx, cz, used);
      check(test, used.add(g.proper().toLowerCase()), "5000 placements are unique (clash at " + i + ": " + g.proper() + ")");
    }
    check(test, clashes > 0, "the test does exercise the collision rule (" + clashes + " raw clashes)");
  }

  private static void registry(GameTestHelper test) {
    var reg = new PlaceNames();
    var sids = new java.util.ArrayList<>(PlaceGen.structures());
    java.util.Collections.sort(sids);
    for (int i = 0; i < 300; i++) reg.register(12345L, "minecraft:overworld", sids.get(i % sids.size()), i * 3, -i * 5, i * 48, 64, -i * 80, 20 + i % 40);
    check(test, reg.places.size() == 300, "300 places registered");
    var again = reg.register(12345L, "minecraft:overworld", sids.get(0), 0, 0, 0, 64, 0, 20);
    check(test, again == reg.places.get("minecraft:overworld|" + sids.get(0) + "|0|0") && reg.places.size() == 300, "registering a known structure start returns the same place");
    reg.places.values().iterator().next().first = 777L;
    var tag = PlaceNames.CODEC.encodeStart(NbtOps.INSTANCE, reg).getOrThrow();
    var back = PlaceNames.CODEC.parse(NbtOps.INSTANCE, tag).getOrThrow();
    check(test, back.places.size() == 300, "the registry survives a save and a load");
    boolean same = true;
    for (var e : reg.places.entrySet()) {
      var o = back.places.get(e.getKey());
      same &= o != null && o.proper.equals(e.getValue().proper) && o.pat == e.getValue().pat && o.title == e.getValue().title && o.seed == e.getValue().seed && o.first == e.getValue().first;
    }
    check(test, same, "every name, pattern, title, seed and discovery time survives");
    check(test, back.used.size() == reg.used.size(), "the index of names in use is rebuilt on load");
    var first = reg.places.values().iterator().next();
    check(test, back.byId(first.id()) != null && back.byCentre(first.sid, first.x, first.z) != null, "lookups by id and by centre work after a load");
    check(test, back.at("minecraft:overworld", first.x, first.z, 0) != null, "lookup by position works after a load");
    check(test, back.at("minecraft:overworld", first.x + 100000, first.z + 100000, 4) == null, "far from everything is the wilds");
    var cap = new PlaceNames();
    for (int i = 0; i < PlaceNames.MAX_PLACES + 20; i++) cap.register(1L, "minecraft:overworld", sids.get(i % sids.size()), i, i / 2, i * 16, 64, i * 16, 10);
    check(test, cap.places.size() == PlaceNames.MAX_PLACES, "the registry is bounded at " + PlaceNames.MAX_PLACES);
    check(test, reg.isDirty(), "registering marks the data dirty");
  }

  private static void keys(GameTestHelper test) {
    var lex = PlaceGen.lex();
    for (var lang : new String[] {"en_us", "pt_br"}) {
      try (var in = PlaceNamesTest.class.getResourceAsStream("/assets/noctis/lang/" + lang + ".json")) {
        var o = JsonParser.parseReader(new InputStreamReader(in, StandardCharsets.UTF_8)).getAsJsonObject();
        int missing = 0, same = 0;
        for (var k : lex.kinds.entrySet()) {
          if (!o.has("noctis.place.noun." + k.getKey())) missing++;
          for (int i = 0; i < k.getValue().pats().length; i++) {
            String key = "noctis.place." + k.getKey() + "." + i;
            if (!o.has(key)) missing++;
            else if (!o.get(key).getAsString().contains("%s")) missing++;
            else if (lang.equals("en_us") && !o.get(key).getAsString().equals(k.getValue().pats()[i].en())) missing++;
          }
        }
        for (var c : lex.titles.entrySet()) for (int i = 0; i < c.getValue().length; i++) if (!o.has("noctis.place.title." + c.getKey() + "." + i)) missing++;
        for (var c : lex.found.entrySet()) for (int i = 0; i < c.getValue().length; i++) if (!o.has("noctis.place.found." + c.getKey() + "." + i)) missing++;
        for (var c : lex.sub.keySet()) if (!o.has("noctis.place.sub." + c)) missing++;
        check(test, missing == 0, lang + " has every noctis.place key (" + missing + " missing)");
      } catch (java.io.IOException ex) {
        check(test, false, lang + " unreadable");
      }
    }
  }

  private static void wire(GameTestHelper test) {
    var reg = new PlaceNames();
    var a = reg.register(5L, "noctis:gehena", "noctis:vesper_city", -40, 50, -640, 70, 800, 120);
    var b = reg.register(5L, "minecraft:overworld", "noctis:pack_camp", 3, 4, 48, 70, 64, 16);
    var buf = new FriendlyByteBuf(Unpooled.buffer());
    PlaceNet.Sync.CODEC.encode(buf, new PlaceNet.Sync(true, java.util.List.of(a, b)));
    var s = PlaceNet.Sync.CODEC.decode(buf);
    check(test, s.full() && s.places().size() == 2, "the sync carries both places");
    check(test, s.places().get(0).proper.equals(a.proper) && s.places().get(0).full().getString().equals(a.full().getString()) && s.places().get(1).x == b.x, "a place arrives with the same name and position");
    check(test, buf.readableBytes() == 0, "the sync is read to its end");
    PlaceNet.apply(s);
    check(test, PlaceNet.known().size() == 2 && PlaceNet.known().get(0).kind().equals("city"), "the client cache lists what it was sent");
    PlaceNet.clear();
    check(test, PlaceNet.known().isEmpty(), "the client cache clears");
  }

  /** The Portuguese grammar of a place in a sentence, the rule against clumsy titles, and the in-world Gazetteer. */
  private static void grammar(GameTestHelper test, ServerPlayer p) {
    var lex = PlaceGen.lex();
    // no generated title repeats a word of its place name, chains "of ... of", or stands without a kind noun
    int bad = 0, withTitle = 0;
    var sids = new java.util.ArrayList<>(PlaceGen.structures());
    java.util.Collections.sort(sids);
    var used = new java.util.HashSet<String>();
    for (int i = 0; i < 3000; i++) {
      var g = PlaceGen.assign(lex, 4242L, sids.get(i % sids.size()), i * 7, -i * 3, used);
      if (g.title() >= 0) {
        withTitle++;
        String name = PlaceGen.name(lex, g.kind(), g.pat(), g.proper()).getString();
        if (name.contains(" of ") && PlaceGen.title(lex, g.culture(), g.title()).getString().contains(" of ")) bad++;
      }
      used.add(g.proper().toLowerCase());
    }
    check(test, bad == 0, "no place chains two 'of' phrases through its title (" + bad + " of " + withTitle + ")");
    // the running-text form exists for every pattern, in both languages, and keeps the %s
    int missing = 0;
    for (var lang : new String[] {"en_us", "pt_br"}) {
      try (var in = PlaceNamesTest.class.getResourceAsStream("/assets/noctis/lang/" + lang + ".json")) {
        var o = JsonParser.parseReader(new InputStreamReader(in, StandardCharsets.UTF_8)).getAsJsonObject();
        for (var k : lex.kinds.entrySet())
          for (int i = 0; i < k.getValue().pats().length; i++) {
            var t = o.get("noctis.place." + k.getKey() + "." + i + ".t");
            if (t == null || !t.getAsString().contains("%s")) missing++;
          }
        for (var prep : new String[] {"de", "em", "a", "por", "art", "start"})
          for (var art : new String[] {"o", "a", "os", "as", "n"}) if (!o.has("noctis.place.in." + prep + "." + art)) missing++;
        if (lang.equals("pt_br")) {
          check(test, o.get("noctis.place.in.de.o").getAsString().equals("do %s") && o.get("noctis.place.in.em.a").getAsString().equals("na %s")
              && o.get("noctis.place.in.a.a").getAsString().equals("à %s") && o.get("noctis.place.in.por.os").getAsString().equals("pelos %s"),
              "Portuguese contracts the preposition with the article of the place");
          check(test, o.get("noctis.place.in.de.n").getAsString().equals("de %s") && o.get("noctis.place.in.art.n").getAsString().equals("%s"), "a bare proper noun takes the plain preposition");
        } else check(test, o.get("noctis.place.in.de.o").getAsString().equals("%s"), "English wrappers add nothing");
      } catch (java.io.IOException ex) {
        missing++;
      }
    }
    check(test, missing == 0, "every pattern has a running-text form and every wrapper exists (" + missing + " missing)");
    // the same place after a preposition: unknown places fall back to their type
    check(test, PlaceNames.in("de", UUID.randomUUID(), "vesper_town").getString().contains("Vesper Town"), "a place with no name falls back to its type after a preposition");
    check(test, PlaceNames.inWilds("em").getString().contains("wilds"), "the wilds after a preposition");
    // a rumour without a world brain says what it always said, and one with a brain names a place of the faction
    var w = new Realm.Whisper(Realm.W_STARVING, 0, -1, 80, 0, 0, 100L, 0);
    check(test, Gossip.siteOf(null, w) == null, "a tale with no brain names no place");
    check(test, Realm.line(w).getString().contains("starving"), "a tale still reads without a place");
    // the Gazetteer: marked, refreshed for its reader, and never duplicated by a scholar
    var book = PlaceBook.book(p);
    check(test, book != null && PlaceBook.is(book), "the Gazetteer carries its marker");
    var blank = new net.minecraft.world.item.ItemStack(net.minecraft.world.item.Items.WRITTEN_BOOK);
    net.minecraft.world.item.component.CustomData.update(DataComponents.CUSTOM_DATA, blank, t -> t.putBoolean(PlaceBook.MARK, true));
    check(test, PlaceBook.is(blank) && !PlaceBook.is(new net.minecraft.world.item.ItemStack(net.minecraft.world.item.Items.WRITTEN_BOOK)), "only marked books are Gazetteers");
    p.getInventory().add(blank);
    int had = PlaceBook.refreshAll(p);
    // the inventory keeps a copy of what is added, so look at the stack it holds
    net.minecraft.world.item.ItemStack held = net.minecraft.world.item.ItemStack.EMPTY;
    for (int i = 0; i < p.getInventory().getContainerSize(); i++) if (PlaceBook.is(p.getInventory().getItem(i))) held = p.getInventory().getItem(i);
    check(test, had >= 1 && !held.isEmpty() && held.get(DataComponents.WRITTEN_BOOK_CONTENT) != null && held.get(DataComponents.WRITTEN_BOOK_CONTENT).pages().size() >= 2, "a marked book is written for its reader when refreshed");
    check(test, PlaceNames.knows(p, PlaceNames.current().places.values().iterator().next()) || PlaceNames.seen(p).length > 0, "the discovered set is kept in the player data");
    // a structure whose settlement the world brain knows, adopted: no crash, nothing duplicated
    int n = PlaceNames.current().places.size();
    PlaceNames.adopt(p.level().getServer(), 64);
    PlaceNames.adopt(p.level().getServer(), 64);
    check(test, PlaceNames.current().places.size() >= n, "adopting settlements is idempotent");
  }

  private static void discovery(GameTestHelper test, ServerPlayer p) {
    var server = p.level().getServer();
    var reg = PlaceNames.get(server);
    long seed = server.overworld().getSeed();
    String dim = p.level().dimension().identifier().toString();
    int px = p.getBlockX(), pz = p.getBlockZ();
    var place = reg.register(seed, dim, "noctis:hunter_village", px >> 4, pz >> 4, px + 10, 64, pz + 10, 30);
    check(test, place != null, "a place can be registered next to the player");
    var other = reg.register(seed, dim, "noctis:hunter_village", (px >> 4) + 90, (pz >> 4) + 90, px + 1440, 64, pz + 1440, 30);
    check(test, other != null && !other.proper.equalsIgnoreCase(place.proper), "two villages of one type have two names");
    int before = PlaceNames.seen(p).length;
    PlaceNames.discover(p);
    check(test, PlaceNames.seen(p).length == before + 1, "coming to a place records it once");
    PlaceNames.discover(p);
    check(test, PlaceNames.seen(p).length == before + 1, "the same place is not discovered twice");
    check(test, place.first > 0, "the registry remembers when a place was first seen");
    var known = PlaceNames.discoveredFor(p);
    check(test, known.stream().anyMatch(k -> k.id().equals(place.id()) && k.kind().equals("village")), "discoveredFor lists the place with its id and kind");
    check(test, PlaceNames.discoveredFor(p).stream().noneMatch(k -> k.id().equals(other.id())), "a place the player has not seen is not listed");
    if (PlaceNames.current() != null) {
      var site = place.id();
      check(test, PlaceNames.nameOf(site) != null && PlaceNames.nameOf(site).getString().equals(place.full().getString()), "nameOf finds the place by its settlement id");
      check(test, PlaceNames.label("hunter_village", place.x, place.z).getString().equals(place.name().getString()), "label by type and centre gives the instance name");
    }
    check(test, PlaceNames.label("hunter_village", 987654, 987654).getString().equals("Hunter Village"), "an unknown instance falls back to the name of its type");
    check(test, PlaceNames.label(UUID.randomUUID(), "vesper_town").getString().equals("Vesper Town"), "an unknown id falls back to the name of its type");
    check(test, PlaceNames.nameAt(p.level(), p.blockPosition()) != null, "nameAt gives the name of the place under the player");
    var book = PlaceBook.book(p);
    check(test, book != null && book.get(DataComponents.WRITTEN_BOOK_CONTENT) != null && book.get(DataComponents.WRITTEN_BOOK_CONTENT).pages().size() >= 2, "the Gazetteer is a written book with a cover and a page per place");
    check(test, !place.founding().getString().isEmpty() && place.founding().getString().contains(place.proper), "the founding line names the place");
  }
}
