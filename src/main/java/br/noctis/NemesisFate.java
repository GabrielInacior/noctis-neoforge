package br.noctis;

import br.noctis.NemesisData.Beat;
import br.noctis.NemesisData.Chron;
import br.noctis.NemesisData.Mem;
import br.noctis.NemesisData.Rec;
import br.noctis.NemesisData.State;
import java.util.List;
import java.util.Random;
import java.util.UUID;
import net.minecraft.core.BlockPos;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerLevel;
import net.neoforged.neoforge.common.NeoForge;
import net.neoforged.neoforge.event.tick.ServerTickEvent;

/**
 * What a player's choices turn into over the days that follow (docs/NEMESIS.md, "Depth round"):
 * <ul>
 *   <li><b>Mercy.</b> A spared enemy is not settled. A few days later it decides what it owes: it comes over to the player (it leaves its
 *       clan and asks to speak, the way a defector does), or it turns on them (a lure that ends in an ambush, with a line about the mercy).
 *       The temperament and what passed between them tip the scale; nothing here is random without the dice of the book.</li>
 *   <li><b>Blood.</b> The kin, the lover, the protégés of one a player killed or put to death swear to find the player ({@link #avengers}).
 *       The oath lasts twelve days, and the ones who swore come, one at a time, as an encounter of kind VENGEANCE.</li>
 *   <li><b>The dead.</b> A Nemesis killed by a friend, with business left, walks at its grave for a few weeks ({@link #haunt}).</li>
 * </ul>
 * Pure where it can be: {@link #daily} and {@link #sworn} take the book and the dice; only {@link #haunt} touches the world.
 */
final class NemesisFate {
  private NemesisFate() {}

  static final int PENDING = 4, ALLY = 1, TRAITOR = 2, SETTLED = 3;
  static final long OATH = 12 * Nemesis.DAY;
  /** The chance a spared enemy comes over, by temperament; mercy and honour add, humiliation and betrayal subtract. */
  static double allyChance(Rec n, java.util.UUID player) {
    double p = switch (NemesisArc.of(n)) {
      case DUELIST -> .45;
      case BERSERKER, TACTICIAN -> .25;
      case COWARD -> .3;
      case COLLECTOR -> .15;
      case ZEALOT -> .08;
      case SCHEMER -> .06;
    };
    if (NemesisBody.remembers(n, player, Mem.FAVOUR, Mem.HONOURED, Mem.BRIBED)) p += .12;
    if (NemesisBody.remembers(n, player, Mem.BETRAYED, Mem.BROKE_PROMISE, Mem.HUMILIATED, Mem.BLACKMAILED)) p -= .1;
    return Math.clamp(p, .03, .6);
  }

  /** The chance it turns on the one who spared it: a schemer's mercy is a debt to be got out of, a duellist's is a matter of honour. */
  static double traitorChance(Rec n, java.util.UUID player) {
    double p = switch (NemesisArc.of(n)) {
      case SCHEMER -> .45;
      case ZEALOT -> .25;
      case COLLECTOR -> .2;
      case BERSERKER, TACTICIAN -> .15;
      case COWARD -> .1;
      case DUELIST -> .04;
    };
    if (NemesisBody.remembers(n, player, Mem.FAVOUR, Mem.HONOURED, Mem.BRIBED)) p -= .08;
    if (NemesisBody.remembers(n, player, Mem.BETRAYED, Mem.BROKE_PROMISE, Mem.HUMILIATED, Mem.BLACKMAILED)) p += .15;
    return Math.clamp(p, 0, .6);
  }

  /** A player spared a Nemesis: the matter is left to ripen. */
  static void spared(Rec n, UUID player, long now) {
    if (n.fate != 0 && n.fate != SETTLED) return;
    n.fate = PENDING;
    n.fateWho = player;
    n.fateAt = now + (2 + Math.floorMod(n.seed >>> 9, 5)) * Nemesis.DAY;
  }

  /** The day: a spared enemy decides. */
  static void daily(NemesisData d, List<Rec> list, long now, Random rng) {
    for (var n : list) {
      if (n.fate == PENDING && now >= n.fateAt) decide(d, n, now, rng);
      if (n.avenges != null && now >= n.avengeBy) {
        n.avenges = null;
        d.setDirty();
      }
    }
  }

