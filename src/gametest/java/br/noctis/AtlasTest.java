package br.noctis;

import br.noctis.Quest.Kind;
import br.noctis.Quest.Objective;
import br.noctis.Quest.State;
import io.netty.buffer.Unpooled;
import java.util.ArrayList;
import java.util.List;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.network.RegistryFriendlyByteBuf;
import net.minecraft.server.level.ServerPlayer;

/**
 * The Atlas (docs/ATLAS.md), run inside the required pactos test: the follow rules and the cap of five, the groups of the quests, the
 * Waypoints query, the packing of a discovered place and the discovery rule, the payloads over a real buffer, the compass math, the tile
 * builder, the cache format, and the defaults of the settings. Pure parts run on plain values; the server parts use a placed player.
 */
final class AtlasTest {
  private AtlasTest() {}

  static int checks;
  static final List<String> FAILED = new ArrayList<>();
  static final org.slf4j.Logger LOG = org.slf4j.LoggerFactory.getLogger("noctis");

  static void check(boolean ok, String message) {
    checks++;
    if (!ok) {
      FAILED.add(message);
      LOG.error("[AtlasTest] FAILED: {}", message);
    }
  }

  static void run(GameTestHelper test, ServerPlayer unused) {
    checks = 0;
    FAILED.clear();
    var s = test.getLevel().getServer();
    try {
      Quests.enabledOverride = true;
      Nemesis.enabledOverride = true;
      Nemesis.speedOverride = 1.0;
      RaidTest.fresh(test);
      QuestData.of(s).reset();
      AtlasData.of(s).players.clear();
      places();
      follows();
      groups();
      server(test);
      payloads(test);
      discovery();
      filters();
      settings();
      AtlasCompassTest.run();
      AtlasMapTest.run(test);
      VoxelMapTest.run(test);
      AtlasPlacesTest.run();
      AtlasOptionsTest.run();
      int before = checks;
      MinisTest.run();
      LOG.info("[AtlasTest] the models and the label rules ran {} checks", checks - before);
    } catch (RuntimeException e) {
      check(false, "The Atlas test threw " + e);
      LOG.error("[AtlasTest] exception", e);
    } finally {
      Quests.enabledOverride = null;
      Nemesis.enabledOverride = null;
      Nemesis.speedOverride = null;
      QuestData.of(s).reset();
      AtlasData.of(s).players.clear();
      AtlasServer.LAST.clear();
      Raids.override = null;
      RaidTest.cleanup(test);
      Nemesis.data(s).reset();
      WorldBrain.get(s).reset();
    }
    LOG.info("[AtlasTest] {} checks, {} failed", checks, FAILED.size());
    test.assertTrue(FAILED.isEmpty(), FAILED.size() + " Atlas checks failed, first: " + (FAILED.isEmpty() ? "" : FAILED.getFirst()));
  }

  // ------------------------------------------------------------------ places and packing

  static void places() {
    var seen = new java.util.HashSet<String>();
    for (int i = 0; i < Atlas.PLACES.length; i++) {
      var p = Atlas.PLACES[i];
      check(seen.add(p.id()), "A place id is listed once: " + p.id());
      check(Atlas.type("noctis", p.id()) == i || Atlas.type("minecraft", p.id()) == i, "A place resolves to its own type: " + p.id());
      check(!p.elder().isEmpty() ? Atlas.line(p.elder()) >= 0 : true, "An Elder's Seat names a real bloodline: " + p.id());
    }
    check(Atlas.PLACES.length < 512, "The type fits nine bits");
    check(Atlas.type("noctis", "no_such_place") == -1 && Atlas.type("other", "vesper_town") == -1, "Unknown places and other namespaces are not tracked");
    // pack and unpack, including negative coordinates and the largest ones
    int[][] cases = {{0, 0, 0, 0}, {3, 40, -1, 1}, {4, 81, 29_999_999, -29_999_999}, {6, 511, -33_554_432, 33_554_431}, {1, 7, -123_456, 654_321}};
    for (var c : cases) {
      long k = Atlas.pack(c[0], c[1], c[2], c[3]);
      check(Atlas.packDim(k) == c[0] && Atlas.packType(k) == c[1] && Atlas.packX(k) == c[2] && Atlas.packZ(k) == c[3], "Pack round trip " + java.util.Arrays.toString(c));
    }
    check(Atlas.pack(0, 1, 10, 10) != Atlas.pack(0, 1, 10, 11) && Atlas.pack(0, 1, 10, 10) != Atlas.pack(1, 1, 10, 10), "Packed places differ by position and dimension");
    // every Noctis structure of the data pack is on the list (the structure ids live in data/noctis/worldgen/structure)
    var dir = java.nio.file.Path.of("src/main/resources/data/noctis/worldgen/structure");
    if (java.nio.file.Files.isDirectory(dir)) {
      try (var files = java.nio.file.Files.list(dir)) {
        files.forEach(f -> {
          String id = f.getFileName().toString().replace(".json", "");
          check(Atlas.type("noctis", id) >= 0, "Every structure is a place the Atlas knows: " + id);
        });
      } catch (java.io.IOException e) {
        check(false, "The structure list could not be read " + e);
      }
    }
    for (var line : new String[] {"vesper", "frost", "dawn", "bjorn"}) check(Atlas.line(line) >= 0, "The bloodline " + line + " has a hue");
  }

