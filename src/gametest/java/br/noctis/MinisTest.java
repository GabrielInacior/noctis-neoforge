package br.noctis;

import static br.noctis.AtlasTest.check;

/**
 * The structure miniatures of the world map (docs/ATLAS.md section 13): the baked file and its reader, the rotation maths, the meshes, the rules that pick them each frame
 * (the cap, the levels of detail, the switch) and the pose of a structure on the wire. All of it is pure, so it runs without a client.
 */
final class MinisTest {
  private MinisTest() {}

  static void run() {
    var lib = library();
    loader(lib);
    pose();
    meshes(lib);
    picking();
    wire();
    labels();
    variants(lib);
  }

  private static MiniData.Library library() {
    try (var in = MinisTest.class.getResourceAsStream("/assets/noctis/atlas/minis.bin")) {
      check(in != null, "The baked miniatures are in the mod");
      if (in == null) return MiniData.Library.EMPTY;
      return MiniData.parse(in.readAllBytes());
    } catch (java.io.IOException | RuntimeException e) {
      check(false, "The baked miniatures load: " + e);
      return MiniData.Library.EMPTY;
    }
  }

  private static void loader(MiniData.Library lib) {
    check(lib.size() >= 100, "The file holds a miniature for every structure: " + lib.size());
    var missing = new StringBuilder();
    for (var p : Atlas.PLACES) if (p != null && lib.find(p.id()) == null) missing.append(' ').append(p.id());
    check(missing.isEmpty(), "Every place of the atlas has a miniature, missing:" + missing);
    var castle = lib.find("vesper_castle");
    check(castle != null && castle.cols() >= 4 && castle.rows() >= 4 && castle.cols() <= MiniData.MAX_COLS && castle.rows() <= MiniData.MAX_COLS, "A castle is a small grid (at most " + MiniData.MAX_COLS + " columns)");
    if (castle != null) {
      check(castle.maxHeight() > 10 && castle.cells() >= 20, "A castle has height and cells: " + castle.maxHeight() + " / " + castle.cells());
      check(lib.find("noctis:vesper_castle") == castle && lib.find("minecraft:vesper_castle") == null, "A namespaced id finds its own miniature only");
    }
    check(lib.find("village_plains") != null && lib.find("minecraft:village_plains") == lib.find("village_plains"), "A vanilla village has a generic miniature");
    check(lib.find(null) == null && lib.find("no_such_structure") == null, "An unknown id has no miniature");
    int tall = 0, runs = 0, thin = 0;
    for (var m : lib.byId().values()) {
      check(m.extent() <= MiniData.MAX_COLS * 12 && m.extent() >= 4, m.id() + " has a sane size: " + m.extent());
      check(m.maxHeight() > 0 && m.maxHeight() < 256, m.id() + " has a sane height: " + m.maxHeight());
      check(m.anchorX() >= 0 && m.anchorX() <= m.cols() * m.c() && m.anchorZ() >= 0 && m.anchorZ() <= m.rows() * m.c(), m.id() + " turns about a point inside its footprint");
      if (m.maxHeight() >= 40) tall++;
      runs += m.top().length;
      for (int c = 0; c < m.cells(); c++) {
        check(m.runs(c) <= MiniData.MAX_RUNS, m.id() + " has at most " + MiniData.MAX_RUNS + " runs a cell");
        for (int r = m.start()[c]; r < m.start()[c + 1]; r++) {
          char b = m.box()[r];
          if (!(MiniData.Mini.x0(b) < MiniData.Mini.x1(b) && MiniData.Mini.z0(b) < MiniData.Mini.z1(b))) check(false, m.id() + " has a run with an empty box in cell " + c);
          if (!MiniData.Mini.full(b)) thin++;
        }
      }
    }
    check(tall >= 5 && runs > 1000, "Towers and spires are kept (" + tall + " tall models, " + runs + " runs)");
    check(thin >= 800, "Thin features (walls, pillars, arches) are kept as runs that do not fill their cell: " + thin);
    boolean threw = false;
    try {
      MiniData.parse(new byte[] {1, 2, 3});
    } catch (IllegalArgumentException e) {
      threw = true;
    }
    check(threw, "A damaged file is refused, not half read");
    byte[] bad = new byte[] {'N', 'M', 'I', 'N', 9, 0, 0};
    threw = false;
    try {
      MiniData.parse(bad);
    } catch (IllegalArgumentException e) {
      threw = true;
    }
    check(threw, "A file of another version is refused");
  }

