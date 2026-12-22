package br.noctis;

import java.util.Comparator;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.UUID;
import net.minecraft.ChatFormatting;
import net.minecraft.core.BlockPos;
import net.minecraft.core.HolderSet;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.core.registries.Registries;
import net.minecraft.network.chat.Component;
import net.minecraft.network.chat.MutableComponent;
import net.minecraft.resources.Identifier;
import net.minecraft.resources.ResourceKey;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.world.level.Level;
import net.neoforged.neoforge.common.NeoForge;
import net.neoforged.neoforge.event.tick.PlayerTickEvent;

/**
 * "What now, and where": the one next step of the story for a player. It feeds the data the Atlas and the Journal already draw (an entry and a
 * marker with the id {@link #ID}, the HUD tracker when no quest is pinned, a "where" line in the thread chapter) and gives two quiet cues, one
 * when the next step changes and one on arriving. No screen knows it exists. The follow key turns it off and on like any quest.
 */
final class Guidance {
  private Guidance() {}

  /** The id of the guide's entry and marker in the Atlas state. Never a UUID, so it can never be a quest. */
  static final String ID = "story";
  static final String OFF = "guideOff", LAST = "guideAt", CUED = "guideCued";

  /** {@code placed} means there is a spot in the overworld to point at. */
  record Next(String key, Component title, Component step, Component place, boolean placed, int x, int z) {}

  private static final Map<UUID, Next> CACHE = new HashMap<>();

  static void init() {
    NeoForge.EVENT_BUS.addListener(PlayerTickEvent.Post.class, Perf.w("Guidance.tick", Guidance::onTick));
    NeoForge.EVENT_BUS.addListener(net.neoforged.neoforge.event.entity.player.PlayerEvent.PlayerLoggedOutEvent.class, e -> CACHE.remove(e.getEntity().getUUID()));
  }

  static void onTick(PlayerTickEvent.Post e) {
    if (!(e.getEntity() instanceof ServerPlayer p) || p.tickCount % 10 != 0 || !Quests.enabled()) return;
    long now = p.level().getGameTime();
    Prologue.tick(p, now);
    Trials.tick(p, now);
    if (p.tickCount % 40 == 0) refresh(p);
  }

  static Next next(ServerPlayer p) {
    return CACHE.get(p.getUUID());
  }

  static boolean off(ServerPlayer p) {
    return Noctis.get(p, OFF) != 0;
  }

  static void toggle(ServerPlayer p) {
    Noctis.put(p, OFF, off(p) ? 0 : 1);
  }

  /** Works out the next step again, says so when it changed, and rings when the player reaches its place. */
  static Next refresh(ServerPlayer p) {
    var n = compute(p);
    if (n == null) {
      CACHE.remove(p.getUUID());
      return null;
    }
    CACHE.put(p.getUUID(), n);
    var data = Noctis.data(p);
    var last = data.getStringOr(LAST, "");
    if (!n.key().equals(last)) {
      data.putString(LAST, n.key());
      Journals.changed(p);
      if (!off(p) && !Prologue.active(p)) {
        Noctis.say(p, T.tr("§6✦ Next: §f%s §8(%s)", n.step(), n.place()));
        p.level().playSound(null, p.blockPosition(), SoundEvents.BOOK_PAGE_TURN, SoundSource.PLAYERS, .8f, .8f);
      }
    }
    if (n.placed() && !off(p) && !Prologue.active(p) && p.level().dimension() == Level.OVERWORLD && !n.key().equals(data.getStringOr(CUED, ""))) {
      double dx = n.x() - p.getX(), dz = n.z() - p.getZ();
      if (dx * dx + dz * dz < 48 * 48) {
        data.putString(CUED, n.key());
        p.sendOverlayMessage(T.tr("§eThe lamp leans toward this place"));
        p.level().playSound(null, p.blockPosition(), SoundEvents.AMETHYST_BLOCK_CHIME, SoundSource.PLAYERS, 1.4f, .7f);
        p.level().sendParticles(ParticleTypes.END_ROD, p.getX(), p.getY() + .15, p.getZ(), 14, 1.1, .1, 1.1, .01);
      }
    }
    return n;
  }

  private static Next step(ServerPlayer p, String key, Component title, Component step, String where) {
    var spot = resolve(p, where);
    return new Next(key, title, step, describe(p, where, spot), spot != null, spot == null ? 0 : spot.getX(), spot == null ? 0 : spot.getZ());
  }

  static Next compute(ServerPlayer p) {
    var story = story(p);
    if (Noctis.get(p, "path") == 0 || Prologue.active(p)) return story;
    if (story != null && !story.key().endsWith("@")) return story;
    var road = Road.next(p);
    if (road == null) return story;
    return !road.key().endsWith("@") || story == null ? road : story;
  }

