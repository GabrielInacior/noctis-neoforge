package br.noctis;

import br.noctis.QuestData.Book;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.UUID;
import net.minecraft.core.registries.Registries;
import net.minecraft.network.chat.Component;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.fml.common.EventBusSubscriber;
import net.neoforged.neoforge.event.entity.player.PlayerEvent;
import net.neoforged.neoforge.event.tick.ServerTickEvent;

/**
 * The server side of the Atlas (docs/ATLAS.md): follows the quests the player follows, finds the places the player comes near, and keeps the
 * client's copy of both up to date. Everything runs once a second for each player, staggered by the player's id, so the cost
 * is a few map lookups per player per second and nothing at all while nobody is online.
 */
@EventBusSubscriber(modid = "noctis")
final class AtlasServer {
  private AtlasServer() {}

  /** What each player's client was last told, so an unchanged second sends nothing. */
  static final Map<UUID, AtlasNet.State> LAST = new HashMap<>();
  /** Where each player was when the last probe for places ran: chunk x, chunk z, dimension, game time. */
  private static final Map<UUID, long[]> PROBE = new HashMap<>();

  /** Per second work for one player. */
  static void step(MinecraftServer s, ServerPlayer p) {
    var data = AtlasData.of(s);
    var e = data.entry(p.getUUID(), s.overworld().getGameTime());
    if (Quests.enabled() && sync(s, p, e)) data.setDirty();
    if (probe(s, p, e)) data.setDirty();
    if (retryPoses(s, p, e)) data.setDirty();
    push(s, p, false);
  }

  @SubscribeEvent
  static void tick(ServerTickEvent.Post ev) {
    var s = ev.getServer();
    int t = s.getTickCount();
    long t0 = Perf.t();
    for (var p : s.getPlayerList().getPlayers()) if ((t + p.getId()) % 20 == 0) step(s, p);
    Perf.end("AtlasServer.tick", t0);
  }

  @SubscribeEvent
  static void login(PlayerEvent.PlayerLoggedInEvent ev) {
    if (ev.getEntity() instanceof ServerPlayer p) {
      var s = Quests.server(p);
      LAST.remove(p.getUUID());
      push(s, p, true);
      sites(s, p);
      var e = AtlasData.of(s).get(p.getUUID());
      marks(p, e == null ? new AtlasData.Entry() : e);
    }
  }

  @SubscribeEvent
  static void logout(PlayerEvent.PlayerLoggedOutEvent ev) {
    LAST.remove(ev.getEntity().getUUID());
    PROBE.remove(ev.getEntity().getUUID());
    RATE.remove(ev.getEntity().getUUID());
    POSE_AT.remove(ev.getEntity().getUUID());
  }

  @SubscribeEvent
  static void moved(PlayerEvent.PlayerChangedDimensionEvent ev) {
    if (ev.getEntity() instanceof ServerPlayer p) push(Quests.server(p), p, true);
  }

  @SubscribeEvent
  static void respawned(PlayerEvent.PlayerRespawnEvent ev) {
    if (ev.getEntity() instanceof ServerPlayer p) push(Quests.server(p), p, true);
  }

  @SubscribeEvent
  static void commands(net.neoforged.neoforge.event.RegisterCommandsEvent ev) {
    AtlasCommand.register(ev.getDispatcher());
  }

  // ------------------------------------------------------------------ following

  enum Followed {
    FOLLOWED, UNFOLLOWED, FULL
  }

  /** The ids of the quests that are live now, in book order. */
  static List<String> live(Book b) {
    var out = new ArrayList<String>();
    if (b != null) for (var q : b.quests) if (q.state.live()) out.add(q.id.toString());
    return out;
  }

  /** Brings a player's follow list in line with the book: ended quests leave, new ones join while there is room, the HUD focus mirrors the first. */
  static boolean sync(MinecraftServer s, ServerPlayer p, AtlasData.Entry e) {
    var b = Quests.peek(p);
    if (b == null) return false;
    var live = live(b);
    boolean changed = e.prune(live);
    changed |= e.auto(live, b.pinned);
    String focus = e.follow.isEmpty() ? "" : e.follow.getFirst();
    if (!b.pinned.equals(focus)) {
      b.pinned = focus;
      Quests.dirty(s);
      Journals.changed(p);
      changed = true;
    }
    return changed;
  }

