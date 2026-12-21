package br.noctis;

import br.noctis.NemesisData.Rec;
import br.noctis.NemesisData.State;
import java.util.ArrayList;
import java.util.Comparator;
import java.util.List;
import java.util.UUID;
import net.minecraft.core.BlockPos;
import net.minecraft.network.chat.Component;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerPlayer;

/**
 * The thin, read-only adapter between the Atlas and the Nemesis system (docs/ATLAS.md section 6). It reads what a Nemesis record
 * already holds (last seen position, time and dimension, state, bounty, what the player knows) and turns it into markers. It never
 * writes to a record and calls nothing but public reads, so the Nemesis code can change underneath it: the only things it depends on
 * are the fields named in {@link #read}.
 */
final class AtlasNemesis {
  private AtlasNemesis() {}

  /** A sighting older than this many days is no longer drawn on the map (the tracked Nemesis is always drawn). */
  static final int MAX_AGE_DAYS = 14;
  /** At most this many met Nemeses are drawn on the map besides the tracked one. */
  static final int MAX_MET = 24;

  /** What the adapter reads of one record. A plain value so the adapter can be tested and so a rewrite of the records changes one method. */
  record Seen(UUID id, int faction, int rank, String name, boolean alive, boolean hunting, int knowledge, int dim, int x, int z, long seenAt) {}

  /** The only place that touches the record fields. Null when the Nemesis was never seen anywhere or is not known to the player. */
  static Seen read(Rec n, UUID player, java.util.List<net.minecraft.resources.Identifier> dims) {
    int k = n.knowledge(player);
    if (player.equals(n.turned) || player.equals(n.captor)) k = Math.max(k, 2);
    if (k < 1 || n.seenDim < 0 || n.seenDim >= dims.size()) return null;
    var at = BlockPos.of(n.seenPos);
    return new Seen(n.id, n.faction, n.rank, n.name, n.state != State.DEAD, n.bounty > 0, k, Atlas.dim(dims.get(n.seenDim)), at.getX(), at.getZ(), n.seenAt);
  }

  /** The uncertainty of a sighting in blocks: it grows with the age, from 16 blocks on the day it was seen to about 380 two weeks later. */
  static int uncertainty(int ageDays) {
    return 16 + 24 * Math.clamp(ageDays, 0, MAX_AGE_DAYS + 1);
  }

  /** How much of the marker is left, 0 to 255, by the age of the sighting. A fresh sighting is solid, a two week old one a ghost. */
  static int alpha(int ageDays) {
    return Math.clamp(255 - ageDays * 255 * 3 / 4 / MAX_AGE_DAYS, 64, 255);
  }

  static int color(int faction) {
    int bloc = WorldBrain.bloc(faction);
    return bloc == 0 ? 0xffc0283c : bloc == 1 ? 0xff6f9fc8 : 0xffd9a93c;
  }

  /** The marker of the Nemesis the player tracks, or null when it is gone, dead or never seen. */
  static Waypoints.Point marker(MinecraftServer s, ServerPlayer p, String id) {
    var uuid = NemesisData.uuid(id);
    if (uuid == null || !Nemesis.enabled()) return null;
    var d = Nemesis.data(s);
    var n = d.byId.get(uuid);
    if (n == null || n.state == State.DEAD) return null;
    var seen = read(n, p.getUUID(), WorldBrain.get(s).dims);
    if (seen == null) return null;
    long now = Nemesis.clock(d, s.overworld().getGameTime());
    return point(d, n, seen, now, true);
  }

  /** The other Nemeses the player has met and seen lately, newest sighting first, at most {@link #MAX_MET}. */
  static List<Waypoints.Point> met(MinecraftServer s, ServerPlayer p, String tracked) {
    var out = new ArrayList<Waypoints.Point>();
    if (!Nemesis.enabled()) return out;
    var d = Nemesis.data(s);
    long now = Nemesis.clock(d, s.overworld().getGameTime());
    var dims = WorldBrain.get(s).dims;
    var list = new ArrayList<Seen>();
    for (var n : d.byId.values()) {
      if (n.state == State.DEAD || n.id.toString().equals(tracked)) continue;
      var seen = read(n, p.getUUID(), dims);
      if (seen == null || age(now, seen.seenAt()) > MAX_AGE_DAYS) continue;
      list.add(seen);
    }
    list.sort(Comparator.comparingLong(Seen::seenAt).reversed());
    for (var seen : list) {
      if (out.size() >= MAX_MET) break;
      out.add(point(d, d.byId.get(seen.id()), seen, now, false));
    }
    return out;
  }

  static int age(long now, long seenAt) {
    return (int) Math.clamp(Math.max(0, now - seenAt) / Nemesis.DAY, 0, 9999);
  }

  private static Waypoints.Point point(NemesisData d, Rec n, Seen seen, long now, boolean tracked) {
    int age = age(now, seen.seenAt());
    Component name = Component.empty().append(Nemesis.rankName(n.bloc(), n.rank)).append(" ").append(Component.literal(n.name));
    Component sub = age == 0 ? T.tr("Seen today") : T.tr("Seen %s days ago", age);
    // group carries the hunting flag of a Nemesis marker: 1 when the record holds a bounty
    return new Waypoints.Point(Waypoints.Type.NEMESIS, Atlas.nemesisIcon(seen.rank()), seen.dim(), seen.x(), -1, seen.z(), color(seen.faction()), tracked ? uncertainty(age) : 0, age, seen.faction(), seen.hunting() ? 1 : 0, n.id.toString(), name, sub);
  }
}
