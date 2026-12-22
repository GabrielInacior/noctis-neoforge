package br.noctis;

import com.mojang.serialization.Codec;
import it.unimi.dsi.fastutil.longs.LongLinkedOpenHashSet;
import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.LinkedHashSet;
import java.util.List;
import java.util.Map;
import java.util.UUID;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.nbt.ListTag;
import net.minecraft.nbt.StringTag;
import net.minecraft.resources.Identifier;
import net.minecraft.server.MinecraftServer;
import net.minecraft.world.level.saveddata.SavedData;
import net.minecraft.world.level.saveddata.SavedDataType;

/**
 * What the Atlas keeps for each player (docs/ATLAS.md): the quests followed, the places discovered, the Nemesis being tracked and the player's own waypoints. Stored with the overworld as {@code noctis:atlas}. Server thread only, bounded, and every saved field has a
 * default, so a damaged entry reads as a fresh one.
 */
final class AtlasData extends SavedData {
  static final int VERSION = 1, PLAYERS = 4096, FOLLOW = 5, SEEN = 64;

  /** One player's file. The follow rules are plain methods over plain collections so the tests can run them without a world. */
  static final class Entry {
    /** Quest ids in the order they were followed, the newest first: the first one is the quest the HUD panel writes out. */
    final ArrayList<String> follow = new ArrayList<>();
    /** Quest ids already considered for the automatic follow: a quest the player unfollowed is not followed again. */
    final LinkedHashSet<String> seen = new LinkedHashSet<>();
    final LongLinkedOpenHashSet found = new LongLinkedOpenHashSet();
    /** How each discovered structure stands (see {@link MiniPose}), by key, for the models of the map. A key with no entry has no pose. */
    final it.unimi.dsi.fastutil.longs.Long2IntOpenHashMap poses = new it.unimi.dsi.fastutil.longs.Long2IntOpenHashMap();
    /** The Nemesis being tracked, a UUID text, or empty. */
    String tracked = "";
    /** The player's setting "mark where I fall" (the client sends it at login and when it changes): when it is off the server makes no death waypoint. */
    boolean deathMark = true;
    /** The player's own waypoints, at most {@link Marks#CAP}. */
    final ArrayList<Marks.Mark> marks = new ArrayList<>();
    long touch;

    boolean isFollowed(String id) {
      return follow.contains(id);
    }

    /** Follows a quest (it becomes the first). Returns false when five are already followed. A quest already followed is moved to the front. */
    boolean follow(String id) {
      if (follow.remove(id)) {
        follow.addFirst(id);
        return true;
      }
      if (follow.size() >= FOLLOW) return false;
      follow.addFirst(id);
      return true;
    }

    boolean unfollow(String id) {
      return follow.remove(id);
    }

    /** The automatic follow: every live quest that has not been seen is followed while there is room. Returns whether the list changed. */
    boolean auto(List<String> live, String pinned) {
      boolean changed = false;
      if (pinned != null && !pinned.isEmpty() && live.contains(pinned) && !follow.contains(pinned) && !seen.contains(pinned)) {
        seen.add(pinned);
        if (follow.size() < FOLLOW) {
          follow.addFirst(pinned);
          changed = true;
        }
      }
      for (var id : live) {
        if (seen.contains(id)) continue;
        if (seen.size() >= SEEN) break;
        seen.add(id);
        if (follow.size() < FOLLOW && !follow.contains(id)) {
          follow.add(id);
          changed = true;
        }
      }
      return changed;
    }

    /** Drops what is no longer live from the follow list and from the seen set. */
    boolean prune(List<String> live) {
      boolean changed = follow.removeIf(id -> !live.contains(id));
      seen.retainAll(live);
      return changed;
    }

    /** Adds a discovery. Returns false when it was known or the set is full. */
    boolean discover(long key) {
      if (found.contains(key) || found.size() >= Atlas.MAX_FOUND || hasNear(key)) return false;
      found.add(key);
      return true;
    }

    /** How near two discoveries of the same structure type in the same dimension must be to count as one place (the atlas finds a structure by the centre of its box, the registry of names by its settlement centre). */
    static final int SAME_PLACE = 128;

    /** Whether the same kind of place in the same dimension was already found within {@link #SAME_PLACE} blocks of this one. */
    boolean hasNear(long key) {
      int dim = Atlas.packDim(key), type = Atlas.packType(key), x = Atlas.packX(key), z = Atlas.packZ(key);
      var it = found.iterator();
      while (it.hasNext()) {
        long k = it.nextLong();
        if (Atlas.packDim(k) != dim || Atlas.packType(k) != type) continue;
        long dx = Atlas.packX(k) - x, dz = Atlas.packZ(k) - z;
        if (dx * dx + dz * dz <= (long) SAME_PLACE * SAME_PLACE) return true;
      }
      return false;
    }

