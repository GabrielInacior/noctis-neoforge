package br.noctis;

import static br.noctis.AtlasTest.check;

import java.util.ArrayList;
import java.util.List;

/** The merge of the atlas' discovered places with the registry of names, the retry back-off of the tiles, the eviction pass and the world marker fade (docs/ATLAS.md sections 4 and 7). */
final class AtlasPlacesTest {
  private AtlasPlacesTest() {}

  static void run() {
    merge();
    retry();
    fade();
  }

  private static PlaceNames.Place named(String sid, int x, int z, String proper, int r) {
    return new PlaceNames.Place("minecraft:overworld", sid, x >> 4, z >> 4, x, 70, z, r, proper, 0, -1, 0, 7L, 1);
  }

  static void merge() {
    int town = Atlas.type("noctis", "vesper_town"), keep = Atlas.type("noctis", "ivory_keep");
    long[] keys = {Atlas.pack(0, town, 100, 100), Atlas.pack(0, keep, 900, 900)};
    byte[] owners = {1, 2};
    // a named place of the same structure id 30 blocks from the atlas key, one of another structure type far away, one the atlas does not list
    var vharn = named("noctis:vesper_town", 120, 90, "Vharndale", 60);
    var far = named("noctis:vesper_town", 2000, 2000, "Morrowmere", 60);
    var temple = named("minecraft:desert_pyramid", -500, 40, "Sethmoor", 20);
    var v = AtlasPlaces.merge(keys, owners, List.of(vharn, far, temple));
    check(v.sites().length == 4, "Two atlas places, one matched, make four sites with the two unmatched names: " + v.sites().length);
    var s0 = v.sites()[0];
    check(s0.named() && s0.owner() == 1 && s0.atlasKey() == keys[0] && s0.name().getString().contains("Vharndale"), "A place both sources know is one marker with the proper name, the atlas' owner and its key: " + s0.name().getString());
    check(!v.sites()[1].named() && v.sites()[1].noun().getString().isEmpty() && v.sites()[1].owner() == 2, "A place only the atlas knows keeps the name of its type and its owner");
    int named = 0;
    for (var s : v.sites()) if (s.named()) named++;
    check(named == 3, "The named places the atlas did not list are added once each: " + named);
    boolean dup = false;
    for (int i = 0; i < v.sites().length; i++) for (int j = i + 1; j < v.sites().length; j++) if (v.sites()[i].placeKey() != 0 && v.sites()[i].placeKey() == v.sites()[j].placeKey()) dup = true;
    check(!dup, "No named place is on the list twice");
    check(AtlasPlaces.byAtlasKey(v, keys[0]) == s0 && AtlasPlaces.byAtlasKey(v, 12345L) == null, "The discovered line finds its place by the atlas key");
    check(v.pos().length == v.sites().length && Atlas.packX(v.pos()[0]) == 120 && Atlas.packZ(v.pos()[0]) == 90, "The packed positions follow the merged sites");
    // icons and filters: a synthetic table entry for a vanilla temple is a world place with the temple icon
    var t = v.sites()[v.sites().length - 2].place().id().equals("desert_pyramid") ? v.sites()[v.sites().length - 2] : v.sites()[v.sites().length - 1];
    check(t.place().kind() == Atlas.Kind.SHRINE && AtlasFilter.catOf(t.place()) == AtlasFilter.Cat.WORLD, "A desert temple is a shrine icon in the world places filter");
    // the dimension is respected: the same structure in another dimension is not matched
    var nether = new PlaceNames.Place("minecraft:the_nether", "noctis:vesper_town", 7, 6, 110, 70, 100, 60, "Netherholm", 0, -1, 0, 9L, 1);
    var v2 = AtlasPlaces.merge(keys, owners, List.of(nether));
    check(v2.sites()[0].named() == false && v2.sites().length == 3, "A named place in another dimension does not take the name of an atlas place");
    // two atlas places, one name: the name goes to the nearest only
    long[] two = {Atlas.pack(0, town, 100, 100), Atlas.pack(0, town, 190, 100)};
    var v3 = AtlasPlaces.merge(two, new byte[] {0, 0}, List.of(named("noctis:vesper_town", 185, 100, "Eastbrook", 60)));
    check(v3.sites().length == 2 && !v3.sites()[0].named() && v3.sites()[1].named(), "One name is given to the nearest of two atlas places");
    check(AtlasPlaces.merge(new long[0], new byte[0], List.of()).sites().length == 0, "Nothing found, nothing drawn (the fog of war)");
    // kinds of the registry map to an icon
    List<String> bad = new ArrayList<>();
    for (var k : PlaceGen.lex().kinds.keySet()) if (AtlasPlaces.kindOf(k) == null) bad.add(k);
    check(bad.isEmpty(), "Every registry kind has an icon kind");
    // ranks: a castle outranks a town, a town a ruin, a ruin a vanilla place
    check(AtlasPlaces.rank(Atlas.place(Atlas.type("noctis", "vesper_castle"))) > AtlasPlaces.rank(Atlas.place(town)) && AtlasPlaces.rank(Atlas.place(town)) > AtlasPlaces.rank(Atlas.place(Atlas.type("noctis", "wraith_ruin"))) && AtlasPlaces.rank(Atlas.place(Atlas.type("noctis", "wraith_ruin"))) > AtlasPlaces.rank(Atlas.place(Atlas.type("minecraft", "village_plains"))), "Label rank: stronghold, town, ruin, vanilla");
  }

