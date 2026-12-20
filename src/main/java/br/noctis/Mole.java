package br.noctis;

import br.noctis.NemesisData.Chron;
import br.noctis.NemesisData.Rec;
import br.noctis.NemesisData.State;
import java.util.UUID;
import net.minecraft.network.chat.Component;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerPlayer;

/**
 * The Mole (docs/LORE.md section 8.2, docs/PLAN_NEMESIS_CORE.md Phase 2): a Nemesis turned by a player (NemesisVerbs.TURN) who climbs the
 * chart for them. Three numbers and three deeds make it a game and not a flag.
 *
 * <p><b>Loyalty</b> (0 to 100) starts at 60, falls every day (more the higher the rank, because the powerful owe less), falls when the
 * player is violent to the Mole's clan, and rises with supplies. At 50 or more the Mole has the player's <b>patronage</b>: forty points of
 * power in the contest for the seat above it (Nemesis#claim). Under 20 it sells its master.
 * <b>Suspicion</b> (0 to 100) is how closely the clan watches it. It rises with every deed done for the Mole and falls slowly. The daily
 * chance of being found out is a function of rank (3 percent at the bottom to 11 at the top) plus a share of the suspicion.
 *
 * <p>The deeds: <b>supply</b> (silver for experience and loyalty, once a day), <b>frame</b> (a forged proof that drives out the one seat
 * above the Mole), and, for a Mole that is Prince, the two <b>Orders</b>: stand down (the clan raids its patron no more) and open the Seat
 * (the Court is sent home, so that the Elder sleeps alone: Seat#sleep). Everything here changes the record; the server wiring is
 * in NemesisVerbs (daily), NemesisNet (the Clans screen) and Seat (the heist).
 */
final class Mole {
  private Mole() {}

  static final int START = 60, PATRONAGE = 40, STRONG = 50, SELLS = 20;
  static final int STAND = 1, OPEN = 2;
  static final int SUPPLY_SILVER = 8, SUPPLY_LOYALTY = 15, SUPPLY_XP = 60, FRAME_SILVER = 12;
  static final int SUPPLY_SUSPICION = 3, FRAME_SUSPICION = 15, ORDER_SUSPICION = 10, SHAKEN_SUSPICION = 5;
  /** The daily chance that a Mole of each rank is found out, before suspicion. */
  static final double[] FOUND = {0, .03, .03, .03, .05, .08, .11};
  /** What suspicion adds to it at 100. */
  static final double SUSPICION_SHARE = .06;
  static final String SILVER = "noctis:silver_ingot";

  enum Day {
    KEPT,
    FOUND,
    SOLD
  }

  static boolean is(Rec n) {
    return n.turned != null && n.state != State.DEAD;
  }

  /** Forty points of power for a Mole whose loyalty holds. */
  static int bonus(Rec n) {
    return is(n) && n.loyalty >= STRONG ? PATRONAGE : 0;
  }

  static double chance(Rec n) {
    return FOUND[Math.clamp(n.rank, 1, 6)] + SUSPICION_SHARE * n.suspicion / 100.0;
  }

  /** A Nemesis has just been turned. */
  static void begin(Rec n) {
    n.loyalty = START;
    n.suspicion = 0;
    n.orders = n.rank << 8;
    n.gifted = 0;
  }

  /** The player no longer holds it (found out, dismissed, executed): nothing is left of the arrangement. */
  static void end(Rec n) {
    n.loyalty = 0;
    n.suspicion = 0;
    n.orders = 0;
  }

  static boolean order(Rec n, int bit) {
    return (n.orders & bit) != 0;
  }

  /** The rank the player was last told about, which is how the daily note knows that the Mole has climbed. */
  static int announced(Rec n) {
    return (n.orders >> 8) & 7;
  }

  static void announce(Rec n) {
    n.orders = (n.orders & 0xff) | (n.rank << 8);
  }

  /** A deed of the player against the Mole's clan: its Moles lose loyalty and are watched a little more. */
  static void shaken(NemesisData d, int faction, UUID player, int by) {
    for (var o : d.fac[faction])
      if (is(o) && player.equals(o.turned)) {
        o.loyalty = Math.max(0, o.loyalty - by);
        o.suspicion = Math.min(100, o.suspicion + SHAKEN_SUSPICION);
      }
  }

  /**
   * One day of a Mole: the loyalty drifts down (one point, plus one for each three ranks), the suspicion down by three, and then the clan
   * either finds it out or does not. A Mole under 20 loyalty does not wait to be found out; it sells.
   */
  static Day day(NemesisData d, Rec n, long now, java.util.Random rng) {
    n.loyalty = Math.max(0, n.loyalty - (1 + n.rank / 3));
    n.suspicion = Math.max(0, n.suspicion - 3);
    if (n.state == State.EXILED) return Day.KEPT;
    if (n.loyalty < SELLS) return Day.SOLD;
    return rng.nextDouble() < chance(n) ? Day.FOUND : Day.KEPT;
  }