  /** Follows a live quest or stops following it. Five at most; the newest followed is the one the HUD panel writes out. */
  static Followed toggle(MinecraftServer s, ServerPlayer p, Quest q) {
    var data = AtlasData.of(s);
    var e = data.entry(p.getUUID(), s.overworld().getGameTime());
    var b = Quests.book(s, p);
    var id = q.id.toString();
    e.seen.add(id);
    Followed r;
    if (!q.state.live()) r = Followed.UNFOLLOWED;
    else if (e.isFollowed(id)) {
      e.unfollow(id);
      r = Followed.UNFOLLOWED;
    } else r = e.follow(id) ? Followed.FOLLOWED : Followed.FULL;
    b.pinned = e.follow.isEmpty() ? "" : e.follow.getFirst();
    Quests.dirty(s);
    data.setDirty();
    if (r == Followed.FULL) Noctis.say(p, T.tr("§6You can follow %s quests at once. Stop following one first.", AtlasData.FOLLOW));
    push(s, p, true);
    return r;
  }

  // ------------------------------------------------------------------ the state the client draws

  static AtlasNet.State state(MinecraftServer s, ServerPlayer p) {
    var e = AtlasData.of(s).get(p.getUUID());
    if (e == null) return Guidance.decorate(p, AtlasNet.State.none());
    var b = Quests.peek(p);
    var follows = new ArrayList<String>();
    for (var id : e.follow) {
      var q = b == null ? null : b.find(NemesisData.uuid(id));
      if (q != null && q.state.live()) follows.add(id);
    }
    var quests = new ArrayList<AtlasNet.Info>();
    int pact = Noctis.get(p, "path");
    if (b != null)
      for (var q : b.quests)
        if (q.state.live() && quests.size() < AtlasNet.State.QUESTS) {
          var o = DialogueQuests.current(q);
          quests.add(new AtlasNet.Info(q.id.toString(), Waypoints.group(q, pact).ordinal(), DialogueQuests.text(q, "title"), q.state == Quest.State.READY ? T.tr("Return to %s", DialogueQuests.giver(q)) : o == null ? Component.empty() : DialogueQuests.describe(q, o), q.state == Quest.State.READY, DialogueQuests.slots(p, q)));
        }
    return Guidance.decorate(p, new AtlasNet.State(follows, quests, e.tracked, Waypoints.of(p, false)));
  }

  static void push(MinecraftServer s, ServerPlayer p, boolean force) {
    if (!AtlasNet.reachable(p)) return;
    var st = state(s, p);
    var old = force ? null : LAST.get(p.getUUID());
    if (st.equals(old)) return;
    LAST.put(p.getUUID(), st);
    AtlasNet.send(p, st);
  }

  /** The whole list of discovered places with their owners as the brain knows them now. */
  static void sites(MinecraftServer s, ServerPlayer p) {
    var e = AtlasData.of(s).get(p.getUUID());
    long[] keys = e == null ? new long[0] : e.found.toLongArray();
    byte[] owners = new byte[keys.length];
    int[] poses = new int[keys.length];
    for (int i = 0; i < keys.length; i++) {
      owners[i] = owner(s, keys[i]);
      poses[i] = e.poses.get(keys[i]);
    }
    AtlasNet.send(p, new AtlasNet.Sites(true, keys, owners, poses));
  }

  private static byte owner(MinecraftServer s, long key) {
    var place = Atlas.place(Atlas.packType(key));
    return place == null ? 0 : (byte) (Waypoints.owner(s, Atlas.packDim(key), place.id(), Atlas.packX(key), Atlas.packZ(key)) + 1);
  }

  // ------------------------------------------------------------------ what the client asks

