package br.noctis;

import static br.noctis.WorldBrain.F;

import br.noctis.WorldBrain.SState;
import net.minecraft.core.BlockPos;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.entity.EntitySpawnReason;
import net.minecraft.world.entity.monster.Monster;
import net.neoforged.neoforge.common.NeoForge;
import net.neoforged.neoforge.event.entity.living.FinalizeSpawnEvent;
import net.neoforged.neoforge.event.tick.PlayerTickEvent;

/**
 * What owning ground means to the player (docs/FACTION_AI.md 4.1 and section 14): the border is announced, the prices and tolls
 * follow the owner's lacks, the patrols and the monsters follow the owner's strength, a besieged or burning settlement shows
 * it, and what a player does is turned into the mood of the owner and the grievances of its neighbours.
 *
 * <p>All of it reads the brain and the realm; nothing here scans entities. The per-player work is one region lookup every five
 * seconds.
 */
final class Territory {
  private Territory() {}

  /** Percent of natural monster spawns that never happen inside ground held by a faction with this stance of order. Hunters ward their ground; the courts bring night creatures. */
  static final int WARD_PCT = 45;

  static void init() {
    NeoForge.EVENT_BUS.addListener(net.neoforged.neoforge.event.tick.PlayerTickEvent.Post.class, Perf.w("Territory.onPlayerTick", Territory::onPlayerTick));
    NeoForge.EVENT_BUS.addListener(Territory::onSpawn);
  }

  // ------------------------------------------------------------------ the player crosses a border

  /** The owner of the ground under the player when last told, so a border is announced once. */
  private static final java.util.Map<java.util.UUID, Long> LAST = new java.util.HashMap<>();

  static void onPlayerTick(PlayerTickEvent.Post e) {
    if (!(e.getEntity() instanceof ServerPlayer p) || !(p.level() instanceof ServerLevel l) || !Config.brain()) return;
    if (p.tickCount % 100 != 37 || p.isSpectator()) return;
    var b = WorldBrain.get(l);
    var r = Realm.book(l);
    var id = l.dimension().identifier();
    var reg = b.regionAt(id, p.getBlockX(), p.getBlockZ(), false);
    int owner = reg == null ? -1 : reg.owner;
    boolean contested = reg != null && reg.contested;
    long state = (owner + 1) | (contested ? 64L : 0);
    var last = LAST.put(p.getUUID(), state);
    if (last == null || last != state) announce(p, b, r, owner, contested, reg);
    // a settlement under siege or fire shows it to those who stand near it
    if (p.tickCount % 200 == 37) smoke(l, b, p);
  }

  private static void announce(ServerPlayer p, WorldBrain b, Realm r, int owner, boolean contested, WorldBrain.Region reg) {
    if (owner < 0 && !contested) return;
    if (contested && reg != null) {
      int top = reg.top(), second = -1;
      for (int f = 0; f < F; f++) if (f != top && reg.inf[f] >= WorldBrain.CONTEST_MIN && (second < 0 || reg.inf[f] > reg.inf[second])) second = f;
      if (top >= 0 && second >= 0) {
        p.sendOverlayMessage(T.tr("§6Contested ground: %s and %s", Denizens.FACTIONS[top].title(), Denizens.FACTIONS[second].title()));
        return;
      }
    }
    if (owner < 0) return;
    int rung = b.rung(p.getUUID(), owner);
    int toll = r.fac[owner].toll;
    String tail = rung >= 3 ? T.s("they are looking for you") : rung >= 1 ? T.s("they watch you") : r.warsOf(owner) > 0 ? T.s("at war") : toll >= 10 ? T.s("tolls are high") : "";
    p.sendOverlayMessage(tail.isEmpty() ? T.tr("§7Lands of %s", Denizens.FACTIONS[owner].title()) : T.tr("§7Lands of %s • %s", Denizens.FACTIONS[owner].title(), tail));
  }

  /** Smoke over a settlement that burns, a column over one that is besieged. */
  static void smoke(ServerLevel l, WorldBrain b, ServerPlayer p) {
    int d = b.dimIfKnown(l.dimension().identifier());
    if (d < 0) return;
    for (var s : b.settlements.values()) {
      if (s.dim != d || (s.state != SState.BURNING.ordinal() && s.state != SState.BESIEGED.ordinal())) continue;
      double dx = s.x - p.getX(), dz = s.z - p.getZ();
      if (dx * dx + dz * dz > 160.0 * 160.0) continue;
      int y = l.getHeight(net.minecraft.world.level.levelgen.Heightmap.Types.MOTION_BLOCKING_NO_LEAVES, s.x, s.z);
      boolean burning = s.state == SState.BURNING.ordinal();
      for (int i = 0; i < 6; i++) {
        double a = l.getRandom().nextDouble() * Math.PI * 2, rr = l.getRandom().nextDouble() * Math.min(20, s.radius);
        l.sendParticles(burning ? ParticleTypes.LARGE_SMOKE : ParticleTypes.CAMPFIRE_SIGNAL_SMOKE, s.x + Math.cos(a) * rr, y + 1, s.z + Math.sin(a) * rr, 3, .4, 1.2, .4, .01);
        if (burning) l.sendParticles(ParticleTypes.FLAME, s.x + Math.cos(a) * rr, y + .5, s.z + Math.sin(a) * rr, 1, .3, .2, .3, .01);
      }
    }
  }