  private static void pose() {
    int p = MiniPose.pack(3, false, -40, 77, 63);
    check(MiniPose.known(p) && MiniPose.turn(p) == 3 && !MiniPose.mirror(p) && MiniPose.ox(p) == -40 && MiniPose.oz(p) == 77 && MiniPose.y0(p) == 63, "A pose survives packing");
    check(!MiniPose.known(MiniPose.NONE), "No pose is no pose");
    int q = MiniPose.pack(1, true, 300, -300, -10);
    check(MiniPose.ox(q) == 127 && MiniPose.oz(q) == -128 && MiniPose.y0(q) == -10 && MiniPose.mirror(q), "An offset out of range is clamped, never wrapped");
    check(MiniPose.y0(MiniPose.pack(0, false, 0, 0, -64)) == -64 && MiniPose.y0(MiniPose.pack(0, false, 0, 0, 319)) == 319, "Heights from -64 to 319 fit");
    // the turn is the one of StructureTemplate: a quarter turn clockwise seen from above sends east to south, south to west
    check(MiniPose.rx(1, 0, 1, false) == 0 && MiniPose.rz(1, 0, 1, false) == 1, "A quarter turn sends east to south");
    check(MiniPose.rx(0, 1, 1, false) == -1 && MiniPose.rz(0, 1, 1, false) == 0, "and south to west");
    check(MiniPose.rx(1, 0, 2, false) == -1 && MiniPose.rz(1, 0, 2, false) == 0, "Two turns send east to west");
    check(MiniPose.rx(1, 0, 3, false) == 0 && MiniPose.rz(1, 0, 3, false) == -1, "Three turns send east to north");
    boolean four = true;
    for (int turn = 0; turn < 4; turn++) {
      float x = 5, z = -3;
      for (int k = 0; k < 4; k++) {
        float nx = MiniPose.rx(x, z, turn, false), nz = MiniPose.rz(x, z, turn, false);
        x = nx;
        z = nz;
      }
      four &= x == 5 && z == -3;
    }
    check(four, "Four applications of any turn come home");
    check(MiniPose.rx(2, 3, 0, true) == -2 && MiniPose.rz(2, 3, 0, true) == 3, "A mirror flips east and west");
    for (int f = 0; f < 4; f++) check(MiniPose.face(f, 0, false) == f && MiniPose.face(f, 4, false) == f, "No turn leaves wall " + f + " alone");
    check(MiniPose.face(0, 1, false) == 1 && MiniPose.face(1, 1, false) == 2 && MiniPose.face(2, 1, false) == 3 && MiniPose.face(3, 1, false) == 0, "A quarter turn clockwise: west wall faces north, north faces east");
    int moved = AtlasServer.rebase(p, 5, -7);
    check(MiniPose.ox(moved) == -35 && MiniPose.oz(moved) == 70 && MiniPose.turn(moved) == 3 && MiniPose.y0(moved) == 63, "A pose measured from another point shifts its offset only");
  }

