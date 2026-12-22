package br.noctis;

import br.noctis.NemesisData.Mem;
import br.noctis.NemesisData.Rec;
import java.util.ArrayList;
import java.util.List;
import java.util.Random;
import java.util.UUID;
import net.minecraft.core.BlockPos;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.server.level.ServerPlayer;

/**
 * How a Nemesis comes into the player's life (docs/NEMESIS.md section 11.3). The director of {@link NemesisBody} used to pick who comes;
 * this picks how: twelve kinds of meeting, chosen from the state between the two (what it remembers, what it knows, what the player
 * keeps, where they are and what the hour is), with a cooldown for each kind and never the same kind twice in a row. The choice is a
 * pure function (the tests call it with fixed dice); the player's history of kinds and the places they keep to are the only things
 * kept, in the player's own data.
 */
final class NemesisEncounters {
  private NemesisEncounters() {}

  enum Kind {
    PARLEY(0, T.n("Parley")),
    DUEL(3, T.n("Duel")),
    AMBUSH(2, T.n("Ambush")),
    HOSTAGE(5, T.n("Hostage")),
    TRAP(3, T.n("Trap")),
    TRUCE_DUEL(3, T.n("Duel under truce")),
    EXECUTION(4, T.n("Execution")),
    INTERROGATION(2, T.n("Interrogation")),
    BLACKMAIL(6, T.n("Blackmail")),
    CHASE(1, T.n("Chase")),
    BETRAYAL(8, T.n("Betrayal")),
    REMATCH(2, T.n("Rematch")),
    /** A price on the player's head, a pact a zealot hunts, a trophy a collector wants: it comes for them and says so. */
    BOUNTY(5, T.n("Bounty hunter")),
    /** Somebody who loved a person the player killed has sworn to find them (NemesisFate#sworn). */
    VENGEANCE(7, T.n("Vengeance"));
    /** Days before the same kind may come again for the same player. */
    final int cooldown;
    final String label;

    Kind(int cooldown, String label) {
      this.cooldown = cooldown;
      this.label = label;
    }
  }

  /** What the director knows about the moment. */
  record Ctx(int level, boolean home, boolean truce, boolean night, boolean haunt, boolean pet, int path, int rung, Rec condemned, int frail, boolean tempting) {
    Ctx(int level, boolean home, boolean truce, boolean night, boolean haunt, boolean pet, int path, int rung, Rec condemned) {
      this(level, home, truce, night, haunt, pet, path, rung, condemned, 0, false);
    }
  }

  /** One thing that happened: the kind and the game time. */
  record Past(Kind kind, long time) {}

  static final int HISTORY = 8;

  /** What the Nemesis has on the player that it could sell back: the newest of the memories that are a secret to the player. */
  static boolean dirt(Rec n, UUID player) {
    return NemesisBody.remembers(n, player, Mem.STOLE_FROM, Mem.KILLED_FRIEND, Mem.BROKE_PROMISE, Mem.BETRAYED);
  }

  /** The player's pact has a weakness a Nemesis could use: the sun and silver for a vampire, silver for a wolf. */
  static boolean weakness(Rec n, UUID player, int path) {
    return (path == 1 || path == 2) && n.knowledge(player) >= 2;
  }