  // ------------------------------------------------------------------ the follow rules

  static void follows() {
    var e = new AtlasData.Entry();
    for (int i = 0; i < 5; i++) check(e.follow("q" + i), "Quest " + i + " can be followed");
    check(!e.follow("q5") && e.follow.size() == 5, "A sixth quest cannot be followed: the cap is five");
    check(e.follow.getFirst().equals("q4"), "The newest followed is first");
    check(e.follow("q1") && e.follow.getFirst().equals("q1") && e.follow.size() == 5, "Following a followed quest brings it to the front without growing the list");
    check(e.unfollow("q2") && !e.unfollow("q2") && e.follow.size() == 4, "A quest is unfollowed once");
    check(e.follow("q5") && e.follow.size() == 5, "A place opens when one is unfollowed");
    // automatic follow: new quests join while there is room, an unfollowed one is not taken back
    var f = new AtlasData.Entry();
    check(f.auto(List.of("a", "b"), "") && f.follow.equals(List.of("a", "b")), "New quests are followed on their own");
    f.unfollow("a");
    check(!f.auto(List.of("a", "b"), "") && f.follow.equals(List.of("b")), "A quest the player stopped following stays unfollowed");
    check(f.auto(List.of("a", "b", "c"), "") && f.follow.equals(List.of("b", "c")), "A newcomer joins after the old ones");
    var g = new AtlasData.Entry();
    check(g.auto(List.of("a", "b", "c", "d", "e", "f", "h"), "") && g.follow.size() == 5, "The automatic follow stops at five");
    check(g.prune(List.of("a", "b")) && g.follow.equals(List.of("a", "b")) && !g.seen.contains("c"), "A quest that ended leaves the list and the seen set");
    var h = new AtlasData.Entry();
    h.auto(List.of("x", "pin"), "pin");
    check(h.follow.getFirst().equals("pin"), "The quest the dialogue pinned is followed first");
    // save and load
    e.discover(Atlas.pack(0, 3, 5, 6));
    e.tracked = "tracked";
    Marks.add(e.marks, "Camp", Atlas.NETHER, 100, 70, -200, 3, 4);
    Marks.death(e.marks, Atlas.OVERWORLD, 5, 64, 6);
    var back = AtlasData.Entry.load(e.save());
    check(back.follow.equals(e.follow) && back.seen.equals(e.seen) && back.found.contains(Atlas.pack(0, 3, 5, 6)) && back.tracked.equals("tracked"), "The Atlas file survives a save");
    check(back.marks.equals(e.marks) && back.marks.size() == 2 && back.marks.get(0).name().equals("Camp") && back.marks.get(1).auto(), "The waypoints survive a save");
    var damaged = AtlasData.Entry.load(new net.minecraft.nbt.CompoundTag());
    check(damaged.follow.isEmpty() && damaged.found.isEmpty() && damaged.tracked.isEmpty(), "A damaged Atlas file reads as a fresh one");
    check(!e.discover(Atlas.pack(0, 3, 5, 6)), "A place is discovered once");
    check(!e.discover(Atlas.pack(0, 3, 60, 70)), "The same kind of place within 128 blocks is the same place (the registry of names centres a structure elsewhere than the box)");
    check(e.discover(Atlas.pack(0, 3, 400, 6)) && e.discover(Atlas.pack(0, 4, 5, 6)) && e.discover(Atlas.pack(1, 3, 5, 6)), "Farther, another kind, or another dimension is another place");
    var many = new AtlasData.Entry();
    int added = 0;
    for (int i = 0; i < Atlas.MAX_FOUND + 50; i++) if (many.discover(Atlas.pack(0, i % 100, i * 300, i * 300))) added++;
    check(added == Atlas.MAX_FOUND, "The set of discovered places is bounded");
  }