  static void act(ServerPlayer p, AtlasNet.Act m) {
    var s = Quests.server(p);
    var data = AtlasData.of(s);
    var e = data.entry(p.getUUID(), s.overworld().getGameTime());
    switch (m.action()) {
      case AtlasNet.Act.TRACK -> {
        var uuid = NemesisData.uuid(m.id());
        var rec = uuid == null || !Nemesis.enabled() ? null : Nemesis.data(s).byId.get(uuid);
        if (rec == null || AtlasNemesis.read(rec, p.getUUID(), WorldBrain.get(s).dims) == null) return;
        e.tracked = uuid.toString();
      }
      case AtlasNet.Act.UNTRACK -> {
        if (e.tracked.isEmpty()) return;
        e.tracked = "";
      }
      case AtlasNet.Act.SITES -> {
        sites(s, p);
        return;
      }
      case AtlasNet.Act.PREF -> {
        if (AtlasNet.Act.PREF_DEATH.equals(m.id())) {
          e.deathMark = m.x() != 0;
          data.setDirty();
        }
        return;
      }
      case AtlasNet.Act.FOLLOW -> {
        if (Guidance.ID.equals(m.id())) {
          Guidance.toggle(p);
          push(s, p, true);
          return;
        }
        var b = Quests.peek(p);
        var q = b == null ? null : b.find(NemesisData.uuid(m.id()));
        if (q != null) toggle(s, p, q);
        return;
      }
      default -> {
        return;
      }
    }
    data.setDirty();
    push(s, p, true);
  }

  // ------------------------------------------------------------------ waypoints

  /** When each player's current second began and how many changes they asked for in it. */
  private static final Map<UUID, long[]> RATE = new HashMap<>();

  /** Lets the tests start a fresh second for a player. */
  static final java.util.function.Consumer<UUID> RATE_RESET = RATE::remove;

  /** Whether this player may ask for one more change now: {@link Marks#PER_SECOND} a second, a window that restarts. */
  static boolean allow(UUID who, long now) {
    var r = RATE.computeIfAbsent(who, k -> new long[] {now, 0});
    if (now - r[0] >= 20 || now < r[0]) {
      r[0] = now;
      r[1] = 0;
    }
    return ++r[1] <= Marks.PER_SECOND;
  }

  /** A change to the waypoints, as the client asked. Every field is checked in {@link Marks}; a failed change tells the player why in one line. */
  static void mark(ServerPlayer p, AtlasNet.MarkAct m) {
    var s = Quests.server(p);
    var data = AtlasData.of(s);
    long now = s.overworld().getGameTime();
    if (!allow(p.getUUID(), now)) return;
    var e = data.entry(p.getUUID(), now);
    Marks.Result r;
    switch (m.op()) {
      case AtlasNet.MarkAct.ADD -> r = Marks.add(e.marks, m.name(), m.dim(), m.x(), m.y(), m.z(), m.color(), m.icon());
      case AtlasNet.MarkAct.HERE -> r = Marks.add(e.marks, m.name(), Atlas.dim(p.level()), p.getBlockX(), p.getBlockY(), p.getBlockZ(), m.color(), m.icon());
      case AtlasNet.MarkAct.EDIT -> r = Marks.edit(e.marks, m.id(), m.name(), m.color(), m.icon());
      case AtlasNet.MarkAct.SHOW -> r = Marks.show(e.marks, m.id(), m.shown());
      case AtlasNet.MarkAct.DELETE -> r = Marks.remove(e.marks, m.id());
      default -> {
        return;
      }
    }
    if (r == Marks.Result.OK) {
      data.setDirty();
      marks(p, e);
    } else if (r == Marks.Result.FULL) Noctis.say(p, T.tr("§6You have %s waypoints. Delete one first.", Marks.CAP));
    else if (r == Marks.Result.CLOSE) Noctis.say(p, T.tr("§6There is a waypoint here already."));
  }

  /** Sends the whole list of waypoints. */
  static void marks(ServerPlayer p, AtlasData.Entry e) {
    AtlasNet.send(p, new AtlasNet.MarkList(java.util.List.copyOf(e.marks)));
  }

