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
 * What the Atlas keeps for each player (docs/ATLAS.md): the quests followed, the places discovered, the Nemesis being tracked and one
 * custom waypoint per dimension. Stored with the overworld as {@code noctis:atlas}. Server thread only, bounded, and every saved field has a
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
    /** The Nemesis being tracked, a UUID text, or empty. */
    String tracked = "";
    /** Custom waypoint per dimension number: x and z, absent when none. */
    final Map<Integer, int[]> custom = new LinkedHashMap<>();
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
      if (found.contains(key) || found.size() >= Atlas.MAX_FOUND) return false;
      found.add(key);
      return true;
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
      t.putString("track", tracked);
      var c = new CompoundTag();
      for (var e : custom.entrySet()) c.putIntArray(Integer.toString(e.getKey()), e.getValue());
      t.put("custom", c);
      t.putLong("touch", touch);
      return t;
    }

    static Entry load(CompoundTag t) {
      var e = new Entry();
      for (var x : t.getListOrEmpty("follow")) if (x instanceof StringTag s && e.follow.size() < FOLLOW) e.follow.add(Quest.clip(s.value()));
      for (var x : t.getListOrEmpty("seen")) if (x instanceof StringTag s && e.seen.size() < SEEN) e.seen.add(Quest.clip(s.value()));
      long[] f = t.getLongArray("found").orElse(new long[0]);
      for (int i = 0; i < f.length && i < Atlas.MAX_FOUND; i++) e.found.add(f[i]);
      e.tracked = Quest.clip(t.getStringOr("track", ""));
      t.getCompound("custom").ifPresent(c -> {
        for (var k : c.keySet()) {
          try {
            int d = Integer.parseInt(k);
            int[] v = c.getIntArray(k).orElse(new int[0]);
            if (d >= 0 && d < Atlas.DIMS && v.length == 2) e.custom.put(d, v);
          } catch (NumberFormatException ignored) {
          }
        }
      });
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