  static void groups() {
    check(Atlas.group("hunt", 2, 4, true, 1) == Atlas.Group.NEMESIS, "A quest about a Nemesis is a Nemesis quest");
    check(Atlas.group("relic", 2, 4, false, 1) == Atlas.Group.MAIN && Atlas.group("supply", 5, 4, false, 1) == Atlas.Group.MAIN, "Story templates and tier five are the main story");
    check(Atlas.group("supply", 2, 0, false, 1) == Atlas.Group.PACT, "Work for a clan of the player's own pact is pact work (Vesper is a vampire house)");
    check(Atlas.group("supply", 2, 1, false, 1) == Atlas.Group.FACTION && Atlas.group("supply", 2, 0, false, 0) == Atlas.Group.FACTION, "Other factions' work, and any work for a mortal, is faction work");
    check(Atlas.group("cull", 1, -1, false, 2) == Atlas.Group.OTHER, "A quest of nobody in particular is other");
  }

  // ------------------------------------------------------------------ server: follow, waypoints

  static void server(GameTestHelper test) {
    var s = test.getLevel().getServer();
    var p = QuestTest.player(test, 20, 1);
    var o = p.blockPosition();
    var a = QuestTest.active(test, p, "supply", Objective.of(Kind.REACH_PLACE).at("minecraft:overworld", o.getX() + 200, 64, o.getZ() - 50, 30));
    var b = QuestTest.active(test, p, "cull", Objective.of(Kind.KILL_MOB).key("minecraft:zombie").goal(3));
    var c = QuestTest.active(test, p, "relic", Objective.of(Kind.FETCH_ITEM).key("minecraft:diamond").at("noctis:gehena", 10, 20, 30, 25).goal(1));
    var e = AtlasData.of(s).entry(p.getUUID(), 0);
    check(AtlasServer.sync(s, p, e) && e.follow.size() == 3, "Three accepted quests are followed on their own");
    check(Quests.peek(p).pinned.equals(e.follow.getFirst()), "The HUD focus mirrors the first followed quest");
    var pts = Waypoints.of(p, false);
    int quests = 0;
    Waypoints.Point area = null, gehena = null;
    for (var m : pts)
      if (m.type() == Waypoints.Type.QUEST) {
        quests++;
        if (m.id().equals(a.id.toString())) area = m;
        if (m.id().equals(c.id.toString())) gehena = m;
      }
    check(quests == 2, "A followed quest with no place has no marker: " + quests);
    check(area != null && area.x() == o.getX() + 200 && area.z() == o.getZ() - 50 && area.radius() == 30 && area.dim() == Atlas.OVERWORLD && area.icon() == Atlas.I_AREA, "A place objective marks its area");
    check(gehena != null && gehena.dim() == Atlas.GEHENA && gehena.x() == 10 && gehena.z() == 30 && gehena.group() == Atlas.Group.MAIN.ordinal(), "An objective in Gehena says so, and a relic quest is the main story");
    // unfollow, then the marker goes
    check(AtlasServer.toggle(s, p, a) == AtlasServer.Followed.UNFOLLOWED && !AtlasData.of(s).get(p.getUUID()).isFollowed(a.id.toString()), "Toggling a followed quest unfollows it");
    int left = 0;
    for (var m : Waypoints.of(p, false)) if (m.type() == Waypoints.Type.QUEST) left++;
    check(left == 2 && !AtlasData.of(s).get(p.getUUID()).isFollowed(a.id.toString()), "An unfollowed live quest keeps its marker for the map (the compass draws only the followed ones): " + left);
    check(AtlasServer.toggle(s, p, a) == AtlasServer.Followed.FOLLOWED && Quests.peek(p).pinned.equals(a.id.toString()), "Following brings the quest to the front and the focus follows");
    // the cap through the toggle: followed 3, add three more
    var extra = new ArrayList<Quest>();
    for (int i = 0; i < 4; i++) {
      var q = new Quest();
      q.template = "cull";
      q.objectives.add(Objective.of(Kind.KILL_MOB).goal(2));
      q.refreshStage();
      Quests.book(s, p).quests.add(q);
      q.state = State.ACTIVE;
      extra.add(q);
    }
    // sync would auto follow two of them (room for two), and the toggle of the rest must refuse
    AtlasServer.sync(s, p, e);
    check(e.follow.size() == 5, "Five quests are followed at most: " + e.follow.size());
    Quest unfollowed = null;
    for (var q : extra) if (!e.isFollowed(q.id.toString())) unfollowed = q;
    check(unfollowed != null && AtlasServer.toggle(s, p, unfollowed) == AtlasServer.Followed.FULL, "A sixth quest is refused");
    // a quest that ends leaves the list
    b.state = State.COMPLETED;
    AtlasServer.sync(s, p, e);
    check(!e.isFollowed(b.id.toString()), "A finished quest is no longer followed");
    // the quests that are live but not followed come with the query too (the map lists them), the followed ones first
    int questPoints = 0;
    for (var m : Waypoints.of(p, false)) if (m.type() == Waypoints.Type.QUEST) questPoints++;
    check(questPoints <= e.follow.size() + Waypoints.MORE, "The query holds the followed quests and a bounded number of the others: " + questPoints);
    // a discovered place with its owner
    long key = Atlas.pack(Atlas.OVERWORLD, Atlas.type("noctis", "vesper_town"), 300, 400);
    e.discover(key);
    boolean site = false;
    for (var m : Waypoints.of(p, true)) if (m.type() == Waypoints.Type.SITE && m.x() == 300 && m.z() == 400 && m.icon() == Atlas.I_TOWN) site = true;
    check(site, "A discovered place is a marker with the icon of its kind");
    boolean noSites = true;
    for (var m : Waypoints.of(p, false)) if (m.type() == Waypoints.Type.SITE) noSites = false;
    check(noSites, "The compass query leaves the places out");
    // a Nemesis that was seen: tracked, with an uncertainty that grows with the age, and a stranger cannot be tracked
    var d = Nemesis.data(s);
    var n = Nemesis.create(d, 4, 3, 1000L, new java.util.Random(5));
    check(n != null, "A Nemesis could be made");
    if (n != null) {
      n.name = "Vael";
      n.seenDim = WorldBrain.get(s).dim(net.minecraft.resources.Identifier.parse("minecraft:overworld"));
      n.seenPos = net.minecraft.core.BlockPos.asLong(120, 70, -80);
      n.seenAt = Nemesis.clock(d, s.overworld().getGameTime());
      check(AtlasNemesis.marker(s, p, n.id.toString()) == null, "A Nemesis the player has not met has no marker");
      Nemesis.know(n, p.getUUID(), 1);
      var m = AtlasNemesis.marker(s, p, n.id.toString());
      check(m != null && m.x() == 120 && m.z() == -80 && m.age() == 0 && m.radius() == AtlasNemesis.uncertainty(0), "A met Nemesis has a marker where it was last seen: " + m);
      AtlasServer.act(p, new AtlasNet.Act(AtlasNet.Act.TRACK, n.id.toString(), 0, 0, 0));
      check(n.id.toString().equals(e.tracked), "A Nemesis the player knows can be tracked");
      AtlasServer.act(p, new AtlasNet.Act(AtlasNet.Act.TRACK, "00000000-0000-0000-0000-000000000000", 0, 0, 0));
      check(n.id.toString().equals(e.tracked), "A Nemesis that does not exist cannot be tracked");
      n.seenAt -= 5 * Nemesis.DAY;
      var old = AtlasNemesis.marker(s, p, n.id.toString());
      check(old != null && old.age() == 5 && old.radius() > m.radius(), "The uncertainty grows with the age of the sighting");
      check(AtlasNemesis.alpha(0) == 255 && AtlasNemesis.alpha(5) < 255 && AtlasNemesis.alpha(14) >= 64 && AtlasNemesis.alpha(5) > AtlasNemesis.alpha(14), "A sighting fades with age");
      var before = n.seenPos;
      AtlasNemesis.met(s, p, "");
      check(n.seenPos == before, "The adapter does not write to the record");
      n.state = NemesisData.State.DEAD;
      check(AtlasNemesis.marker(s, p, n.id.toString()) == null, "A dead Nemesis has no marker");
    }
    waypoints(s, p, e);
  }