  @SubscribeEvent
  static void died(net.neoforged.neoforge.event.entity.living.LivingDeathEvent ev) {
    if (ev.getEntity() instanceof ServerPlayer p) fell(p);
  }

  /** The player fell: a death waypoint where, unless the player turned it off (the setting lives on the server, sent by the client). Returns whether one was made. */
  static boolean fell(ServerPlayer p) {
    var s = Quests.server(p);
    int dim = Atlas.dim(p.level());
    if (!Marks.dimOk(dim)) return false;
    var data = AtlasData.of(s);
    var e = data.entry(p.getUUID(), s.overworld().getGameTime());
    if (!e.deathMark) return false;
    Marks.death(e.marks, dim, p.getBlockX(), p.getBlockY(), p.getBlockZ());
    data.setDirty();
    marks(p, e);
    return true;
  }

  // ------------------------------------------------------------------ discovery

  /** How many chunks around the player the probe looks at: the discovery radius in whole chunks. */
  static final int PROBE_CHUNKS = Atlas.FOUND_RADIUS / 16;

  /**
   * Looks for places whose footprint is within {@link Atlas#FOUND_RADIUS} blocks of the player and have not been found yet. The player's chunk
   * and the ones around are asked for the structures that reach them (the chunk's own structure references), so a castle two hundred blocks
   * wide is found from its edge and not only from the chunk it started in. Runs when the player has changed chunk or every ten seconds.
   */
  static boolean probe(MinecraftServer s, ServerPlayer p, AtlasData.Entry e) {
    var level = p.level() instanceof ServerLevel l ? l : null;
    if (level == null) return false;
    int dim = Atlas.dim(level);
    if (dim == Atlas.HALL) return false;
    int cx = p.getBlockX() >> 4, cz = p.getBlockZ() >> 4;
    long now = level.getGameTime();
    var last = PROBE.get(p.getUUID());
    if (last != null && last[0] == cx && last[1] == cz && last[2] == dim && now - last[3] < 200) return false;
    PROBE.put(p.getUUID(), new long[] {cx, cz, dim, now});
    var registry = level.registryAccess().lookupOrThrow(Registries.STRUCTURE);
    boolean any = false;
    var fresh = new ArrayList<Long>();
    for (int dz = -PROBE_CHUNKS; dz <= PROBE_CHUNKS; dz++)
      for (int dx = -PROBE_CHUNKS; dx <= PROBE_CHUNKS; dx++) {
        var chunk = level.getChunkSource().getChunkNow(cx + dx, cz + dz);
        if (chunk == null) continue;
        for (var ref : chunk.getAllReferences().entrySet()) {
          var id = registry.getKey(ref.getKey());
          if (id == null) continue;
          int type = Atlas.type(id.getNamespace(), id.getPath());
          if (type < 0) continue;
          for (long l : ref.getValue()) {
            var start = level.getChunkSource().getChunkNow(net.minecraft.world.level.ChunkPos.getX(l), net.minecraft.world.level.ChunkPos.getZ(l));
            if (start == null) continue;
            var st = start.getStartForStructure(ref.getKey());
            if (st == null || !st.isValid()) continue;
            var box = st.getBoundingBox();
            if (!near(box.minX(), box.minY(), box.minZ(), box.maxX(), box.maxY(), box.maxZ(), p.getBlockX(), p.getBlockY(), p.getBlockZ())) continue;
            var c = box.getCenter();
            long key = Atlas.pack(dim, type, c.getX(), c.getZ());
            if (e.discover(key)) {
              fresh.add(key);
              e.poses.put(key, pose(st, c.getX(), c.getZ()));
              // the registry of names agrees: the place the atlas found is discovered there too, with its title and its page in the Gazetteer
              PlaceNames.discoverAt(p, id.getNamespace() + ":" + id.getPath(), c.getX(), c.getZ());
            }
          }
        }
        if (fresh.size() >= 8) break;
      }
    for (long key : fresh) {
      any = true;
      byte owner = owner(s, key);
      AtlasNet.send(p, new AtlasNet.Found(key, owner - 1));
      AtlasNet.send(p, new AtlasNet.Sites(false, new long[] {key}, new byte[] {owner}, new int[] {e.poses.get(key)}));
    }
    return any;
  }