  // ------------------------------------------------------------------ the deeds

  /** Eight silver and a night's work: the Mole is fed and trained, once a day. Returns why not, or null when it was done. */
  static Component supply(ServerPlayer p, Rec n, long now) {
    if (!p.getUUID().equals(n.turned) || !is(n)) return T.tr("They are not yours.");
    if (n.gifted != 0 && now - n.gifted < Nemesis.DAY) return T.tr("They have been supplied today. Come back tomorrow.");
    if (!p.isCreative() && Quests.count(p, SILVER) < SUPPLY_SILVER) return T.tr("It takes %s silver ingots.", SUPPLY_SILVER);
    if (!p.isCreative()) Quests.take(p, SILVER, SUPPLY_SILVER);
    n.loyalty = Math.min(100, n.loyalty + SUPPLY_LOYALTY);
    n.suspicion = Math.min(100, n.suspicion + SUPPLY_SUSPICION);
    Nemesis.gain(n, SUPPLY_XP);
    n.gifted = now;
    return null;
  }

  /** The one a forged proof would drive out: the strongest seated Nemesis one rank above the Mole, who is not another Mole of the same player. */
  static Rec above(NemesisData d, Rec n) {
    if (n.rank >= Nemesis.MAX_RANK) return null;
    Rec best = null;
    for (var o : d.fac[n.faction])
      if (o != n && o.rank == n.rank + 1 && o.state.seated() && o.state != State.CAPTIVE && !(n.turned != null && n.turned.equals(o.turned)) && (best == null || Nemesis.power(o) > Nemesis.power(best))) best = o;
    return best;
  }

  /** Why the proof cannot be forged, or null. */
  static Component cannotFrame(NemesisData d, Rec n, UUID player) {
    if (!player.equals(n.turned) || !is(n)) return T.tr("They are not yours.");
    if (n.rank >= Nemesis.MAX_RANK) return T.tr("Nobody stands above the head of a clan.");
    if (n.knowledge(player) < 3) return T.tr("You do not know them well enough to forge a proof that will hold.");
    if (d.seated(n.faction, n.rank + 1) < Nemesis.SEATS[n.rank + 1]) return T.tr("There is a vacant seat above them already.");
    if (above(d, n) == null) return T.tr("Nobody who is free to be framed holds the seat above them.");
    return null;
  }

  /** Forges the proof: whoever holds the seat above the Mole is driven out of the clan. Returns the one framed, or null. */
  static Rec frame(NemesisData d, Rec n, long now) {
    var target = above(d, n);
    if (target == null) return null;
    Nemesis.exile(d, target, now, true);
    target.defect = null;
    n.suspicion = Math.min(100, n.suspicion + FRAME_SUSPICION);
    d.pend |= 1 << n.faction;
    d.setDirty();
    return target;
  }

  /** Why an Order cannot be given, or null. */
  static Component cannotOrder(Rec n, UUID player, int bit) {
    if (!player.equals(n.turned) || !is(n)) return T.tr("They are not yours.");
    if (n.rank < Nemesis.MAX_RANK) return T.tr("Only the head of a clan can give a clan orders.");
    if (n.loyalty < STRONG) return T.tr("Their loyalty is too thin for them to risk an order for you.");
    if (bit == OPEN && Seat.ofFaction(n.faction) == null) return T.tr("The Elder of this clan does not sit behind a door the Prince can open yet.");
    return null;
  }

  /** Switches an Order on or off. Returns whether it is now on. */
  static boolean toggle(Rec n, int bit) {
    boolean on = !order(n, bit);
    n.orders = on ? n.orders | bit : n.orders & ~bit;
    if (on) n.suspicion = Math.min(100, n.suspicion + ORDER_SUSPICION);
    return on;
  }

  /** The clan of this faction has a Prince that is this player's Mole, with the stand down Order given and a loyalty that holds: it does not raid its patron. */
  static boolean puppet(NemesisData d, UUID player, int faction) {
    for (var o : d.fac[faction]) if (o.rank == Nemesis.MAX_RANK && is(o) && player.equals(o.turned) && order(o, STAND) && o.loyalty >= STRONG) return true;
    return false;
  }

  /** The Seat of this faction has been opened for this player: its Prince is their Mole, loyal, and has sent the Court home. */
  static boolean seatOpen(NemesisData d, UUID player, int faction) {
    for (var o : d.fac[faction]) if (o.rank == Nemesis.MAX_RANK && is(o) && player.equals(o.turned) && order(o, OPEN) && o.loyalty >= STRONG) return true;
    return false;
  }