  static void decide(NemesisData d, Rec n, long now, Random rng) {
    var who = n.fateWho;
    if (n.state == State.DEAD || who == null) {
      n.fate = SETTLED;
      return;
    }
    double roll = rng.nextDouble(), ally = allyChance(n, who);
    // most mercies are simply taken: it goes its way. Some are repaid, a few are paid back in another coin.
    n.fate = roll < ally ? ALLY : roll < ally + traitorChance(n, who) ? TRAITOR : SETTLED;
    if (n.fate == SETTLED) {
      d.setDirty();
      return;
    }
    if (n.fate == ALLY) {
      if (n.rank >= Nemesis.MAX_RANK || n.turned != null || !n.state.seated()) {
        // a Prince cannot walk out of a clan; one already owned or gone has nothing to decide
        n.fate = SETTLED;
        d.setDirty();
        return;
      }
      Nemesis.exile(d, n, now);
      n.defect = who;
      d.log(now, Chron.SPARED_RETURNS, n.faction, n.name, "", n.rank);
      Nemesis.note(n, Beat.RETURNED, now, who, "", 1);
    } else {
      d.log(now, Chron.SPARED_TURNS, n.faction, n.name, "", n.rank);
      Nemesis.note(n, Beat.RETURNED, now, who, "", 2);
    }
    d.setDirty();
  }

  /** A traitor has had its meeting: it is settled whichever way the fight went. */
  static void turned(Rec n) {
    if (n.fate == TRAITOR) n.fate = SETTLED;
  }

  static boolean traitor(Rec n, UUID player) {
    return n.fate == TRAITOR && player != null && player.equals(n.fateWho) && n.state == State.ALIVE;
  }

  // ------------------------------------------------------------------ blood

  /**
   * A player killed or put to death a Nemesis: the people who loved it swear to find them. Returns how many swore. {@code killer} is the
   * player; the oath runs {@link #OATH} from {@code now}.
   */
  static int sworn(NemesisData d, Rec dead, UUID killer, String pname, long now) {
    int c = 0;
    for (var o : d.fac[dead.faction]) {
      if (o == dead || !o.state.seated() || o.turned != null || o.state == State.CAPTIVE) continue;
      boolean close = dead.id.equals(o.kin) || dead.id.equals(o.lover) || dead.id.equals(o.mentor) || o.id.equals(dead.mentor);
      if (!close && NemesisBonds.between(d, o.id, dead.id, NemesisBonds.Rel.ALLY) == null) continue;
      o.avenges = killer;
      o.avengeBy = now + OATH;
      Nemesis.note(o, Beat.LOST_KIN, now, killer, dead.name, 0);
      if (c++ == 0) d.log(now, Chron.AVENGER_SWORN, o.faction, o.name, pname, o.rank);
    }
    d.setDirty();
    return c;
  }

  /** The name of the newest person this Nemesis lost to somebody (what a vengeance line is about), or empty. */
  static String lost(Rec n) {
    String out = "";
    for (var b : n.hist) if (b.kind == Beat.LOST_KIN && !b.a.isEmpty()) out = b.a;
    return out;
  }

  /** Whether a Nemesis has sworn to find this player and the oath is in force. */
  static boolean avenges(Rec n, UUID player, long now) {
    return n.avenges != null && n.avenges.equals(player) && now < n.avengeBy && n.state == State.ALIVE;
  }

  // ------------------------------------------------------------------ the dead who walk

  static void init() {
    NeoForge.EVENT_BUS.addListener(ServerTickEvent.Post.class, Perf.w("NemesisFate.haunt", e -> {
      if (e.getServer().getTickCount() % 1200 == 577 && Nemesis.enabled()) haunt(e.getServer());
    }));
  }

  /** A ghost whose grave a player stands beside at night says what it has to say, once a night, and the air goes cold. */
  static int haunt(MinecraftServer s) {
    var d = Nemesis.data(s);
    int told = 0;
    for (var g : d.byId.values()) {
      if (!g.ghost || g.graveDim < 0) continue;
      var grave = BlockPos.of(g.grave);
      for (var p : s.getPlayerList().getPlayers()) {
        var l = (ServerLevel) p.level();
        if (!p.isAlive() || p.isSpectator() || l.isBrightOutside() || WorldBrain.get(s).dim(l.dimension().identifier()) != g.graveDim || p.blockPosition().distSqr(grave) > 14 * 14) continue;
        long night = l.getGameTime() / 24000L;
        if (p.getPersistentData().getLongOr("noctisGhost" + (g.seed & 0xff), -1) == night) continue;
        p.getPersistentData().putLong("noctisGhost" + (g.seed & 0xff), night);
        l.sendParticles(ParticleTypes.SOUL, grave.getX() + .5, grave.getY() + 1.2, grave.getZ() + .5, 18, .4, .8, .4, .02);
        var line = NemesisLines.say(g, "ghost", NemesisLines.Ctx.of(g, p.getPlainTextName()), p.getUUID(), new Random(night ^ g.seed));
        if (line != null) Noctis.say(p, T.tr("§8%s: %s", g.name, line));
        Nemesis.know(g, p.getUUID(), 1);
        if (g.hist.isEmpty() || g.hist.getLast().kind != Beat.GHOSTED) Nemesis.note(g, Beat.GHOSTED, Nemesis.clock(d, l.getGameTime()), p.getUUID(), p.getPlainTextName(), 0);
        told++;
      }
    }
    return told;
  }
}