  static void retry() {
    check(TileRetry.delay(0) == 0 && TileRetry.delay(1) == 30 && TileRetry.delay(2) == 60 && TileRetry.delay(3) == 120, "The back-off doubles: 30, 60, 120 frames");
    check(TileRetry.delay(40) == TileRetry.MAX && TileRetry.delay(7) <= TileRetry.MAX, "and is capped");
    var r = new TileRetry();
    check(r.allowed(0, 5), "A tile that never failed may be built");
    r.fail(100, 5);
    check(!r.allowed(100, 5) && !r.allowed(129, 5) && r.allowed(130, 5), "After one failure it waits 30 frames, not one: no new job every frame");
    r.fail(130, 5);
    check(!r.allowed(189, 5) && r.allowed(190, 5), "After two it waits 60");
    int tries = 2;
    long frame = 190;
    while (!r.gaveUp() && tries < 50) {
      r.fail(frame, 5);
      frame += TileRetry.delay(r.failures);
      tries++;
    }
    check(r.gaveUp() && tries == TileRetry.CAP, "It gives up after " + TileRetry.CAP + " failures: " + tries);
    check(!r.allowed(frame + 1_000_000, 5), "A tile that gave up stays quiet however long it waits, while the data under it is the same");
    check(r.allowed(frame, 6), "and gets one more try when the terrain under it changed");
    r.fail(frame, 6);
    check(r.gaveUp() && !r.allowed(frame + 5000, 6), "and gives up again at once if that fails too");
    r.ok();
    check(r.failures == 0 && r.allowed(0, 6), "A success forgets the failures");
    // the eviction pass: it runs when the tile count changed, or every 30 frames, and not when there is nothing to drop
    check(!TileRetry.shouldEvict(100, 200, -1, 5, 0), "Under the cap nothing is evicted");
    check(TileRetry.shouldEvict(300, 200, -1, 5, Long.MIN_VALUE), "Over the cap, the first time, it runs");
    check(!TileRetry.shouldEvict(280, 200, 280, 10, 5) && !TileRetry.shouldEvict(280, 200, 280, 34, 5), "A view that needs more tiles than the cap does not copy and sort them every frame");
    check(TileRetry.shouldEvict(280, 200, 280, 35, 5) && TileRetry.shouldEvict(281, 200, 280, 6, 5), "It runs again after 30 frames or when the count changed");
  }

  static void fade() {
    check(WorldMarks.fade(0) == 255 && WorldMarks.fade(WorldMarks.FADE_FROM) == 255, "Markers are whole up to the fade distance");
    check(WorldMarks.fade(WorldMarks.FADE_TO) == 64 && WorldMarks.fade(100_000) == 64, "and faint, not gone, far away");
    boolean mono = true;
    int prev = 256;
    for (int d = 0; d < 3000; d += 25) {
      int a = WorldMarks.fade(d);
      if (a > prev) mono = false;
      prev = a;
    }
    check(mono, "The fade never brightens with distance");
  }
}