  /** The player's waypoints through the wire rules: add, here, edit, hide, delete, the cap, the distance rule, the rate limit, the death mark. */
  static void waypoints(net.minecraft.server.MinecraftServer s, ServerPlayer p, AtlasData.Entry e) {
    e.marks.clear();
    AtlasServer.mark(p, AtlasNet.MarkAct.add(Atlas.NETHER, 12, 70, 34, "  Base\u00a7c camp  ", 2, 3));
    check(e.marks.size() == 1 && e.marks.get(0).name().equals("Basec camp") && e.marks.get(0).dim() == Atlas.NETHER && e.marks.get(0).y() == 70, "A waypoint can be set, and its name is cleaned: " + e.marks);
    AtlasServer.mark(p, AtlasNet.MarkAct.add(99, 12, 70, 34, "x", 0, 0));
    AtlasServer.mark(p, AtlasNet.MarkAct.add(Atlas.END, Integer.MAX_VALUE, 70, 0, "x", 0, 0));
    AtlasServer.mark(p, AtlasNet.MarkAct.add(Atlas.END, 5, 70, 0, "x", 99, 0));
    AtlasServer.mark(p, AtlasNet.MarkAct.add(Atlas.HALL, 5, 70, 0, "x", 0, 0));
    check(e.marks.size() == 1, "A waypoint outside the world, with a wrong colour, or in the Hall is refused: " + e.marks.size());
    AtlasServer.mark(p, AtlasNet.MarkAct.add(Atlas.NETHER, 14, 70, 35, "near", 0, 0));
    check(e.marks.size() == 1, "A second waypoint within three blocks is refused");
    AtlasServer.RATE_RESET.accept(p.getUUID());
    int id = e.marks.get(0).id();
    AtlasServer.mark(p, AtlasNet.MarkAct.edit(id, "Home", 5, 2));
    check(e.marks.get(0).name().equals("Home") && e.marks.get(0).color() == 5 && e.marks.get(0).icon() == 2, "A waypoint can be renamed, recoloured and given another icon");
    AtlasServer.mark(p, AtlasNet.MarkAct.show(id, false));
    check(!e.marks.get(0).shown(), "A waypoint can be hidden");
    AtlasServer.mark(p, AtlasNet.MarkAct.here("", 0, 0));
    var here = Marks.find(e.marks, id + 1);
    check(here != null && here.x() == p.getBlockX() && here.z() == p.getBlockZ() && here.dim() == Atlas.dim(p.level()) && here.name().isEmpty(), "The key drops a waypoint where the player stands, from the server's own position");
    AtlasServer.mark(p, AtlasNet.MarkAct.delete(id));
    check(Marks.find(e.marks, id) == null && e.marks.size() == 1, "A waypoint can be deleted");
    AtlasServer.mark(p, AtlasNet.MarkAct.delete(12345));
    check(e.marks.size() == 1, "Deleting a waypoint that does not exist changes nothing");
    // the cap and the rate
    e.marks.clear();
    AtlasServer.RATE_RESET.accept(p.getUUID());
    int accepted = 0;
    for (int i = 0; i < 30; i++) {
      int before = e.marks.size();
      AtlasServer.mark(p, AtlasNet.MarkAct.add(Atlas.OVERWORLD, i * 10, 64, 0, "m" + i, 0, 0));
      if (e.marks.size() > before) accepted++;
    }
    check(accepted == Marks.PER_SECOND, "A player may change " + Marks.PER_SECOND + " waypoints in a second, not more: " + accepted);
    var list = new ArrayList<Marks.Mark>();
    for (int i = 0; i < Marks.CAP; i++) Marks.add(list, "w" + i, Atlas.OVERWORLD, i * 10, 64, 0, 0, 0);
    check(list.size() == Marks.CAP && Marks.add(list, "over", Atlas.OVERWORLD, 5000, 64, 5000, 0, 0) == Marks.Result.FULL, "The waypoints stop at " + Marks.CAP);
    // the death mark replaces the last one and keeps the player's choice to hide it
    Marks.death(list, Atlas.OVERWORLD, 7, 70, -9);
    Marks.death(list, Atlas.OVERWORLD, 8, 71, -10);
    int autos = 0;
    for (var m : list) if (m.auto()) autos++;
    check(autos == 1 && list.size() <= Marks.CAP && list.getLast().x() == 8, "There is one death mark, the last one, and it never pushes the list over the cap: " + autos + " " + list.size());
    e.marks.clear();
    // the death mark is the player's setting and the server honours it: off makes no waypoint
    check(e.deathMark, "The death mark is on for a new player");
    check(AtlasServer.fell(p) && e.marks.size() == 1 && e.marks.get(0).auto(), "A player who fell gets a death waypoint");
    e.marks.clear();
    AtlasServer.act(p, new AtlasNet.Act(AtlasNet.Act.PREF, AtlasNet.Act.PREF_DEATH, 0, 0, 0));
    check(!e.deathMark, "The client's setting reaches the server");
    check(!AtlasServer.fell(p) && e.marks.isEmpty(), "With the setting off no death waypoint is made");
    check(!AtlasData.Entry.load(e.save()).deathMark, "The setting is saved");
    AtlasServer.act(p, new AtlasNet.Act(AtlasNet.Act.PREF, "no_such_setting", 0, 1, 0));
    check(!e.deathMark, "An unknown setting changes nothing");
    AtlasServer.act(p, new AtlasNet.Act(AtlasNet.Act.PREF, AtlasNet.Act.PREF_DEATH, 0, 1, 0));
    check(e.deathMark && AtlasServer.fell(p) && e.marks.size() == 1, "Turned back on, the next fall is marked");
    e.marks.clear();
  }