    CompoundTag save() {
      var t = new CompoundTag();
      var f = new ListTag();
      for (var id : follow) f.add(StringTag.valueOf(id));
      t.put("follow", f);
      var s = new ListTag();
      for (var id : seen) s.add(StringTag.valueOf(id));
      t.put("seen", s);
      t.putLongArray("found", found.toLongArray());
      long[] pk = new long[poses.size()];
      int[] pv = new int[poses.size()];
      int n = 0;
      for (var en : poses.long2IntEntrySet()) {
        pk[n] = en.getLongKey();
        pv[n++] = en.getIntValue();
      }
      t.putLongArray("poseKeys", pk);
      t.putIntArray("poseValues", pv);
      t.putString("track", tracked);
      t.putBoolean("deathMark", deathMark);
      var c = new ListTag();
      for (var m : marks) {
        var x = new CompoundTag();
        x.putInt("id", m.id());
        x.putString("name", m.name());
        x.putInt("dim", m.dim());
        x.putIntArray("at", new int[] {m.x(), m.y(), m.z()});
        x.putInt("color", m.color());
        x.putInt("icon", m.icon());
        x.putBoolean("shown", m.shown());
        x.putBoolean("auto", m.auto());
        c.add(x);
      }
      t.put("marks", c);
      t.putLong("touch", touch);
      return t;
    }

    static Entry load(CompoundTag t) {
      var e = new Entry();
      for (var x : t.getListOrEmpty("follow")) if (x instanceof StringTag s && e.follow.size() < FOLLOW) e.follow.add(Quest.clip(s.value()));
      for (var x : t.getListOrEmpty("seen")) if (x instanceof StringTag s && e.seen.size() < SEEN) e.seen.add(Quest.clip(s.value()));
      long[] f = t.getLongArray("found").orElse(new long[0]);
      for (int i = 0; i < f.length && i < Atlas.MAX_FOUND; i++) e.found.add(f[i]);
      long[] pk = t.getLongArray("poseKeys").orElse(new long[0]);
      int[] pv = t.getIntArray("poseValues").orElse(new int[0]);
      for (int i = 0; i < Math.min(pk.length, pv.length) && i < Atlas.MAX_FOUND; i++) if (e.found.contains(pk[i])) e.poses.put(pk[i], pv[i]);
      e.tracked = Quest.clip(t.getStringOr("track", ""));
      e.deathMark = t.getBooleanOr("deathMark", true);
      for (var x : t.getListOrEmpty("marks")) {
        if (!(x instanceof CompoundTag c) || e.marks.size() >= Marks.CAP) continue;
        int[] at = c.getIntArray("at").orElse(new int[0]);
        int dim = c.getIntOr("dim", -1), color = c.getIntOr("color", 0), icon = c.getIntOr("icon", 0);
        if (at.length != 3 || !Marks.dimOk(dim) || !Marks.posOk(at[0], at[1], at[2]) || color < 0 || color >= Marks.COLORS.length || icon < 0 || icon >= Marks.ICONS.length) continue;
        int id = c.getIntOr("id", 0);
        if (id <= 0 || Marks.find(e.marks, id) != null) continue;
        e.marks.add(new Marks.Mark(id, Marks.clean(c.getStringOr("name", "")), dim, at[0], at[1], at[2], color, icon, c.getBooleanOr("shown", true), c.getBooleanOr("auto", false)));
      }
      e.touch = t.getLongOr("touch", 0);
      return e;
    }
  }

  final Map<UUID, Entry> players = new LinkedHashMap<>();

  static final Codec<AtlasData> CODEC = CompoundTag.CODEC.xmap(AtlasData::fromTag, AtlasData::toTag);
  static final SavedDataType<AtlasData> TYPE = new SavedDataType<>(Identifier.fromNamespaceAndPath("noctis", "atlas"), () -> new AtlasData(), CODEC);

  static AtlasData of(MinecraftServer s) {
    return s.getDataStorage().computeIfAbsent(TYPE);
  }

  Entry get(UUID id) {
    return players.get(id);
  }

  /** The player's file, made when asked for. At 4096 files the quietest one goes first. */
  Entry entry(UUID id, long now) {
    var e = players.get(id);
    if (e == null) {
      if (players.size() >= PLAYERS) {
        UUID pick = null;
        long low = Long.MAX_VALUE;
        for (var p : players.entrySet()) if (p.getValue().touch < low) {
          low = p.getValue().touch;
          pick = p.getKey();
        }
        if (pick != null) players.remove(pick);
      }
      e = new Entry();
      players.put(id, e);
    }
    e.touch = now;
    return e;
  }

  static CompoundTag toTag(AtlasData d) {
    var t = new CompoundTag();
    t.putInt("version", VERSION);
    var ps = new ListTag();
    for (var e : d.players.entrySet()) {
      var c = e.getValue().save();
      c.putString("id", e.getKey().toString());
      ps.add(c);
    }
    t.put("players", ps);
    return t;
  }

  static AtlasData fromTag(CompoundTag t) {
    var d = new AtlasData();
    if (t.getIntOr("version", 0) != VERSION) return d;
    for (var x : t.getListOrEmpty("players"))
      if (x instanceof CompoundTag c && d.players.size() < PLAYERS) {
        var id = NemesisData.uuid(c.getStringOr("id", ""));
        if (id != null) d.players.put(id, Entry.load(c));
      }
    return d;
  }
}