  private static void meshes(MiniData.Library lib) {
    var castle = lib.find("vesper_castle");
    if (castle == null) return;
    var a = MiniBuild.build(castle, 0, false, MiniPick.FULL);
    var b = MiniBuild.build(castle, 0, false, MiniPick.FULL);
    check(a.vertices() == b.vertices() && java.util.Arrays.equals(a.vb(), b.vb()) && java.util.Arrays.equals(a.ib(), b.ib()), "Building a model twice gives the same mesh");
    check(a.vertices() > 100 && a.vertices() < 60000 && a.indices() % 6 == 0 && a.indices() / 6 * 4 == a.vertices(), "A castle is a few thousand quads: " + a.vertices() + " vertices");
    var seen = new int[1];
    for (int i = 0; i < a.indices(); i++) if (a.ib()[i] < 0 || a.ib()[i] >= a.vertices()) seen[0]++;
    check(seen[0] == 0, "Every index points at a vertex");
    var bb = java.nio.ByteBuffer.wrap(a.vb()).order(java.nio.ByteOrder.nativeOrder());
    float lo = Float.MAX_VALUE, hi = -Float.MAX_VALUE, far = 0;
    for (int i = 0; i < a.vertices(); i++) {
      float x = bb.getFloat(i * 16), y = bb.getFloat(i * 16 + 4), z = bb.getFloat(i * 16 + 8);
      lo = Math.min(lo, y);
      hi = Math.max(hi, y);
      far = Math.max(far, Math.max(Math.abs(x), Math.abs(z)));
    }
    check(lo >= -MiniBuild.SKIRT - 0.01f && hi <= castle.maxHeight() + 0.01f && Math.abs(hi - a.top()) < 0.01f, "The model spans the skirt to its height: " + lo + " to " + hi);
    check(far <= a.radius() && far > 4, "The model stays inside its radius");
    var turned = MiniBuild.build(castle, 1, false, MiniPick.FULL);
    check(turned.vertices() == a.vertices() && !java.util.Arrays.equals(turned.vb(), a.vb()), "A quarter turn moves the same quads");
    var around = MiniBuild.build(castle, 0, false, MiniPick.FULL);
    check(java.util.Arrays.equals(around.vb(), a.vb()), "The turn does not leak between builds");
    var block = MiniBuild.build(castle, 2, false, MiniPick.BLOCK);
    check(block.vertices() > 0 && block.vertices() <= 40 && block.vertices() < a.vertices() / 4, "The far view is one or two blocks: " + block.vertices() + " vertices");
    // lighting: a top face is brighter than a wall of the same colour
    int topLight = 0, wallLight = 255;
    var m = MiniBuild.build(castle, 0, false, MiniPick.BLOCK);
    var mb = java.nio.ByteBuffer.wrap(m.vb()).order(java.nio.ByteOrder.nativeOrder());
    for (int i = 0; i + 3 < m.vertices(); i += 4) {
      boolean flat = mb.getFloat(i * 16 + 4) == mb.getFloat((i + 1) * 16 + 4) && mb.getFloat(i * 16 + 4) == mb.getFloat((i + 2) * 16 + 4);
      int g = m.vb()[i * 16 + 13] & 255;
      if (flat) topLight = Math.max(topLight, g);
      else wallLight = Math.min(wallLight, g);
    }
    check(topLight > wallLight, "A roof is lit more than a wall: " + topLight + " over " + wallLight);
    var coarse = MiniBuild.build(castle, 0, false, MiniPick.COARSE);
    check(coarse.vertices() > 0 && coarse.vertices() < a.vertices() && Math.abs(coarse.top() - a.top()) < 0.01f, "The coarse model is lighter and as tall: " + coarse.vertices() + " of " + a.vertices() + " vertices");
    var pooled = MiniBuild.pool(castle);
    check(pooled.cols() == (castle.cols() + 1) / 2 && pooled.c() == castle.c() * 2 && pooled.maxHeight() == castle.maxHeight(), "Pooling halves the grid and doubles the cell");
    check(MiniPick.lod(MiniPick.COARSE_PIXELS) == MiniPick.COARSE && MiniPick.lod(MiniPick.COARSE_PIXELS - 1) == MiniPick.BLOCK, "The coarse model comes between the block and the whole");
    int[] count = new int[1];
    for (var mini : lib.byId().values()) {
      var one = MiniBuild.build(mini, 0, false, MiniPick.FULL);
      if (one.vertices() == 0) count[0]++;
      check(one.vertices() < 90000, mini.id() + " stays under 90000 vertices: " + one.vertices());
    }
    check(count[0] == 0, "Every miniature builds a mesh: " + count[0] + " are empty");
    check(MiniBuild.grain(3, 4) == MiniBuild.grain(3, 4) && MiniBuild.grain(3, 4) >= 240 && MiniBuild.grain(3, 4) <= 270, "The grain of a cell is fixed and small");
    check(MiniPlace.scaleFor(17) > 1f && MiniPlace.scaleFor(17) <= 2f && MiniPlace.scaleFor(40) == 1f && MiniPlace.scaleFor(120) == 1f, "A small structure is drawn larger, a large one at its size");
  }