  private static Next story(ServerPlayer p) {
    var st = Prologue.state(p);
    if (Prologue.active(p)) {
      var title = T.tr("The Night the Lamp Broke");
      int stage = Prologue.stage(p);
      var line = stage == Prologue.OMEN ? T.tr("Listen to the bell.")
          : stage == Prologue.MEETING ? T.tr("Speak with Wenna Sallow.")
          : stage == Prologue.HUNT ? T.tr("Stand with Wenna against the Unremembered.")
          : T.tr("Hear Wenna out.");
      var m = st.mentor;
      var spot = m == null || m.level().dimension() != Level.OVERWORLD ? null : m.blockPosition();
      return new Next("prologue." + stage, title, line, spot == null ? T.tr("Close by") : T.tr("Beside you"), spot != null, spot == null ? 0 : spot.getX(), spot == null ? 0 : spot.getZ());
    }
    int pact = Noctis.get(p, "path");
    if (pact == 0) {
      var b = Quests.peek(p);
      if (b != null && b.flags.contains("prologue_vampire")) return step(p, "take.vampire", T.tr("The Night the Lamp Broke"), T.tr("Use the Chalice to take the blood."), "any");
      if (b != null && b.flags.contains("prologue_werewolf")) return step(p, "take.werewolf", T.tr("The Night the Lamp Broke"), T.tr("Use the Wolf's Fang to take the moon."), "any");
      if (b != null && b.flags.contains("prologue_hunter")) return step(p, "take.hunter", T.tr("The Night the Lamp Broke"), T.tr("Use the Hunter's Medal to take the silver."), "any");
      if (Prologue.stage(p) < Prologue.DONE) return null;
      return step(p, "take.any", T.tr("The Night the Lamp Broke"), T.tr("Choose a pact: make a Chalice, a Wolf's Fang or a Hunter's Medal and use it."), "any");
    }
    Story.sync(p);
    var threads = new java.util.ArrayList<>(Story.threads());
    // the side streets (the town's witnesses, the reckonings) lead only when nothing else does
    threads.sort(Comparator.comparingInt((Story.Thread t) -> t.id().equals("town") || t.id().equals("turns") ? 1 : 0).thenComparingInt(Story.Thread::act));
    int level = Web.level(p);
    Next locked = null;
    for (var t : threads) {
      if (!t.pact().isEmpty() && pact != List.of("", "vampire", "werewolf", "hunter").indexOf(t.pact())) continue;
      if (!Story.all(p, t.start())) continue;
      for (var s : t.steps()) {
        if (Story.all(p, s.done())) continue;
        int need = level(s.where());
        if (level < need) {
          if (locked == null) locked = step(p, t.id() + "." + s.id() + "@", Component.translatable(t.title()), T.tr("%s (at Blood Level %s)", Component.translatable(s.text()), need), place(s.where()));
        } else return step(p, t.id() + "." + s.id(), Component.translatable(t.title()), Component.translatable(s.text()), place(s.where()));
        break;
      }
    }
    return locked;
  }

  static String place(String where) {
    int at = where.indexOf('@');
    return at < 0 ? where : where.substring(0, at);
  }

  static int level(String where) {
    int at = where.indexOf('@');
    return at < 0 ? 0 : Integer.parseInt(where.substring(at + 1));
  }

  /** The line under a step in the Journal, or null when there is nothing to say. */
  static Component placeLine(ServerPlayer p, String where) {
    var w = place(where);
    return T.tr("Where: %s", describe(p, w, resolve(p, w, false)));
  }

  // ------------------------------------------------------------------ places

  private static final Map<String, String> TOWN_OF = Map.of("vesper", "vesper_town", "frostfang", "frostfang_lodge", "dawn", "hunter_village");

  /** The overworld spot of a "site:" or "faction:" place: a settlement the world knows, else the nearest structure, searched once and kept. */
  static BlockPos resolve(ServerPlayer p, String where) {
    return resolve(p, where, true);
  }

  /** Without {@code search} only what is already known is used (the Journal lists many steps and must not search for each). */
  static BlockPos resolve(ServerPlayer p, String where, boolean search) {
    var site = where.startsWith("site:") ? where.substring(5) : where.startsWith("faction:") ? TOWN_OF.get(where.substring(8)) : null;
    if (site == null || !(p.level() instanceof ServerLevel here)) return null;
    var l = here.getServer().overworld();
    var brain = WorldBrain.get(l.getServer());
    int dim = brain.dimIfKnown(Level.OVERWORLD.identifier());
    int faction = where.startsWith("faction:") ? SceneTalk.factionId(where.substring(8)) : -1;
    WorldBrain.Settlement best = null;
    double bestD = Double.MAX_VALUE;
    for (var s : brain.settlements.values()) {
      if (s.dim != dim || (faction >= 0 ? s.faction != faction : !s.site.equals(site))) continue;
      double d = Math.pow(s.x - p.getX(), 2) + Math.pow(s.z - p.getZ(), 2);
      if (d < bestD) {
        bestD = d;
        best = s;
      }
    }
    if (best != null) return new BlockPos(best.x, best.y, best.z);
    var data = Noctis.data(p);
    var key = "gw_" + site;
    long packed = data.getLongOr(key, Long.MIN_VALUE);
    if (packed != Long.MIN_VALUE) return BlockPos.of(packed);
    // searched only from the overworld, and after a miss not again for five minutes
    long now = l.getGameTime();
    if (!search || here != l || now < data.getLongOr(key + "_at", 0L)) return null;
    data.putLong(key + "_at", now + 6000);
    var found = locate(l, site, p.blockPosition());
    if (found != null) data.putLong(key, found.asLong());
    return found;
  }