  /**
   * A place was named and discovered by the registry of names (walking up to it): the atlas counts it as found too, so the map and the compass
   * show it with no second message. A structure the atlas does not list has no entry (the client still draws it from the names, see AtlasPlaces).
   */
  static void named(ServerPlayer p, PlaceNames.Place place) {
    int split = place.sid.indexOf(':');
    int type = Atlas.type(place.sid.substring(0, split), place.sid.substring(split + 1));
    int dim = Atlas.dim(place.dim);
    if (type < 0 || dim == Atlas.HALL || dim < 0) return;
    var s = Quests.server(p);
    var data = AtlasData.of(s);
    var e = data.entry(p.getUUID(), s.overworld().getGameTime());
    long key = Atlas.pack(dim, type, place.x, place.z);
    if (!e.discover(key)) return;
    int pose = p.level() instanceof ServerLevel level && Atlas.dim(level) == dim ? poseAt(level, place.sid, place.x, place.z) : MiniPose.NONE;
    if (pose == NO_JIGSAW) pose = MiniPose.NONE;
    e.poses.put(key, pose);
    data.setDirty();
    byte owner = owner(s, key);
    AtlasNet.send(p, new AtlasNet.Sites(false, new long[] {key}, new byte[] {owner}, new int[] {pose}));
  }

  /**
   * How the structure of a start stands, for the model on the map: the turn of its first jigsaw piece, where that piece's centre is from the centre of the structure's
   * box (the key of the place) and the world height of the piece's lowest layer. {@link MiniPose#NONE} for a start with no jigsaw piece (the model then stands on the relief).
   */
  static int pose(net.minecraft.world.level.levelgen.structure.StructureStart st, int keyX, int keyZ) {
    for (var piece : st.getPieces()) {
      if (!(piece instanceof net.minecraft.world.level.levelgen.structure.PoolElementStructurePiece pe)) continue;
      var box = pe.getBoundingBox();
      var c = box.getCenter();
      return MiniPose.pack(pe.getRotation().ordinal(), false, c.getX() - keyX, c.getZ() - keyZ, box.minY());
    }
    return MiniPose.NONE;
  }

  /** Answer of {@link #poseAt} for a structure that was found and has no jigsaw piece: there is no pose to wait for. */
  static final int NO_JIGSAW = Integer.MIN_VALUE;

  /** Places whose pose is still unknown and was asked for on this run, per player, so a retry that finds nothing is not repeated every second. */
  private static final Map<UUID, Long> POSE_AT = new HashMap<>();

  /**
   * The pose of the structure with this id whose box holds the point, read when its chunk is loaded: the start in the chunk of the point, or in the chunk the
   * point's chunk refers to (a structure starts in one chunk and reaches many). {@link MiniPose#NONE} when the chunk of the point or the chunk of the start is not
   * loaded (ask again later), {@link #NO_JIGSAW} when the start was read and has no jigsaw piece.
   */
  static int poseAt(ServerLevel level, String sid, int x, int z) {
    var chunk = level.getChunkSource().getChunkNow(x >> 4, z >> 4);
    if (chunk == null) return MiniPose.NONE;
    var registry = level.registryAccess().lookupOrThrow(Registries.STRUCTURE);
    String path = sid.substring(sid.indexOf(':') + 1);
    for (var en : chunk.getAllStarts().entrySet()) {
      var id = registry.getKey(en.getKey());
      int r = poseOf(en.getValue(), id == null ? null : id.getPath(), path, x, z);
      if (r != MiniPose.NONE) return r;
    }
    for (var en : chunk.getAllReferences().entrySet()) {
      var id = registry.getKey(en.getKey());
      if (id == null || !path.equals(id.getPath())) continue;
      for (long l : en.getValue()) {
        var start = level.getChunkSource().getChunkNow(net.minecraft.world.level.ChunkPos.getX(l), net.minecraft.world.level.ChunkPos.getZ(l));
        if (start == null) continue;
        int r = poseOf(start.getStartForStructure(en.getKey()), path, path, x, z);
        if (r != MiniPose.NONE) return r;
      }
    }
    return MiniPose.NONE;
  }