  private static void picking() {
    check(MiniPick.cap(AtlasConfig.Quality.LOW) == 0 && MiniPick.cap(AtlasConfig.Quality.MEDIUM) == 24 && MiniPick.cap(AtlasConfig.Quality.HIGH) == 64, "The caps are none, 24 and 64");
    long on = AtlasFilter.DEFAULT;
    long off = on & ~(1L << AtlasFilter.MODELS);
    check(AtlasFilter.on(on, AtlasFilter.MODELS), "The models are on by default");
    check(MiniPick.active(on, false, AtlasConfig.Quality.MEDIUM, true), "On, relief, medium, loaded: drawn");
    check(!MiniPick.active(off, false, AtlasConfig.Quality.HIGH, true), "The switch off draws nothing");
    check(!MiniPick.active(on, true, AtlasConfig.Quality.HIGH, true), "The flat map has no models");
    check(!MiniPick.active(on, false, AtlasConfig.Quality.LOW, true), "The lowest quality has no models");
    check(!MiniPick.active(on, false, AtlasConfig.Quality.MEDIUM, false), "No file, no models");
    long old = on & ~(1L << AtlasFilter.MODELS) & ~(1L << AtlasFilter.MODELS_SEEN);
    check(AtlasFilter.on(AtlasFilter.upgrade(old), AtlasFilter.MODELS), "A filter word from before the models gets them on");
    long chosenOff = AtlasFilter.upgrade(off);
    check(!AtlasFilter.on(chosenOff, AtlasFilter.MODELS) && AtlasFilter.upgrade(chosenOff) == chosenOff, "A player who turned them off keeps them off, and the upgrade is stable");
    check(MiniPick.lod(2f) == MiniPick.SKIP && MiniPick.lod(MiniPick.MIN_PIXELS) == MiniPick.BLOCK && MiniPick.lod(MiniPick.FULL_PIXELS - 1) == MiniPick.COARSE && MiniPick.lod(MiniPick.FULL_PIXELS) == MiniPick.FULL, "Small is skipped, medium is one block, large is whole");
    check(!MiniPick.replacesIcon(MiniPick.ICON_PIXELS - 1) && MiniPick.replacesIcon(MiniPick.ICON_PIXELS), "A model replaces the icon only when it is big on the screen");
    // the selection: nearest first, never more than the cap, never a skipped one, the same answer every time
    int n = 100;
    float[] d2 = new float[n];
    byte[] lods = new byte[n];
    for (int i = 0; i < n; i++) {
      d2[i] = (i * 37 % n) * 10f;
      lods[i] = i % 5 == 0 ? MiniPick.SKIP : i % 2 == 0 ? MiniPick.BLOCK : MiniPick.FULL;
    }
    long[] keys = new long[n];
    int[] out = new int[n], again = new int[n];
    int k = MiniPick.select(d2, lods, n, 24, keys, out);
    check(k == 24, "At most 24 are picked: " + k);
    boolean ordered = true, none = true;
    for (int i = 0; i < k; i++) {
      none &= lods[out[i]] != MiniPick.SKIP;
      if (i > 0) ordered &= d2[out[i - 1]] <= d2[out[i]];
    }
    check(ordered && none, "Nearest first, none of the skipped");
    int k2 = MiniPick.select(d2, lods, n, 24, keys, again);
    check(k2 == k && java.util.Arrays.equals(out, again), "The same input picks the same models");
    check(MiniPick.select(d2, lods, n, 0, keys, out) == 0, "A cap of none picks none");
    check(MiniPick.select(d2, lods, n, 500, keys, out) == 80, "A cap above the count picks every one that is not skipped");
    check(MiniPick.select(d2, lods, 0, 24, keys, out) == 0, "Nothing placed, nothing picked");
    // the far view picks the same models the near view would, only cheaper: a model nearer than all the others is always first
    d2[7] = 0f;
    lods[7] = MiniPick.BLOCK;
    MiniPick.select(d2, lods, n, 24, keys, out);
    check(out[0] == 7, "The nearest comes first");
  }

