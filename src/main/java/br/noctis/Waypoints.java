package br.noctis;

import br.noctis.Quest.Kind;
import br.noctis.Quest.State;
import java.util.ArrayList;
import java.util.List;
import java.util.UUID;
import net.minecraft.network.chat.Component;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerPlayer;

/**
 * The one question the compass and the map ask the server: which markers does this player have (docs/ATLAS.md). Quest objectives of
 * the live quests (the followed ones first), the Nemesis being tracked, the places discovered and the bed. The player's own waypoints, the death
 * mark among them, are {@link Marks} and travel on their own. Everything is computed from existing data, read only; nothing here changes a quest or a Nemesis.
 */
final class Waypoints {
  private Waypoints() {}

  enum Type {
    QUEST, SITE, NEMESIS, BED, MARK;

    static Type of(int i) {
      return i >= 0 && i < values().length ? values()[i] : MARK;
    }
  }

  /**
   * One marker. {@code dim} is an {@link Atlas} dimension number. {@code y} is -1 when the height is not known (the client reads it
   * off the terrain). {@code radius} is the area of a quest objective or the uncertainty of a Nemesis sighting, in blocks. {@code age} is
   * the age of a sighting in days. {@code owner} is a faction index or -1; {@code group} the {@link Atlas.Group} ordinal of a quest;
   * {@code color} an ARGB colour or 0 for the default of the icon. {@code id} names the quest or the Nemesis.
   */
  record Point(Type type, int icon, int dim, int x, int y, int z, int color, int radius, int age, int owner, int group, String id, Component label, Component sub) {}

  /** Where an objective points: a dimension number, a position and the radius of the area (0 for a point). */
  record Target(int dim, int x, int y, int z, int radius) {}

  /** Every marker the player has. {@code sites} false leaves out the discovered places (the compass wants the rest at 1 Hz). */
  /** Quests that are live but not followed still get a marker for the map (the compass draws only the followed ones), up to this many. */
  static final int MORE = 12;

  static List<Point> of(ServerPlayer p, boolean sites) {
    var s = Quests.server(p);
    var out = new ArrayList<Point>();
    var data = AtlasData.of(s).get(p.getUUID());
    var book = Quests.peek(p);
    if (data != null && book != null) {
      // the followed quests first, then the other live ones (the map can show them all), at most MORE of those
      for (var id : data.follow) {
        var q = book.find(NemesisData.uuid(id));
        if (q == null || !q.state.live()) continue;
        var pt = quest(s, p, q);
        if (pt != null) out.add(pt);
      }
      int more = 0;
      for (var q : book.quests) {
        if (!q.state.live() || data.isFollowed(q.id.toString()) || more >= MORE) continue;
        var pt = quest(s, p, q);
        if (pt != null) {
          out.add(pt);
          more++;
        }
      }
    }
    if (data != null && !data.tracked.isEmpty()) {
      var n = AtlasNemesis.marker(s, p, data.tracked);
      if (n != null) out.add(n);
    }
    var respawn = p.getRespawnConfig();
    if (respawn != null) {
      var g = respawn.respawnData().globalPos();
      out.add(new Point(Type.BED, Atlas.I_BED, Atlas.dim(g.dimension()), g.pos().getX(), g.pos().getY(), g.pos().getZ(), 0, 0, 0, -1, 0, "", T.tr("Your respawn point"), Component.empty()));
    }
    if (sites && data != null) {
      for (long k : data.found) {
        var pt = site(s, k);
        if (pt != null) out.add(pt);
      }
      out.addAll(AtlasNemesis.met(s, p, data.tracked));
    }
    return out;
  }

  /** A discovered place as a marker, with its owner as the world brain knows it now. */
  static Point site(MinecraftServer s, long key) {
    var place = Atlas.place(Atlas.packType(key));
    if (place == null) return null;
    int dim = Atlas.packDim(key), x = Atlas.packX(key), z = Atlas.packZ(key);
    int owner = owner(s, dim, place.id(), x, z);
    return new Point(Type.SITE, Atlas.iconFor(place, AtlasFilter.realmOf(owner + 1)), dim, x, -1, z, 0, 0, 0, owner, 0, "", T.tr(place.name()), Component.empty());
  }