  /**
   * The weight of each kind for this Nemesis and this moment (0: it cannot come). Truces forbid the kinds that break one; a kind is
   * barred for its cooldown and is never the same as the last.
   */
  static int[] weights(Rec n, UUID player, Ctx c, List<Past> past, long now) {
    var w = new int[Kind.values().length];
    int bloc = n.bloc();
    Mem last = null;
    long lastAt = 0;
    for (var m : n.memory) if (player.equals(m.player)) {
      last = m.kind;
      lastAt = m.time;
    }
    boolean unfinished = last == Mem.KILLED_YOU || last == Mem.YOU_FLED || last == Mem.SPARED;
    boolean badBlood = NemesisBody.remembers(n, player, Mem.KILLED_YOU, Mem.YOU_FLED, Mem.HUMILIATED, Mem.YOU_KILLED_KIN);
    w[Kind.PARLEY.ordinal()] = 40;
    if (unfinished && now - lastAt >= Nemesis.DAY) w[Kind.REMATCH.ordinal()] = last == Mem.KILLED_YOU ? 50 : 30;
    if (n.rank >= 2 && !c.home && !c.truce) w[Kind.DUEL.ordinal()] = (bloc == 0 ? 8 : 14) + (NemesisBody.remembers(n, player, Mem.HONOURED, Mem.DECLINED) ? 16 : 0);
    if (n.rank >= 2 && !c.home && c.truce) w[Kind.TRUCE_DUEL.ordinal()] = 24;
    if (!c.home && !c.truce && c.haunt && n.rank >= 2 && n.knowledge(player) >= 2 && (c.night || bloc == 2)) w[Kind.AMBUSH.ordinal()] = 26;
    if (!c.truce && c.pet && n.rank >= 3 && badBlood) w[Kind.HOSTAGE.ordinal()] = 18;
    if (!c.home && !c.truce && n.rank >= 3 && weakness(n, player, c.path)) w[Kind.TRAP.ordinal()] = 22;
    if (!c.home && c.condemned != null && n.rank >= 3) w[Kind.EXECUTION.ordinal()] = 14;
    if (!c.home && (c.rung >= 2 || NemesisBody.remembers(n, player, Mem.STOLE_FROM, Mem.KILLED_FRIEND))) w[Kind.INTERROGATION.ordinal()] = bloc == 2 ? 32 : 16;
    if (n.rank >= 3 && !c.truce && dirt(n, player)) w[Kind.BLACKMAIL.ordinal()] = bloc == 0 ? 27 : 18;
    if (n.rank >= 3 && !c.home && n.plot != null && (c.level >= 25 || NemesisBody.remembers(n, player, Mem.FAVOUR, Mem.HONOURED) || n.knowledge(player) >= 2)) w[Kind.BETRAYAL.ordinal()] = 16;
    var type = NemesisArc.of(n);
    // caught at a weakness: a Nemesis that knows the player comes when they are hurt, hungry or bare, but never a duellist, and never at a low level
    if (c.frail >= 2 && c.level >= 10 && !c.home && !c.truce && n.rank >= 2 && n.knowledge(player) >= 2 && type != NemesisArc.Type.DUELIST) w[Kind.AMBUSH.ordinal()] += (type == NemesisArc.Type.TACTICIAN ? 30 : 16) * (c.frail - 1);
    if (c.frail >= 2 && c.level >= 10 && !c.home && !c.truce && n.rank >= 2 && type == NemesisArc.Type.DUELIST && n.knowledge(player) >= 2) w[Kind.DUEL.ordinal()] += 12;
    // a price on the head, a pact hunted, a trophy wanted
    boolean zeal = NemesisArc.hunts(n, c.path) && n.knowledge(player) >= 1;
    boolean greed = type == NemesisArc.Type.COLLECTOR && c.tempting && n.knowledge(player) >= 1;
    if (!c.home && !c.truce && n.rank >= 2 && (n.bounty > 0 && badBlood || zeal || greed)) w[Kind.BOUNTY.ordinal()] = Math.min(34, 10 + n.bounty / 20 + (zeal ? 12 : 0) + (greed ? 10 : 0));
    if (!c.home && !c.truce && n.rank >= 2 && NemesisFate.avenges(n, player, now)) w[Kind.VENGEANCE.ordinal()] = 46;
    if (NemesisFate.traitor(n, player)) w[Kind.AMBUSH.ordinal()] = 70;
    // cooldowns and the rule of no repeat
    for (var p : past) if (now - p.time < p.kind.cooldown * Nemesis.DAY) w[p.kind.ordinal()] = 0;
    if (!past.isEmpty()) {
      var latest = past.getLast().kind;
      w[latest.ordinal()] = latest == Kind.PARLEY ? w[latest.ordinal()] / 3 : 0;
    }
    w[Kind.CHASE.ordinal()] = 0;
    return w;
  }

  static Kind pick(Rec n, UUID player, Ctx c, List<Past> past, long now, Random rng) {
    var w = weights(n, player, c, past, now);
    int total = 0;
    for (int x : w) total += x;
    if (total <= 0) return Kind.PARLEY;
    int roll = rng.nextInt(total);
    for (int i = 0; i < w.length; i++) if ((roll -= w[i]) < 0) return Kind.values()[i];
    return Kind.PARLEY;
  }