  /** The five villages and the seven ruined portals are different models, not one plan under five names. */
  private static void variants(MiniData.Library lib) {
    var villages = new java.util.HashSet<String>();
    for (var id : new String[] {"village_plains", "village_desert", "village_savanna", "village_snowy", "village_taiga"}) {
      var m = lib.find(id);
      check(m != null, id + " has a miniature");
      if (m != null) villages.add(m.cols() + "x" + m.rows() + ":" + java.util.Arrays.hashCode(m.top()) + ":" + java.util.Arrays.hashCode(m.color()));
    }
    check(villages.size() == 5, "The five villages are five different plans: " + villages.size());
    var portals = new java.util.HashSet<String>();
    for (var m : lib.byId().values())
      if (m.id().contains("ruined_portal")) portals.add(m.cols() + "x" + m.rows() + ":" + java.util.Arrays.hashCode(m.top()) + ":" + java.util.Arrays.hashCode(m.color()));
    check(portals.size() >= 7, "Ruined portals come in at least seven plans: " + portals.size());
    var igloo = lib.find("igloo");
    check(igloo != null && igloo.extent() <= 40, "An igloo is a small model");
  }

  private static void labels() {
    int[] out = new int[2];
    MapLabels.slot(0, 100, 50, 7, 40, out);
    check(out[0] == 107 && out[1] == 46, "Slot 0 is right of the icon, on its line");
    MapLabels.slot(1, 100, 50, 7, 40, out);
    check(out[0] == 53 && out[1] == 46, "Slot 1 is left of the icon, its end at the icon");
    MapLabels.slot(2, 100, 50, 7, 40, out);
    check(out[0] == 80 && out[1] == 33, "Slot 2 is centred above the icon");
    MapLabels.slot(3, 100, 50, 7, 40, out);
    check(out[0] == 80 && out[1] == 58, "Slot 3 is centred below the icon");
    check(!MapLabels.leader(3) && MapLabels.leader(4) && MapLabels.leader(7), "The four corner slots are joined to their icon by a line");
    // every slot of one icon is different, so a crowd has eight places to try
    var seen = new java.util.HashSet<String>();
    for (int k = 0; k < MapLabels.SLOTS; k++) {
      MapLabels.slot(k, 100, 50, 7, 40, out);
      seen.add(out[0] + "," + out[1]);
    }
    check(seen.size() == MapLabels.SLOTS, "The eight slots are eight different places");
    int[] taken = {10, 10, 50, 21, 60, 10, 80, 21};
    int[] owner = {-1, 3};
    check(MapLabels.clash(taken, owner, 8, 9, 30, 12, 20), "A name over another name or icon is a clash");
    check(!MapLabels.clash(taken, owner, 8, 9, 100, 12, 20) && !MapLabels.clash(taken, owner, 8, 9, 30, 40, 20), "Clear ground is no clash");
    check(!MapLabels.clash(taken, owner, 8, 3, 65, 12, 10) && MapLabels.clash(taken, owner, 8, 9, 65, 12, 10), "A name may overlap its own icon and no other");
    check(MapLabels.shorten("Castle Vharndale of the Ashen Court").equals("Castle Vharndale"), "The far view drops the clause after 'of'");
    check(MapLabels.shorten("Village").equals("Village") && MapLabels.shorten(null).isEmpty(), "A short name is kept");
    var longName = MapLabels.shorten("The Extraordinarily Long Winded Wandering Name Without Clauses");
    check(longName.length() <= MapLabels.SHORT_MAX + 1 && longName.endsWith("\u2026") && longName.startsWith("The Extraordinarily"), "A long name is cut at a word with an ellipsis: " + longName);
    check(MapLabels.key(255, 900, 5) < MapLabels.key(9, 0, 1) && MapLabels.key(9, 10, 40) < MapLabels.key(9, 20, 1) && MapLabels.key(9, 10, 1) < MapLabels.key(9, 10, 2), "Higher rank first, then nearer the middle, then the index");
    check(MapLabels.index(MapLabels.key(7, 123, 4097)) == 4097, "The index comes back out of the key");
    MapLabels.leaderEnd(100, 50, 120, 60, 30, out);
    check(out[0] == 120 && out[1] == 60, "A leader line ends at the corner of the plate nearest the icon");
  }