  // ------------------------------------------------------------------ monsters follow the owner

  /**
   * Natural monster spawns inside ground held by the Order are warded away part of the time (the holy ground), and near a
   * caravan or a patrol of any faction the road is kept clear. Cheap: a region lookup and a short loop over the parties.
   */
  static void onSpawn(FinalizeSpawnEvent e) {
    if (!(e.getLevel() instanceof ServerLevel l) || !Config.brain() || !(e.getEntity() instanceof Monster)) return;
    var why = e.getSpawnType();
    if (why != EntitySpawnReason.NATURAL && why != EntitySpawnReason.CHUNK_GENERATION) return;
    if (e.getEntity().getPersistentData().contains("noctisClan") || !e.getEntity().getPersistentData().getStringOr("noctisParty", "").isEmpty()) return;
    var b = WorldBrain.get(l);
    int x = (int) e.getX(), z = (int) e.getZ();
    int owner = b.ownerAt(l.dimension().identifier(), x, z);
    if (owner >= 0 && WorldBrain.bloc(owner) == 2 && l.getRandom().nextInt(100) < WARD_PCT) {
      e.setSpawnCancelled(true);
      return;
    }
    var r = Realm.book(l);
    int d = b.dimIfKnown(l.dimension().identifier());
    for (var p : r.parties) {
      if (p.dim != d || p.kind == Parties.WARBAND || p.gone) continue;
      int[] at = p.where();
      double dx = at[0] - x, dz = at[1] - z;
      if (dx * dx + dz * dz < 32 * 32) {
        e.setSpawnCancelled(true);
        return;
      }
    }
  }

  // ------------------------------------------------------------------ what a player's deed means to the world

  /**
   * A crime against a faction, as the realm sees it. The settlement nearest the deed grows restless, the faction grows angry, and
   * a faction that is a friend of the player (they hold it in high esteem) is blamed by the injured one in whispers: to do a
   * thing for your friends is to put them in danger. Called by {@link Ladder#commit}.
   */
  static void deed(ServerLevel l, ServerPlayer p, int faction, Ladder.Crime c, BlockPos at, int witnesses, long now) {
    var b = WorldBrain.get(l);
    var r = Realm.book(l);
    int amount = witnesses > 0 ? c.seen : c.unseen;
    if (amount <= 0) return;
    var fc = r.fac[faction];
    fc.anger = Math.min(100, fc.anger + Math.max(1, amount / 3));
    fc.lastDeed = now;
    var s = b.within(l.dimension().identifier(), at.getX(), at.getZ(), 80, faction);
    if (s != null) {
      var h = r.hold(s);
      if (h != null) {
        h.unrest = Math.min(100, h.unrest + amount);
        h.morale = Math.max(0, h.morale - amount / 2);
        if (c == Ladder.Crime.THEFT) h.stock[Realm.SILVER] = Math.max(0, h.stock[Realm.SILVER] - 1);
      }
    }
    if (witnesses > 0 && (c == Ladder.Crime.MURDER || c == Ladder.Crime.GUARD || c == Ladder.Crime.ASSAULT)) {
      for (int g = 0; g < F; g++) {
        if (g == faction || b.esteem(p.getUUID(), g) < 60) continue;
        // the player is known as a friend of g: faction blames g
        fc.grief[g] = Math.min(100, fc.grief[g] + 5);
        Gossip.start(r, Realm.W_RAIDED, faction, g, 35, faction, now);
      }
      if (c == Ladder.Crime.GUARD && now - fc.lastDeed > 2000 || r.rnd(4) == 0) {
        int dim = b.dim(l.dimension().identifier());
        r.write(now, Realm.Ch.DEED, faction, -1, dim, at.getX(), at.getZ(), 0, s == null ? "" : s.site);
      }
    }
  }

  // ------------------------------------------------------------------ the posts of the war

  /**
   * The clan whose guards a war post (an armour stand of a structure) should spawn: its settlement's owner now, none where the
   * settlement has fallen. {@code home} is what the structure was built for.
   */
  static int garrisonClan(ServerLevel l, BlockPos pos, int home) {
    if (!Config.brain()) return home;
    var b = WorldBrain.get(l);
    var s = b.within(l.dimension().identifier(), pos.getX(), pos.getZ(), 40, -1);
    if (s == null) return home;
    if (s.state == SState.FALLEN.ordinal()) return 0;
    int clan = Denizens.FACTIONS[s.faction].clan();
    return clan;
  }

  /**
   * The faction whose raiders come to a post by night: the faction that owns the settlement is at war with, or on the brink of
   * war with, the nearest enemy. Returns -1 when the settlement has no enemy within reach and the night is quiet.
   */
  static int rival(ServerLevel l, BlockPos pos) {
    if (!Config.brain()) return -1;
    var b = WorldBrain.get(l);
    var s = b.within(l.dimension().identifier(), pos.getX(), pos.getZ(), 40, -1);
    if (s == null) return -1;
    var r = Realm.book(l);
    int best = -1, worst = -24;
    for (int f = 0; f < F; f++) {
      if (f == s.faction) continue;
      int rel = b.relation(s.faction, f) - (r.atWar(s.faction, f) ? 50 : 0);
      if (rel < worst && Diplomacy.gap(b, s.faction, f) <= 900) {
        worst = rel;
        best = f;
      }
    }
    return best;
  }
}
