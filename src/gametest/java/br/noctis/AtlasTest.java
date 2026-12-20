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
      settings();
      AtlasCompassTest.run();
      AtlasMapTest.run(test);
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
    e.custom.put(Atlas.NETHER, new int[] {100, -200});
    var back = AtlasData.Entry.load(e.save());
    check(back.follow.equals(e.follow) && back.seen.equals(e.seen) && back.found.contains(Atlas.pack(0, 3, 5, 6)) && back.tracked.equals("tracked") && back.custom.get(Atlas.NETHER)[1] == -200, "The Atlas file survives a save");
    var damaged = AtlasData.Entry.load(new net.minecraft.nbt.CompoundTag());
    check(damaged.follow.isEmpty() && damaged.found.isEmpty() && damaged.tracked.isEmpty(), "A damaged Atlas file reads as a fresh one");
    check(!e.discover(Atlas.pack(0, 3, 5, 6)), "A place is discovered once");
    var many = new AtlasData.Entry();
    int added = 0;
    for (int i = 0; i < Atlas.MAX_FOUND + 50; i++) if (many.discover(Atlas.pack(0, i % 100, i, i))) added++;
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
    check(left == 1, "An unfollowed quest has no marker");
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
    // death, bed, custom waypoint
    p.setLastDeathLocation(java.util.Optional.of(net.minecraft.core.GlobalPos.of(p.level().dimension(), new net.minecraft.core.BlockPos(7, 70, -9))));
    e.custom.put(Atlas.OVERWORLD, new int[] {50, 60});
    boolean death = false, custom = false;
    for (var m : Waypoints.of(p, false)) {
      if (m.type() == Waypoints.Type.DEATH && m.x() == 7 && m.y() == 70 && m.z() == -9) death = true;
      if (m.type() == Waypoints.Type.CUSTOM && m.x() == 50 && m.z() == 60 && m.y() == -1) custom = true;
    }
    check(death && custom, "The death site and the custom waypoint are markers");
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
    // custom waypoint through the wire rules
    AtlasServer.act(p, new AtlasNet.Act(AtlasNet.Act.WAYPOINT, "", Atlas.NETHER, 12, 34));
    check(e.custom.containsKey(Atlas.NETHER) && e.custom.get(Atlas.NETHER)[0] == 12, "A waypoint can be set");
    AtlasServer.act(p, new AtlasNet.Act(AtlasNet.Act.WAYPOINT, "", 99, 12, 34));
    AtlasServer.act(p, new AtlasNet.Act(AtlasNet.Act.WAYPOINT, "", Atlas.END, Integer.MAX_VALUE, 0));
    check(!e.custom.containsKey(99) && !e.custom.containsKey(Atlas.END), "A waypoint outside the world is refused");
    AtlasServer.act(p, new AtlasNet.Act(AtlasNet.Act.CLEAR, "", Atlas.NETHER, 0, 0));
    check(!e.custom.containsKey(Atlas.NETHER), "A waypoint can be cleared");
  }

  // ------------------------------------------------------------------ the payloads

  static RegistryFriendlyByteBuf buf(GameTestHelper test) {
    return new RegistryFriendlyByteBuf(Unpooled.buffer(), test.getLevel().registryAccess());
  }

  static void payloads(GameTestHelper test) {
    var pts = List.of(
        new Waypoints.Point(Waypoints.Type.QUEST, Atlas.I_AREA, 4, -300, -1, 77, 0, 40, 0, 3, 2, "0123456789abcdef0123456789abcdef", T.tr("Title"), T.tr("Travel to %s, %s", 1, 2)),
        new Waypoints.Point(Waypoints.Type.NEMESIS, Atlas.I_NEMESIS, 0, 5, 64, -5, 0xffc0283c, 280, 9, 2, 1, "n", net.minecraft.network.chat.Component.literal("Vael"), net.minecraft.network.chat.Component.empty()));
    var st = new AtlasNet.State(List.of("a", "b"), List.of(new AtlasNet.Info("a", 1), new AtlasNet.Info("b", 3)), "tracked", pts);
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
    check(b2.writerIndex() < 4 + 2 * 9 + 2, "Two places cost less than " + (4 + 2 * 9 + 2) + " bytes: " + b2.writerIndex());
    var b3 = buf(test);
    AtlasNet.Found.CODEC.encode(b3, new AtlasNet.Found(keys[1], 4));
    check(AtlasNet.Found.CODEC.decode(b3).equals(new AtlasNet.Found(keys[1], 4)), "The discovery payload survives the wire");
    var b4 = buf(test);
    var act = new AtlasNet.Act(AtlasNet.Act.WAYPOINT, "id", 3, -5, 6);
    AtlasNet.Act.CODEC.encode(b4, act);
    check(AtlasNet.Act.CODEC.decode(b4).equals(act), "The request payload survives the wire");
    // a hostile list is cut at its cap and never throws
    var big = new ArrayList<Waypoints.Point>();
    for (int i = 0; i < 100; i++) big.add(pts.get(0));
    var b5 = buf(test);
    AtlasNet.State.CODEC.encode(b5, new AtlasNet.State(List.of(), List.of(), "", big));
    check(AtlasNet.State.CODEC.decode(b5).points().size() == AtlasNet.State.MAX, "A marker list is cut at its cap");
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
    check(AtlasConfig.COMPASS.getDefault() && AtlasConfig.COMPASS_PLACE.getDefault() == AtlasConfig.Place.TOP && AtlasConfig.COMPASS_WIDTH.getDefault() == 300 && AtlasConfig.COMPASS_LOCATIONS.getDefault() == 3, "The compass defaults");
    check(AtlasConfig.MAP_QUALITY.getDefault() == AtlasConfig.Quality.MEDIUM && AtlasConfig.MAP_CACHE_MB.getDefault() == 64 && AtlasConfig.MAP_DISK_MB.getDefault() == 128 && AtlasConfig.DISCOVERY_LINE.getDefault(), "The map defaults");
  }
}