  private static void wire() {
    long[] keys = {Atlas.pack(0, 3, -9, 9), Atlas.pack(4, 40, 300000, -300000)};
    int[] poses = {MiniPose.pack(2, false, 12, -9, 70), MiniPose.NONE};
    var sites = new AtlasNet.Sites(true, keys, new byte[] {0, 5}, poses);
    var buf = new io.netty.buffer.UnpooledByteBufAllocator(false).buffer();
    AtlasNet.Sites.CODEC.encode(buf, sites);
    var back = AtlasNet.Sites.CODEC.decode(buf);
    check(back.equals(sites) && java.util.Arrays.equals(back.poses(), poses), "The places payload carries the poses");
    check(buf.writerIndex() <= 4 + 2 * 13 + 2, "Two places with poses cost " + buf.writerIndex() + " bytes");
    var plain = new AtlasNet.Sites(false, keys, new byte[] {0, 0});
    check(plain.poses().length == 2 && plain.poses()[0] == 0, "A list built with no poses has none");
    var e = new AtlasData.Entry();
    e.discover(keys[0]);
    e.poses.put(keys[0], poses[0]);
    var back2 = AtlasData.Entry.load(e.save());
    check(back2.poses.get(keys[0]) == poses[0] && back2.found.contains(keys[0]), "The pose is saved with the discovery");
    e.poses.put(12345L, 7);
    check(!AtlasData.Entry.load(e.save()).poses.containsKey(12345L), "A pose with no discovery is dropped on load");
    var site = new AtlasPlaces.Site(0, 10, 64, 20, Atlas.place(Atlas.type("noctis", "vesper_castle")), 0, 0, net.minecraft.network.chat.Component.empty(), net.minecraft.network.chat.Component.empty(), "", keys[0], 0, poses[0]);
    var lib = library();
    var placed = MiniPlace.place(lib, site, (x, z) -> MapSample.pack(70, 5, false, 0, false) | MapSample.KNOWN);
    check(placed != null && placed.turn == 2 && placed.mini == lib.find("vesper_castle"), "A site with a pose is placed turned as the server said");
    if (placed != null) check(Math.abs(placed.x - (-9 + 12 + 0.5)) < 0.01 && Math.abs(placed.z - (9 - 9 + 0.5)) < 0.01, "and about the centre of the key, not the name's centre: " + placed.x + ", " + placed.z);
    var bare = new AtlasPlaces.Site(0, 10, -1, 20, Atlas.place(Atlas.type("noctis", "vesper_castle")), 0, 0, net.minecraft.network.chat.Component.empty(), net.minecraft.network.chat.Component.empty(), "", 0, 0, 0);
    var hidden = MiniPlace.place(lib, bare, (x, z) -> MapSample.pack(70, 5, false, 0, false) | MapSample.KNOWN);
    check(hidden == null, "A structure whose pose the server has not sent is not drawn (a wrong turn is worse than none)");
    var village = new AtlasPlaces.Site(0, 10, -1, 20, Atlas.place(Atlas.type("minecraft", "village_plains")), 0, 0, net.minecraft.network.chat.Component.empty(), net.minecraft.network.chat.Component.empty(), "", 0, 0, 0);
    var onRelief = MiniPlace.place(lib, village, (x, z) -> MapSample.pack(70, 5, false, 0, false) | MapSample.KNOWN);
    check(onRelief != null && onRelief.turn == 0 && Math.abs(onRelief.base - 70) < 0.01, "A vanilla model has no pose to know: it stands on the relief, turned north: " + (onRelief == null ? "null" : onRelief.base));
    var nothing = new AtlasPlaces.Site(0, 10, -1, 20, new Atlas.Place("no_such_structure", Atlas.Kind.RUIN, "", "x"), 0, 0, net.minecraft.network.chat.Component.empty(), net.minecraft.network.chat.Component.empty(), "", 0, 0, 0);
    check(MiniPlace.place(lib, nothing, (x, z) -> 0) == null, "A place with no miniature is not placed");
  }
}
