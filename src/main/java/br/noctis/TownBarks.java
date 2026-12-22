package br.noctis;

import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.UUID;
import net.minecraft.network.chat.Component;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.phys.AABB;

/**
 * What the townsfolk say (docs/POPULATION.md): a line in passing, now and then, and one when spoken to. The line follows what is
 * happening to their town and what they think of the listener: alarm and siege first, then ruin and hunger, war, the listener's
 * standing and shape, the hour, and last the small talk of the work.
 */
final class TownBarks {
  private TownBarks() {}

  /** At least this long between two lines said in passing to the same player. */
  static final long QUIET = 900;
  private static final Map<UUID, Long> LAST = new HashMap<>();

  enum Mood {
    ALARM, BESIEGED, BURNED, HUNGRY, OCCUPIED, WAR, BEAST, HATED, COLD, HONOURED, NIGHT, DAY
  }

  private static String[] l(String... lines) {
    return lines;
  }

  private static final Map<Mood, String[]> LINES = Map.ofEntries(
      Map.entry(Mood.ALARM, l(T.n("Get inside! Bar the door behind you!"), T.n("The alarm! Where are the guards?"), T.n("Not now. Run."))),
      Map.entry(Mood.BESIEGED, l(T.n("They are camped outside the walls. Nobody comes or goes."), T.n("If the gate falls, we fall with it."), T.n("Count the bread. It has to last the siege."))),
      Map.entry(Mood.BURNED, l(T.n("We are still sweeping up the ash."), T.n("Not all of us saw the end of that raid."), T.n("We will build it again. What else is there to do?"))),
      Map.entry(Mood.HUNGRY, l(T.n("The stores are nearly bare."), T.n("No caravan in days. Somebody is cutting the road."), T.n("I would trade my best boots for a loaf."))),
      Map.entry(Mood.OCCUPIED, l(T.n("New masters. Same taxes, worse manners."), T.n("Keep your voice down. They listen."), T.n("This was ours, not long ago."))),
      Map.entry(Mood.WAR, l(T.n("My cousin marched with the last column. No word yet."), T.n("War is good for smiths and nobody else."), T.n("They say the enemy is nearer than the captains admit."))),
      Map.entry(Mood.BEAST, l(T.n("Keep that shape away from the children's quarter."), T.n("By all that is left... what are you?"), T.n("Put your skin back on, or take it elsewhere."))),
      Map.entry(Mood.HATED, l(T.n("We know what you did."), T.n("You are not welcome here."), T.n("The guards have your description."))),
      Map.entry(Mood.COLD, l(T.n("Stranger. Mind your hands."), T.n("I have nothing for you."), T.n("Move along."))),
      Map.entry(Mood.HONOURED, l(T.n("Good to see you again, friend of the house."), T.n("They speak well of you at the tavern."), T.n("If you need anything, ask at the counters. Tell them I sent you."))),
      Map.entry(Mood.NIGHT, l(T.n("Late to be out."), T.n("The lamps are lit. Stay near them."), T.n("One more and then home."))),
      Map.entry(Mood.DAY, l(T.n("Fair enough weather for work."), T.n("The market is busy today."), T.n("Mind the cart."))));

  /** By pact: what the hour means to each people. */
  private static final String[][] PACT = {
    {T.n("The sun is a rumour I prefer not to check."), T.n("The court keeps late hours, and so do we."), T.n("Draw the shutters before dawn.")},
    {T.n("The moon is filling. You can feel it in the teeth."), T.n("The pack eats first, the rest of us after."), T.n("Good hunting, traveller.")},
    {T.n("Salt on the sill, silver by the bed."), T.n("The bell rings and we answer."), T.n("Light keep you.")},
  };