  private static BlockPos locate(ServerLevel l, String site, BlockPos from) {
    var holder = l.registryAccess().lookupOrThrow(Registries.STRUCTURE).get(ResourceKey.create(Registries.STRUCTURE, Identifier.fromNamespaceAndPath("noctis", site)));
    if (holder.isEmpty()) return null;
    var hit = l.getChunkSource().getGenerator().findNearestMapStructure(l, HolderSet.direct(holder.get()), from, 64, false);
    return hit == null ? null : hit.getFirst();
  }

  private static Component name(String where) {
    if (where.startsWith("site:")) {
      var s = WorldBrain.SITES.get(where.substring(5));
      return s == null ? T.tr("A lost place") : T.tr(s.name());
    }
    int f = SceneTalk.factionId(where.substring(8));
    return f < 0 ? T.tr("A town") : T.tr("A town of %s", T.tr(Denizens.FACTIONS[f].name()));
  }

  static Component describe(ServerPlayer p, String where, BlockPos spot) {
    if (where.equals("hall")) return p.level().dimension() == Hall.KEY ? T.tr("Here, in the Hall of Oaths") : T.tr("The Hall of Oaths (/noctis hall)");
    if (where.equals("realm:limiar")) return p.level().dimension() == Noctis.REALM ? T.tr("Here, in the Limiar: stand quietly and wait") : T.tr("The Limiar, through the Mirror");
    if (where.equals("realm:gehena")) return Denizens.realm(p.level()).equals("gehena") ? T.tr("Here, in Gehena: stand quietly and wait") : T.tr("Gehena, beyond the Crimson Gate");
    if (where.startsWith("site:") || where.startsWith("faction:")) {
      MutableComponent n = name(where).copy();
      if (spot == null) return T.tr("%s (not yet found)", n);
      if (p.level().dimension() != Level.OVERWORLD) return T.tr("%s, in the overworld", n);
      double dx = spot.getX() - p.getX(), dz = spot.getZ() - p.getZ();
      return T.tr("%s, %s blocks %s", n, (int) Math.round(Math.hypot(dx, dz) / 10) * 10, T.tr(compass(dx, dz)));
    }
    return T.tr("anywhere");
  }

  private static final String[] WINDS = {T.n("north"), T.n("northeast"), T.n("east"), T.n("southeast"), T.n("south"), T.n("southwest"), T.n("west"), T.n("northwest")};

  static String compass(double dx, double dz) {
    return WINDS[Math.floorMod((int) Math.round(Math.atan2(dx, -dz) / (Math.PI / 4)), 8)];
  }

  // ------------------------------------------------------------------ the Atlas

  /** Adds the guide to what the Atlas sends: an entry, a followed id and, when there is a spot, a marker. */
  static AtlasNet.State decorate(ServerPlayer p, AtlasNet.State st) {
    var n = next(p);
    var road = Road.next(p);
    if (road != null && !off(p) && !Prologue.active(p) && (n == null || !n.key().startsWith("road."))) {
      var list = new java.util.ArrayList<>(st.quests());
      if (list.size() < AtlasNet.State.QUESTS) list.add(new AtlasNet.Info("road", Atlas.Group.MAIN.ordinal(), road.title(), T.tr("%s (%s)", road.step(), road.place()), false));
      st = new AtlasNet.State(st.follows(), list, st.tracked(), st.points());
    }
    if (n == null) return st;
    var follows = new java.util.ArrayList<>(st.follows());
    var quests = new java.util.ArrayList<>(st.quests());
    var points = new java.util.ArrayList<>(st.points());
    var sub = T.tr("%s (%s)", n.step(), n.place());
    if (quests.size() < AtlasNet.State.QUESTS) quests.add(new AtlasNet.Info(ID, Atlas.Group.MAIN.ordinal(), n.title(), sub, false));
    boolean followed = !off(p) && follows.size() < AtlasData.FOLLOW;
    if (followed) follows.add(ID);
    if (n.placed() && points.size() < AtlasNet.State.MAX)
      points.add(0, new Waypoints.Point(Waypoints.Type.QUEST, Atlas.I_QUEST, 0, n.x(), -1, n.z(), 0, 0, 0, -1, Atlas.Group.MAIN.ordinal(), ID, n.title(), sub));
    return new AtlasNet.State(follows, quests, st.tracked(), points);
  }

  /** The HUD line of the story, when the player has no quest pinned. */
  static DialogueNet.Tracker tracker(ServerPlayer p) {
    var n = next(p);
    if (n == null || off(p)) return DialogueNet.Tracker.none();
    int distance = !n.placed() || p.level().dimension() != Level.OVERWORLD ? -1 : (int) Math.round(Math.hypot(p.getX() - n.x(), p.getZ() - n.z()) / 5) * 5;
    return new DialogueNet.Tracker(true, n.title(), n.step(), 0, 0, false, distance, -1, Map.of());
  }
}