  // ------------------------------------------------------------------ the payloads

  static RegistryFriendlyByteBuf buf(GameTestHelper test) {
    return new RegistryFriendlyByteBuf(Unpooled.buffer(), test.getLevel().registryAccess());
  }

  static void payloads(GameTestHelper test) {
    var pts = List.of(
        new Waypoints.Point(Waypoints.Type.QUEST, Atlas.I_AREA, 4, -300, -1, 77, 0, 40, 0, 3, 2, "0123456789abcdef0123456789abcdef", T.tr("Title"), T.tr("Travel to %s, %s", 1, 2)),
        new Waypoints.Point(Waypoints.Type.NEMESIS, Atlas.I_NEMESIS, 0, 5, 64, -5, 0xffc0283c, 280, 9, 2, 1, "n", net.minecraft.network.chat.Component.literal("Vael"), net.minecraft.network.chat.Component.empty()));
    var st = new AtlasNet.State(List.of("a", "b"), List.of(new AtlasNet.Info("a", 1), new AtlasNet.Info("b", 3, net.minecraft.network.chat.Component.literal("Hunt the Beast"), net.minecraft.network.chat.Component.literal("Kill 3"), true)), "tracked", pts);
    var b = buf(test);
    AtlasNet.State.CODEC.encode(b, st);
    var back = AtlasNet.State.CODEC.decode(b);
    check(back.equals(st) && b.readableBytes() == 0, "The state payload survives the wire");
    var bs = buf(test);
    AtlasNet.State.CODEC.encode(bs, AtlasNet.State.none());
    check(AtlasNet.State.CODEC.decode(bs).equals(AtlasNet.State.none()), "The empty state survives the wire");
    long[] keys = {Atlas.pack(0, 3, -9, 9), Atlas.pack(4, 40, 300000, -300000)};
    var sites = new AtlasNet.Sites(true, keys, new byte[] {0, 5});
    var b2 = buf(test);
    AtlasNet.Sites.CODEC.encode(b2, sites);
    check(AtlasNet.Sites.CODEC.decode(b2).equals(sites), "The places payload survives the wire");
    check(b2.writerIndex() < 4 + 2 * 13 + 2, "Two places cost less than " + (4 + 2 * 13 + 2) + " bytes: " + b2.writerIndex());
    var b3 = buf(test);
    AtlasNet.Found.CODEC.encode(b3, new AtlasNet.Found(keys[1], 4));
    check(AtlasNet.Found.CODEC.decode(b3).equals(new AtlasNet.Found(keys[1], 4)), "The discovery payload survives the wire");
    var b4 = buf(test);
    var act = new AtlasNet.Act(AtlasNet.Act.FOLLOW, "id", 3, -5, 6);
    AtlasNet.Act.CODEC.encode(b4, act);
    check(AtlasNet.Act.CODEC.decode(b4).equals(act), "The request payload survives the wire");
    var marks = new ArrayList<Marks.Mark>();
    Marks.add(marks, "Camp \u00e9", Atlas.GEHENA, -30000000 + 5, 33, 29999990, 11, 11);
    Marks.death(marks, Atlas.NETHER, 1, -64, 2);
    var b6 = buf(test);
    AtlasNet.MarkList.CODEC.encode(b6, new AtlasNet.MarkList(marks));
    check(AtlasNet.MarkList.CODEC.decode(b6).marks().equals(marks) && b6.readableBytes() == 0, "The waypoint list survives the wire");
    for (var m : List.of(AtlasNet.MarkAct.add(1, -5, 64, 9, "A b", 3, 4), AtlasNet.MarkAct.here("", 0, 0), AtlasNet.MarkAct.edit(9, "Z", 1, 2), AtlasNet.MarkAct.show(4, false), AtlasNet.MarkAct.delete(7))) {
      var b7 = buf(test);
      AtlasNet.MarkAct.CODEC.encode(b7, m);
      check(AtlasNet.MarkAct.CODEC.decode(b7).equals(m) && b7.readableBytes() == 0, "A waypoint request survives the wire: " + m.op());
    }
    // a hostile list is cut at its cap and never throws
    var big = new ArrayList<Waypoints.Point>();
    for (int i = 0; i < 100; i++) big.add(pts.get(0));
    var b5 = buf(test);
    AtlasNet.State.CODEC.encode(b5, new AtlasNet.State(List.of(), List.of(), "", big));
    check(AtlasNet.State.CODEC.decode(b5).points().size() == AtlasNet.State.MAX, "A marker list is cut at its cap");
  }