  private static int poseOf(net.minecraft.world.level.levelgen.structure.StructureStart st, String idPath, String path, int x, int z) {
    if (idPath == null || !path.equals(idPath) || st == null || !st.isValid()) return MiniPose.NONE;
    var box = st.getBoundingBox();
    if (x < box.minX() - 8 || x > box.maxX() + 8 || z < box.minZ() - 8 || z > box.maxZ() + 8) return MiniPose.NONE;
    var c = box.getCenter();
    int pose = pose(st, c.getX(), c.getZ());
    return pose == MiniPose.NONE ? NO_JIGSAW : rebase(pose, c.getX() - x, c.getZ() - z);
  }

  /** How many places without a pose are asked about in one pass. */
  static final int POSE_TRIES = 8;

  /**
   * A place found while its chunk was not loaded (the name registry found it, or the chunk unloaded between the probe and the pose) has no pose, and the map
   * does not draw a model it could turn the wrong way. Every five seconds the places of this dimension that still have none are looked up again, a few at a
   * time, in the chunks that are loaded; a pose that is found is saved and sent. Cost: one pass over at most 4096 keys every five seconds, and a chunk lookup for
   * the (few) keys without a pose.
   */
  static boolean retryPoses(MinecraftServer s, ServerPlayer p, AtlasData.Entry e) {
    if (!(p.level() instanceof ServerLevel level)) return false;
    long now = level.getGameTime();
    var last = POSE_AT.get(p.getUUID());
    if (last != null && now - last < 100) return false;
    POSE_AT.put(p.getUUID(), now);
    int dim = Atlas.dim(level), tries = 0;
    var keys = new ArrayList<Long>();
    for (long key : e.found.toLongArray()) {
      if (Atlas.packDim(key) != dim || e.poses.get(key) != MiniPose.NONE) continue;
      var place = Atlas.place(Atlas.packType(key));
      if (place == null || tries >= POSE_TRIES) continue;
      int x = Atlas.packX(key), z = Atlas.packZ(key);
      if (level.getChunkSource().getChunkNow(x >> 4, z >> 4) == null) continue;
      tries++;
      int pose = poseAt(level, place.id(), x, z);
      if (pose == MiniPose.NONE || pose == NO_JIGSAW) continue;
      e.poses.put(key, pose);
      keys.add(key);
    }
    if (keys.isEmpty()) return false;
    long[] ks = new long[keys.size()];
    byte[] owners = new byte[ks.length];
    int[] poses = new int[ks.length];
    for (int i = 0; i < ks.length; i++) {
      ks[i] = keys.get(i);
      owners[i] = owner(s, ks[i]);
      poses[i] = e.poses.get(ks[i]);
    }
    AtlasNet.send(p, new AtlasNet.Sites(false, ks, owners, poses));
    return true;
  }

  /** The same pose measured from another reference point: the offset gains the shift between the two (the key of a named place is its settlement centre, not the box centre). */
  static int rebase(int pose, int dx, int dz) {
    return MiniPose.pack(MiniPose.turn(pose), MiniPose.mirror(pose), MiniPose.ox(pose) + dx, MiniPose.oz(pose) + dz, MiniPose.y0(pose));
  }

  /** Whether a point is inside a box grown by the discovery radius sideways and by 64 blocks up and down. */
  static boolean near(int minX, int minY, int minZ, int maxX, int maxY, int maxZ, int x, int y, int z) {
    long dx = Math.max(Math.max(minX - x, 0), x - maxX), dz = Math.max(Math.max(minZ - z, 0), z - maxZ);
    int dy = Math.max(Math.max(minY - y, 0), y - maxY);
    return dx * dx + dz * dz <= (long) Atlas.FOUND_RADIUS * Atlas.FOUND_RADIUS && dy <= 64;
  }
}