  private static final Map<TownLook.Job, String[]> WORK = Map.ofEntries(
      Map.entry(TownLook.Job.LABOURER, l(T.n("Stone does not carry itself."), T.n("My back will remember this wall."))),
      Map.entry(TownLook.Job.PORTER, l(T.n("Make way, heavy load!"), T.n("Three more trips and I am done."))),
      Map.entry(TownLook.Job.FARMHAND, l(T.n("The soil is sour this year."), T.n("Weeds do not fear anything."))),
      Map.entry(TownLook.Job.ARTISAN, l(T.n("A good hinge lasts longer than the house."), T.n("Who borrowed my chisel?"))),
      Map.entry(TownLook.Job.MINER, l(T.n("The deep seams ring like bells."), T.n("Dust gets into everything."))),
      Map.entry(TownLook.Job.CARRIER, l(T.n("Water for the pots, water for the forge."), T.n("The well is the only honest thing here."))),
      Map.entry(TownLook.Job.SWEEPER, l(T.n("Boots. Always boots on my clean stones."), T.n("You would not believe what people drop."))),
      Map.entry(TownLook.Job.REVELLER, l(T.n("Sit! The first cup is the cheapest."), T.n("I heard it from a man who heard it from a caravan."))),
      Map.entry(TownLook.Job.CLERK, l(T.n("Everything is written down somewhere."), T.n("The accounts do not balance, again."))),
      Map.entry(TownLook.Job.LAMPLIGHTER, l(T.n("A dark lamp is an invitation."), T.n("I have lit every post twice tonight."))),
      Map.entry(TownLook.Job.FORAGER, l(T.n("Good roots near the old stones, if you dare."), T.n("Never pick what grows on a grave. Mostly."))),
      Map.entry(TownLook.Job.TRAVELLER, l(T.n("The roads are worse than last season."), T.n("I am only passing through."))));

  /** Every line, for the translation check. */
  static List<String> all() {
    var out = new ArrayList<String>();
    for (var a : LINES.values()) java.util.Collections.addAll(out, a);
    for (var a : PACT) java.util.Collections.addAll(out, a);
    for (var a : WORK.values()) java.util.Collections.addAll(out, a);
    return out;
  }

  static Mood mood(ServerPlayer p, TownFolk f) {
    var l = (ServerLevel) f.level();
    var s = f.settlement == null ? null : WorldBrain.get(l).settlements.get(f.settlement);
    if (s != null) {
      if (s.state() == WorldBrain.SState.BESIEGED) return Mood.BESIEGED;
      if (NpcBrain.hearing(s, f.getX(), f.getZ(), l.getGameTime(), false) >= 2) return Mood.ALARM;
      if (s.state() == WorldBrain.SState.BURNING) return Mood.BURNED;
    }
    int tier = Denizens.tier(p, f.faction());
    if (NpcBrain.inForm(p) && NpcBrain.formReaction(f.bloc(), Noctis.get(p, "path")) > 0) return Mood.BEAST;
    if (tier < 0) return Mood.HATED;
    if (s != null) {
      if (s.state() == WorldBrain.SState.STARVING) return Mood.HUNGRY;
      if (s.state() == WorldBrain.SState.OCCUPIED) return Mood.OCCUPIED;
      for (var w : Realm.book(l).wars) if (w.has(s.faction)) return Mood.WAR;
    }
    if (tier >= 3) return Mood.HONOURED;
    if (Noctis.get(p, "path") != 0 && Denizens.FACTIONS[f.faction()].clan() != Noctis.get(p, "path")) return Mood.COLD;
    return NpcBrain.night(l) ? Mood.NIGHT : Mood.DAY;
  }

  /** One line for this listener. Trouble and feelings are always said; on a quiet day the talk is of the work and the pact. */
  static Component line(ServerPlayer p, TownFolk f, java.util.Random r) {
    var mood = mood(p, f);
    String[] pool = LINES.get(mood);
    if (mood == Mood.DAY || mood == Mood.NIGHT) {
      int pick = r.nextInt(3);
      if (pick == 0) pool = WORK.get(f.job());
      else if (pick == 1) pool = PACT[f.bloc()];
    }
    return T.tr(pool[r.nextInt(pool.length)]);
  }

  static void speak(ServerPlayer p, TownFolk f) {
    var f0 = Denizens.FACTIONS[f.faction()];
    Noctis.say(p, T.k("noctis.ui.folk_says", "%s §7• %s", T.col(f0.color(), f.getName()), line(p, f, new java.util.Random())));
  }

  /** Somebody near a player may say something in passing, above the hot bar. Rare on purpose. */
  static void ambient(ServerPlayer p, long now) {
    if (p.isSpectator() || now - LAST.getOrDefault(p.getUUID(), -QUIET) < QUIET) return;
    var near = p.level().getEntitiesOfClass(TownFolk.class, new AABB(p.blockPosition()).inflate(6, 3, 6), f -> f.isAlive() && !f.dormant() && f.hasLineOfSight(p));
    if (near.isEmpty() || p.getRandom().nextInt(3) != 0) return;
    var f = near.get(p.getRandom().nextInt(near.size()));
    LAST.put(p.getUUID(), now);
    var f0 = Denizens.FACTIONS[f.faction()];
    p.sendOverlayMessage(T.k("noctis.ui.folk_says", "%s §7• %s", T.col(f0.color(), f.getName()), line(p, f, new java.util.Random())));
  }
}