  // ------------------------------------------------------------------ filters

  static void filters() {
    long d = AtlasFilter.DEFAULT;
    check(AtlasFilter.changed(d) == 0 && AtlasFilter.on(d, AtlasFilter.TERRAIN) && AtlasFilter.on(d, AtlasFilter.MARKS) && !AtlasFilter.on(d, AtlasFilter.GRID) && !AtlasFilter.on(d, AtlasFilter.QUESTS_ALL), "The default filters show the world and the player's things, not the grid");
    var town = Atlas.place(Atlas.type("noctis", "vesper_town"));
    var vanilla = Atlas.place(Atlas.type("minecraft", "village_plains"));
    check(town != null && vanilla != null && AtlasFilter.site(d, town, 0) && AtlasFilter.site(d, vanilla, 0), "By default a town and a vanilla village pass");
    check(AtlasFilter.catOf(vanilla) == AtlasFilter.Cat.WORLD && AtlasFilter.catOf(town) == AtlasFilter.Cat.TOWNS, "A vanilla structure is 'other places' and a town is a town");
    check(!AtlasFilter.site(AtlasFilter.flip(d, AtlasFilter.TOWNS), town, 0) && AtlasFilter.site(AtlasFilter.flip(d, AtlasFilter.TOWNS), vanilla, 0), "Turning towns off hides the town only");
    check(AtlasFilter.changed(AtlasFilter.flip(d, AtlasFilter.TOWNS)) == 1, "One switch off counts as one change");
    for (int f = 0; f < Denizens.FACTIONS.length; f++) {
      int r = AtlasFilter.realmOf(f + 1);
      check(r >= 0 && r <= 2, "Every faction belongs to one of the three realms: " + f);
      check(!AtlasFilter.site(AtlasFilter.flip(d, AtlasFilter.VAMPIRE + r), town, f + 1), "Turning a realm off hides the places of its houses: " + f);
    }
    check(AtlasFilter.realmOf(0) == -1 && AtlasFilter.realmOf(999) == -1, "A place nobody holds belongs to no realm");
    var mark = new Marks.Mark(1, "x", 0, 0, 64, 0, 4, 0, true, false);
    check(AtlasFilter.mark(d, mark) && !AtlasFilter.mark(AtlasFilter.flip(d, AtlasFilter.COLOR0 + 4), mark) && AtlasFilter.mark(AtlasFilter.flip(d, AtlasFilter.COLOR0 + 3), mark), "A waypoint colour can be switched off on its own");
    check(!AtlasFilter.mark(d, mark.shown(false)) && !AtlasFilter.mark(AtlasFilter.flip(d, AtlasFilter.MARKS), mark), "A hidden waypoint and the waypoint switch hide waypoints");
    check(AtlasFilter.quest(d, true) && !AtlasFilter.quest(d, false) && AtlasFilter.quest(AtlasFilter.flip(d, AtlasFilter.QUESTS_ALL), false), "Quests: the followed ones, or all of them");
    check(AtlasFilter.name("", "Anything") && AtlasFilter.name("ivor col", "The Ivory Colossus") && !AtlasFilter.name("ivor zz", "The Ivory Colossus") && AtlasFilter.name("  VAEL ", "Vael"), "The name search takes every word, in any case");
    check(AtlasFilter.DEFAULT >>> 36 == 0, "The filter word uses no bit past the colours");
    long all = 0;
    for (var c : AtlasFilter.Cat.values()) all |= 1L << c.bit();
    check(Long.bitCount(all) == AtlasFilter.Cat.values().length, "Every kind of place has a switch of its own");
  }