  /** The player's Mole of a faction that is highest in the chart, or null. */
  static Rec of(NemesisData d, UUID player, int faction) {
    Rec best = null;
    for (var o : d.fac[faction]) if (is(o) && player.equals(o.turned) && (best == null || o.rank > best.rank)) best = o;
    return best;
  }

  /**
   * A deed asked for in the Clans screen (NemesisNet.Ask.SUPPLY, FRAME, STAND_DOWN or OPEN_SEAT), checked here and not on the client.
   * Returns why it was refused, or null when it was done.
   */
  static Component deed(ServerPlayer p, Rec n, int action) {
    var l = (net.minecraft.server.level.ServerLevel) p.level();
    var d = Nemesis.data(l.getServer());
    long now = Nemesis.clock(d, l.getGameTime());
    var name = NemesisBody.title(n);
    switch (action) {
      case NemesisNet.Ask.SUPPLY -> {
        var why = supply(p, n, now);
        if (why != null) return why;
        Noctis.say(p, T.tr("§6You leave silver and a map where %s will find them. Loyalty %s, and a little better trained.", name, n.loyalty));
      }
      case NemesisNet.Ask.FRAME -> {
        var why = cannotFrame(d, n, p.getUUID());
        if (why != null) return why;
        if (!p.isCreative() && Quests.count(p, SILVER) < FRAME_SILVER) return T.tr("It takes %s silver ingots.", FRAME_SILVER);
        Quests.take(p, SILVER, FRAME_SILVER);
        var target = frame(d, n, now);
        if (target == null) return T.tr("Nobody who is free to be framed holds the seat above them.");
        Noctis.say(p, T.tr("§6A forged letter reaches the right hands. %s is condemned and flees the clan. The seat is open, and %s is ready for it.", Nemesis.plain(target), name));
      }
      case NemesisNet.Ask.STAND_DOWN, NemesisNet.Ask.OPEN_SEAT -> {
        int bit = action == NemesisNet.Ask.STAND_DOWN ? STAND : OPEN;
        var why = cannotOrder(n, p.getUUID(), bit);
        if (why != null) return why;
        boolean on = toggle(n, bit);
        if (bit == STAND) Noctis.say(p, on ? T.tr("§6%s has stood the clan down. It will not raid you while their word holds.", name) : T.tr("§7%s lets the clan go back to its work.", name));
        else Noctis.say(p, on ? T.tr("§6%s has sent the Court home. The Seat of the House is open to you, and her Elder sleeps alone.", name) : T.tr("§7%s calls the Court back to the Seat.", name));
      }
      default -> {
        return null;
      }
    }
    d.setDirty();
    return null;
  }

  // ------------------------------------------------------------------ the fall

  /**
   * A Mole has been found out, or has sold its master. The chart says so, the clan holds a grudge, and, when the Elder of the House is
   * awake and the Mole was high enough to matter, she sends her night hunt for three nights (Seat#hunt).
   */
  static void exposed(MinecraftServer s, NemesisData d, ServerPlayer p, Rec n, boolean sold, long now) {
    d.log(now, Chron.MOLE_FOUND, n.faction, n.name, sold ? "sold" : "", n.rank);
    WorldBrain.get(s).shiftGrudge(p.getUUID(), p.getPlainTextName(), n.faction, 12, p.level().getGameTime());
    var elder = Seat.ofFaction(n.faction);
    if (elder != null && d.elder[n.faction] == Seat.ALIVE && n.rank >= 4 && Noctis.get(p, "path") == elder.pact()) Seat.hunted(p, elder, 3);
    d.setDirty();
  }

  /** The line of the Clans screen that says where the climb stands. */
  static Component climb(NemesisData d, Rec n) {
    if (n.rank >= Nemesis.MAX_RANK) return T.tr("They hold the head of the clan.");
    int up = n.rank + 1;
    boolean vacant = d.seated(n.faction, up) < Nemesis.SEATS[up];
    int need = Math.max(0, Nemesis.XP[up] - n.xp);
    if (vacant && need == 0) return T.tr("A seat above them stands empty, and they are ready for it.");
    if (vacant) return T.tr("A seat above them stands empty. They need %s more experience to take it.", need);
    if (need == 0) return T.tr("Every seat above them is held. They are ready when one falls.");
    return T.tr("Every seat above them is held, and they need %s more experience besides.", need);
  }

  /** How closely the clan watches, in words. */
  static Component watched(int suspicion) {
    return suspicion < 20 ? T.tr("Unwatched") : suspicion < 50 ? T.tr("Noticed") : suspicion < 75 ? T.tr("Watched") : T.tr("Hunted");
  }
}