  /** The member of this Nemesis's clan its clan has condemned: a plotter, a feuding one, the least valued seated captain. Null when there is nobody it would hand over. */
  static Rec condemned(NemesisData d, Rec n) {
    Rec best = null;
    for (var o : d.fac[n.faction]) {
      if (o == n || !o.state.seated() || o.state != NemesisData.State.ALIVE || o.turned != null || o.rank < 2 || o.rank >= Nemesis.MAX_RANK || o.rank > n.rank || o.id.equals(n.kin) || o.id.equals(n.lover)) continue;
      int score = (o.plot != null ? 30 : 0) + (o.feud ? 20 : 0) + (100 - Math.min(100, o.loyalty)) / 5 + (o.id.equals(n.rival) ? 25 : 0);
      if (score >= 20 && (best == null || score > ((best.plot != null ? 30 : 0) + (best.feud ? 20 : 0) + (100 - Math.min(100, best.loyalty)) / 5 + (best.id.equals(n.rival) ? 25 : 0)))) best = o;
    }
    return best;
  }

  // ------------------------------------------------------------------ the player's history

  static List<Past> past(CompoundTag tag) {
    var out = new ArrayList<Past>();
    var s = tag.getStringOr("nemKinds", "");
    if (s.isEmpty()) return out;
    for (var part : s.split(",")) {
      var kv = part.split(":");
      if (kv.length != 2) continue;
      try {
        out.add(new Past(Kind.valueOf(kv[0]), Long.parseLong(kv[1])));
      } catch (IllegalArgumentException ignored) {
      }
    }
    return out;
  }

  static void record(CompoundTag tag, Kind kind, long now) {
    var list = past(tag);
    list.add(new Past(kind, now));
    while (list.size() > HISTORY) list.removeFirst();
    var sb = new StringBuilder();
    for (var p : list) sb.append(sb.isEmpty() ? "" : ",").append(p.kind.name()).append(':').append(p.time);
    tag.putString("nemKinds", sb.toString());
  }

  // ------------------------------------------------------------------ the places a player keeps to

  /** How many samples (one a minute of play) in the same 32-block cell make it a haunt. */
  static final int HAUNT = 8, HAUNTS = 6;

  static long cell(int dim, BlockPos at) {
    return ((long) dim & 0xff) << 56 | ((long) (at.getX() >> 5) & 0xfffffffL) << 28 | ((long) (at.getZ() >> 5) & 0xfffffffL);
  }

  /** One sample of where the player is (called about once a minute for a player who is not in a fight). The six cells they keep to are kept. */
  static void sample(CompoundTag tag, int dim, BlockPos at) {
    var h = tag.getCompoundOrEmpty("nemHaunt");
    var key = Long.toString(cell(dim, at));
    h.putInt(key, Math.min(200, h.getIntOr(key, 0) + 1));
    if (h.keySet().size() > HAUNTS) {
      String low = null;
      for (var k : h.keySet()) if (!k.equals(key) && (low == null || h.getIntOr(k, 0) < h.getIntOr(low, 0))) low = k;
      if (low != null) h.remove(low);
    }
    // forgetting: a cell loses a sample when another is sampled, a little at a time
    if (h.getIntOr(key, 0) % 16 == 0)
      for (var k : new ArrayList<>(h.keySet())) if (!k.equals(key)) h.putInt(k, Math.max(0, h.getIntOr(k, 0) - 1));
    tag.put("nemHaunt", h);
  }

  static boolean haunted(CompoundTag tag, int dim, BlockPos at) {
    return tag.getCompoundOrEmpty("nemHaunt").getIntOr(Long.toString(cell(dim, at)), 0) >= HAUNT;
  }

  /** A tamed animal of the player's within reach of the Nemesis's grip: the one a hostage may be. */
  static net.minecraft.world.entity.TamableAnimal pet(ServerPlayer p) {
    var box = p.getBoundingBox().inflate(48);
    for (var t : p.level().getEntitiesOfClass(net.minecraft.world.entity.TamableAnimal.class, box, x -> x.isAlive() && x.isTame() && x.getOwner() == p)) return t;
    return null;
  }
}