  // ------------------------------------------------------------------ discovery

  static void discovery() {
    // a place counts when the player is inside its footprint or within 48 blocks of it
    check(AtlasServer.near(0, 60, 0, 100, 90, 100, 50, 70, 50), "Inside the footprint counts");
    check(AtlasServer.near(0, 60, 0, 100, 90, 100, 140, 70, 50), "Forty blocks from the edge counts");
    check(AtlasServer.near(0, 60, 0, 100, 90, 100, 148, 70, 50), "Forty-eight blocks from the edge counts");
    check(!AtlasServer.near(0, 60, 0, 100, 90, 100, 149, 70, 50), "Forty-nine blocks from the edge does not");
    check(!AtlasServer.near(0, 60, 0, 100, 90, 100, 140, 70, 140), "The distance is real, not a square: the corner is farther");
    check(AtlasServer.near(0, 60, 0, 100, 90, 100, 50, 150, 50) && !AtlasServer.near(0, 60, 0, 100, 90, 100, 50, 160, 50), "Sixty-four blocks above the footprint is the limit upward");
    check(AtlasServer.PROBE_CHUNKS == 3 && Atlas.FOUND_RADIUS == 48, "The documented radius is 48 blocks");
  }

  // ------------------------------------------------------------------ the settings

  static void settings() {
    check(AtlasConfig.COMPASS.getDefault() && AtlasConfig.COMPASS_PLACE.getDefault() == AtlasConfig.Place.TOP && AtlasConfig.COMPASS_WIDTH.getDefault() == 34 && AtlasConfig.COMPASS_LOCATIONS.getDefault() == 3, "The compass defaults");
    check(AtlasConfig.MAP_QUALITY.getDefault() == AtlasConfig.Quality.MEDIUM && AtlasConfig.MAP_CACHE_MB.getDefault() == 64 && AtlasConfig.MAP_DISK_MB.getDefault() == 128 && AtlasConfig.DISCOVERY_LINE.getDefault(), "The map defaults");
  }
}