  /** The faction that holds the ground a place stands on: the influence owner when the brain knows one, else the place's own faction, else -1. */
  static int owner(MinecraftServer s, int dim, String id, int x, int z) {
    int own = -1;
    var site = WorldBrain.SITES.get(id);
    if (site != null) own = site.faction();
    if (Config.brain() && dim >= 0 && dim < Atlas.DIM_ID.length) {
      var key = net.minecraft.resources.ResourceKey.create(net.minecraft.core.registries.Registries.DIMENSION, net.minecraft.resources.Identifier.parse(Atlas.DIM_ID[dim]));
      var level = s.getLevel(key);
      if (level != null) {
        int o = WorldBrain.owner(level, x, z);
        if (o >= 0) own = o;
      }
    }
    return own;
  }

  /** The marker of a followed quest: where its current objective is, or where to return when it is ready. Null when the objective has no place. */
  static Point quest(MinecraftServer s, ServerPlayer p, Quest q) {
    var t = target(s, p, q);
    if (t == null) return null;
    int pact = Noctis.get(p, "path");
    var group = group(q, pact);
    Component sub;
    var o = DialogueQuests.current(q);
    if (q.state == State.READY) sub = T.tr("Return to %s", DialogueQuests.giver(q));
    else sub = o == null ? Component.empty() : DialogueQuests.describe(q, o);
    int y = t.y();
    return new Point(Type.QUEST, q.state == State.READY ? Atlas.I_QUEST_DONE : t.radius() > 0 ? Atlas.I_AREA : Atlas.I_QUEST, t.dim(), t.x(), y, t.z(), 0, t.radius(), 0, q.faction, group.ordinal(), q.id.toString(), DialogueQuests.text(q, "title"), sub);
  }

  /** The group of a quest for this player (see {@link Atlas#group}). */
  static Atlas.Group group(Quest q, int pact) {
    return Atlas.group(q.template, q.tier, q.faction, q.param("target").length() > 0 || hasNemesis(q), pact);
  }

  private static boolean hasNemesis(Quest q) {
    for (var o : q.objectives) if (o.kind == Kind.KILL_NEMESIS) return true;
    return false;
  }

  /** Resolves the place of a quest's current objective. Pure of side effects; every lookup is a map or a loaded-entity read. */
  static Target target(MinecraftServer s, ServerPlayer p, Quest q) {
    int here = Atlas.dim(p.level());
    if (q.state == State.READY) {
      var at = where(s, q.giver, q.settlement);
      return at == null ? null : new Target(at.dim(), at.x(), at.y(), at.z(), 0);
    }
    var o = DialogueQuests.current(q);
    if (o == null) return null;
    if (o.radius > 0) {
      int d = o.dim.isEmpty() ? here : Atlas.dim(o.dim);
      return new Target(d, o.x(), o.y(), o.z(), o.radius);
    }
    if (o.kind == Kind.KILL_NEMESIS && !q.param("x").isEmpty()) {
      int d = q.param("dim").isEmpty() ? here : Atlas.dim(q.param("dim"));
      return new Target(d, num(q.param("x")), -1, num(q.param("z")), Math.max(0, num(q.param("radius"))));
    }
    // an open search marks nothing; a delivery marks its recipient once there is something to hand over
    if (o.kind == Kind.KILL_MOB || o.kind == Kind.FEED || o.kind == Kind.BREW || o.kind == Kind.CRAFT) return null;
    if (o.kind == Kind.DELIVER_ITEM && Quests.count(p, o.key) == 0) return null;
    UUID npc = NemesisData.uuid(o.npc);
    var at = where(s, npc, q.settlement);
    if (at == null && q.giver != null) at = where(s, q.giver, q.settlement);
    return at == null ? null : new Target(at.dim(), at.x(), at.y(), at.z(), 0);
  }

  private static int num(String t) {
    try {
      return Integer.parseInt(t);
    } catch (NumberFormatException e) {
      return 0;
    }
  }

  /** Where a resident is: the entity if it is loaded anywhere, else the settlement the quest belongs to. */
  private static Target where(MinecraftServer s, UUID who, UUID settlement) {
    if (who != null) {
      for (var level : s.getAllLevels()) {
        var e = level.getEntity(who);
        if (e != null && e.isAlive()) return new Target(Atlas.dim(level), e.getBlockX(), e.getBlockY(), e.getBlockZ(), 0);
      }
    }
    if (settlement != null && Config.brain()) {
      var brain = WorldBrain.get(s);
      var st = brain.settlements.get(settlement);
      if (st != null && st.dim >= 0 && st.dim < brain.dims.size()) return new Target(Atlas.dim(brain.dims.get(st.dim)), st.x, st.y, st.z, 0);
    }
    return null;
  }
}
