package br.noctis;

import br.noctis.Dialogue.Act;
import br.noctis.Dialogue.Page;
import br.noctis.Dialogue.Session;
import br.noctis.DialogueNet.Opt;
import br.noctis.DialogueScripts.Script;
import br.noctis.NemesisData.Mem;
import br.noctis.NemesisData.Rec;
import br.noctis.NemesisData.State;
import br.noctis.QuestData.Weight;
import java.util.ArrayList;
import java.util.Comparator;
import java.util.List;
import java.util.Map;
import net.minecraft.core.BlockPos;
import net.minecraft.core.particles.DustParticleOptions;
import net.minecraft.network.chat.Component;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.damagesource.DamageSource;
import net.minecraft.world.entity.Mob;

/**
 * The Seat of an Elder (docs/PLAN_NEMESIS_CORE.md, Phase 1: Maren of Vesper). An Elder woken in her own house is not a boss summoned at
 * an altar. She either receives the visitor, if the visitor has earned it, or defends her house with a Court taken from the Nemesis
 * chart and a ward that halves every blow while a Court body stands. A Seat boss is flagged {@code noctisSeat}; a boss from a rite, a
 * night hunt or a raid carries no flag, is a Field kill, and never gives a Tessera.
 */
final class Seat {
  private Seat() {}

  /** Maren: the Dread kind, the bloodline line and the Nemesis faction of House Vesper. */
  static final int KIND = 1, LINE = 0, FACTION = 0;
  static final String SEAT = "noctisSeat", WAIT = "noctisWait", COURT = "noctisCourt";
  static final String SIEGE = "noctis_seat_siege", ASLEEP = "noctisAsleep", ALARM = "noctisAlarm";
  /** The ninety seconds between the lifted Tessera and the waking Elder. */
  static final int ALARM_TICKS = 1800;
  /** Player data: nights left of the Robbed Elder's hunt, and the time the next one may begin. */
  static final String HUNT = "seatHunt", HUNT_NEXT = "seatHuntNext";
  static final int HUNT_NIGHTS = 7;
  static final int SIEGE_PATIENCE = 600;
  static final int COURT_MAX = 3, STANDING_RECEIVES = 25, KIN_LIMIT = 2;
  /** Elder states in the chart (NemesisData#elder). */
  static final int ALIVE = 0, DEAD = 1, ROBBED = 2, KIN = 3, SPENT = 4, ABDICATED = 5;
  /** Days from a gift to the abdication, and the power an heir counts in the contest for the Prince's seat. */
  static final int ABDICATE_DAYS = 7, HEIR_BONUS = 25;

  static boolean is(Dread.Boss b) {
    return b.getPersistentData().getIntOr(SEAT, 0) == 1;
  }

  static boolean asleep(Dread.Boss b) {
    return b.getPersistentData().getIntOr(ASLEEP, 0) == 1;
  }

  static boolean waiting(Dread.Boss b) {
    return b.getPersistentData().getIntOr(WAIT, 0) == 1;
  }

  /** Who the manor stirs for: a vampire of Blood Level 18 or more who does not hold the Tessera yet. */
  static boolean mayWake(ServerPlayer p) {
    return Noctis.get(p, "path") == 1 && Web.level(p) >= Noctis.ELDERS && Compact.how(p, LINE) == Compact.NONE;
  }

  /** Why the manor is silent for this visitor, or null when it is not. */
  static Component silence(ServerPlayer p) {
    if (Noctis.get(p, "path") != 1) return T.tr("§7Vesper Manor is quiet. This house is for those of the blood.");
    if (Web.level(p) < Noctis.ELDERS) return T.tr("§7Vesper Manor is quiet. The Countess receives no one below Blood Level %s.", Noctis.ELDERS);
    if (Compact.how(p, LINE) != Compact.NONE) return T.tr("§7Vesper Manor is quiet. You hold what the Countess had to give.");
    return null;
  }

  // ------------------------------------------------------------------ chart

  /** How many of the House's Nemeses remember this player for the death of their kin. */
  static int kin(NemesisData d, ServerPlayer p) {
    int n = 0;
    for (var r : d.fac[FACTION]) for (var m : r.memory) if (m.kind == Mem.YOU_KILLED_KIN && p.getUUID().equals(m.player)) n++;
    return n;
  }

  /** She receives a visitor the House holds in some regard and who has not made a habit of killing it. */
  static boolean receives(NemesisData d, ServerPlayer p) {
    return OathStanding.standing(p, LINE) >= STANDING_RECEIVES && kin(d, p) <= KIN_LIMIT;
  }

  /**
   * The Court: rank 5 first, then rank 4, then the Prince, by power, at most three. Only those who could stand in a hall: not wounded,
   * hiding, captive, exiled or dead, and not turned by a player.
   */
  static List<Rec> pickCourt(NemesisData d, int faction) {
    var out = new ArrayList<Rec>();
    for (int rank : new int[] {5, 4, 6}) {
      var tier = new ArrayList<Rec>();
      for (var r : d.fac[faction]) if (r.rank == rank && r.state == State.ALIVE && r.turned == null && r.captor == null) tier.add(r);
      tier.sort(Comparator.comparingDouble((Rec r) -> Nemesis.power(r)).reversed());
      for (var r : tier) if (out.size() < COURT_MAX) out.add(r);
    }
    return out;
  }

  /** Is a Court body of this Elder still standing? While one is, every blow is halved. */
  static boolean warded(Dread.Boss b) {
    if (!is(b) || !(b.level() instanceof ServerLevel l)) return false;
    var id = b.getUUID().toString();
    return !l.getEntitiesOfClass(Mob.class, b.getBoundingBox().inflate(48), m -> m.isAlive() && id.equals(m.getPersistentData().getStringOr(COURT, ""))).isEmpty();
  }

  static int courtLeft(Dread.Boss b) {
    if (!(b.level() instanceof ServerLevel l)) return 0;
    var id = b.getUUID().toString();
    return l.getEntitiesOfClass(Mob.class, b.getBoundingBox().inflate(48), m -> m.isAlive() && id.equals(m.getPersistentData().getStringOr(COURT, ""))).size();
  }

  // ------------------------------------------------------------------ arrival and the fight

  /** A Seat boss has just been made by the lair or by a command. She waits: no attack, no blow, no bar, until she is spoken to or drawn on. */
  static void arrive(ServerLevel l, Dread.Boss b, ServerPlayer visitor) {
    var d = Nemesis.data(l.getServer());
    // a Prince who is the visitor's own Mole has sent the Court home: the Countess is alone, and asleep
    if (d.elder[FACTION] == ALIVE && Mole.seatOpen(d, visitor.getUUID(), FACTION)) sleep(b, visitor);
    else arrive(l, b, visitor, receives(d, visitor));
  }

  /** The Seat opened by a Mole: the Elder sleeps in her chair and the Tessera is in her open hand. */
  static void sleep(Dread.Boss b, ServerPlayer visitor) {
    var tag = b.getPersistentData();
    tag.putInt(SEAT, 1);
    tag.putInt(WAIT, 1);
    tag.putInt(ASLEEP, 1);
    b.setInvulnerable(true);
    b.setTarget(null);
    b.bar().setVisible(false);
    Noctis.say(visitor, T.tr("§dThe Court has been sent home. Countess Maren sleeps in her chair with a glass tile in her open hand. Use her to lift it."));
  }

  /** As above, with the mode decided by the caller: the lair decides by standing, the operator's command by what it was asked. */
  static void arrive(ServerLevel l, Dread.Boss b, ServerPlayer visitor, boolean receiving) {
    var tag = b.getPersistentData();
    tag.putInt(SEAT, 1);
    tag.putInt(WAIT, 1);
    b.setInvulnerable(true);
    b.setTarget(null);
    b.bar().setVisible(false);
    if (receiving) {
      Noctis.say(visitor, T.tr("§6Countess Maren is expecting you. Use her to speak."));
      return;
    }
    Noctis.say(visitor, T.tr("§cCountess Maren knows your face. Her House is awake."));
    tag.putInt(SIEGE, b.tickCount + SIEGE_PATIENCE);
  }

  /**
   * While an enemy waits at the door of a siege: she speaks when the player is close enough for the screen to hold (the lair wakes at
   * 14 blocks, the conversation reaches 8), tries again when something else held the screen (a Nemesis speaking first, for one),
   * and draws when the patience runs out so that a player who walked away does not leave her standing for ever.
   */
  static void siegeTick(Dread.Boss b, ServerLevel l) {
    if (alarm(b, l)) return;
    int until = b.getPersistentData().getIntOr(SIEGE, 0);
    if (until == 0) return;
    if (b.tickCount >= until) {
      begin(b);
      return;
    }
    if (b.tickCount % 10 != 0 || Dialogue.SESSIONS.values().stream().anyMatch(s -> b.getUUID().equals(s.boss))) return;
    var near = l.getNearestPlayer(b, Dialogue.REACH - 2);
    if (near instanceof ServerPlayer sp && !sp.isCreative() && !sp.isSpectator()) talk(sp, b, "maren_pre");
  }

  /** The ninety seconds after the heist: a bell under the manor, and then she wakes. Returns true while it runs. */
  static boolean alarm(Dread.Boss b, ServerLevel l) {
    int at = b.getPersistentData().getIntOr(ALARM, 0);
    if (at == 0) return false;
    if (b.tickCount < at) {
      if (b.tickCount % 80 == 0) l.playSound(null, b.blockPosition(), net.minecraft.sounds.SoundEvents.BELL_BLOCK, net.minecraft.sounds.SoundSource.HOSTILE, 2.5f, .6f);
      if (b.tickCount % 20 == 0) l.sendParticles(new DustParticleOptions(0xd0283c, 1.2f), b.getX(), b.getY() + 1.4, b.getZ(), 10, 1.2, .8, 1.2, 0);
      return true;
    }
    var tag = b.getPersistentData();
    tag.remove(ALARM);
    tag.putInt(WAIT, 0);
    tag.putInt(ASLEEP, 0);
    b.setInvulnerable(false);
    b.bar().setVisible(true);
    for (var p : l.players()) if (p.distanceToSqr(b) < 4096) Noctis.say(p, T.tr("§cCountess Maren opens her eyes, and her hand is empty."));
    return false;
  }

  /** Operator command: the Countess, at home in front of the player, receiving or defending her House. */
  static Dread.Boss summon(ServerPlayer p, boolean receiving) {
    var l = (ServerLevel) p.level();
    var at = p.blockPosition().relative(p.getDirection(), 4);
    var boss = Dread.spawn(l, at, KIND, null);
    if (boss != null) arrive(l, boss, p, receiving);
    return boss;
  }

  /** The fight begins: the Court comes out of the chart and the ward goes up. Safe to call twice. */
  static void begin(Dread.Boss b) {
    if (!is(b) || !waiting(b) || !(b.level() instanceof ServerLevel l)) return;
    b.getPersistentData().putInt(WAIT, 0);
    b.getPersistentData().remove(SIEGE);
    b.setInvulnerable(false);
    b.bar().setVisible(true);
    var d = Nemesis.data(l.getServer());
    Nemesis.ensureSeeded(d, FACTION, Nemesis.clock(d, l.getGameTime()));
    int i = 0;
    var names = new java.util.ArrayList<String>();
    for (var rec : pickCourt(d, FACTION)) {
      var at = spot(l, b.blockPosition(), i++);
      var body = NemesisBody.find(l.getServer(), rec);
      if (body != null && body.level() == l) body.teleportTo(at.getX() + .5, at.getY(), at.getZ() + .5);
      else body = NemesisBody.spawn(l, rec, at);
      if (body != null) {
        names.add(rec.name);
        body.getPersistentData().putString(COURT, b.getUUID().toString());
        // they are in a fight, not at a parley: no one stops the screen to introduce themselves
        var lv = NemesisBody.live(body);
        lv.parleyed = true;
        lv.engaged = true;
      }
    }
    int n = courtLeft(b);
    for (var p : l.players())
      if (p.distanceToSqr(b) < 4096)
        Noctis.say(p, n == 0 ? T.tr("§cThe House has no one left to stand for her.") : T.tr("§cThe Court of Vesper stands with her: %s. Her ward holds while they live.", String.join(", ", names)));
  }

  /** The nearest standable cell on a ring around the Elder, one ring slot per Court member. */
  static BlockPos spot(ServerLevel l, BlockPos centre, int slot) {
    for (int r = 4; r <= 6; r++)
      for (int k = 0; k < 8; k++) {
        double a = (slot * 2.1 + k * Math.PI / 4);
        var p = centre.offset((int) Math.round(Math.cos(a) * r), 0, (int) Math.round(Math.sin(a) * r));
        if (l.getBlockState(p).isAir() && l.getBlockState(p.above()).isAir() && !l.getBlockState(p.below()).isAir()) return p;
      }
    return centre.above();
  }

  /** Damage the Seat boss takes: half while a Court body stands. */
  static float ward(Dread.Boss b, float damage) {
    if (!warded(b)) return damage;
    if (b.level() instanceof ServerLevel l)
      l.sendParticles(new DustParticleOptions(0xd0283c, 1.2f), b.getX(), b.getY() + 1.6, b.getZ(), 6, .5, .8, .5, 0);
    return damage * .5f;
  }

  // ------------------------------------------------------------------ the Elder falls

  /**
   * Maren has died. At her Seat every vampire of the blood near her who has not got her Tessera gets it, and the chart changes once.
   * In the Field nothing is given; but a Field kill ends the hunt of a Robbed Elder, and the chart learns it.
   */
  static void fell(Dread.Boss b, ServerLevel l, DamageSource source) {
    if (b.kind() != KIND) return;
    boolean seat = is(b);
    var d = Nemesis.data(l.getServer());
    ServerPlayer first = null;
    if (seat)
      for (var p : l.players()) {
        if (p.distanceToSqr(b) > 4096 || Noctis.get(p, "path") != 1) continue;
        if (Compact.award(p, LINE, Compact.SLAIN) && first == null) first = p;
      }
    var killer = source.getEntity() instanceof ServerPlayer k ? k : first;
    boolean robbed = d.elder[FACTION] == ROBBED;
    if (!seat && (!robbed || killer == null || Noctis.data(killer).getIntOr(HUNT, 0) <= 0)) return;
    if (killer != null) Noctis.data(killer).putInt(HUNT, 0);
    if (d.elder[FACTION] != ALIVE && !robbed) return;
    d.elder[FACTION] = DEAD;
    long now = Nemesis.clock(d, l.getGameTime());
    d.elderAt[FACTION] = now;
    d.log(now, NemesisData.Chron.ELDER_FELL, FACTION, "Maren", killer == null ? "" : killer.getPlainTextName(), 0);
    if (killer == null) return;
    // The House remembers whose hand it was: the Prince first, and the rest of the chart with it.
    var prince = best(d, 6);
    for (var r : d.fac[FACTION])
      if (r.state.seated() && r.rank >= 4) {
        Nemesis.remember(r, Mem.YOU_KILLED_KIN, killer.getUUID(), now, b.blockPosition().asLong());
        if (r == prince) r.bounty += 400;
      }
    var s = l.getServer();
    WorldBrain.get(s).adjustEsteem(killer.getUUID(), killer.getPlainTextName(), FACTION, -30, Quests.clock(s));
    d.setDirty();
  }

  // ------------------------------------------------------------------ the heist and the hunt

  /**
   * The Tessera is lifted from the sleeping Elder: it is Stolen at once, she is Robbed, the Prince's Order is spent, the bell rings and she
   * wakes in ninety seconds. For seven nights she will come for the thief wherever the night is (Field fights: no Tessera, the House
   * has nothing left to give).
   */
  static void heist(ServerPlayer p, Dread.Boss b) {
    if (!asleep(b) || !(p.level() instanceof ServerLevel l)) return;
    if (!Compact.award(p, LINE, Compact.STOLEN)) return;
    var d = Nemesis.data(l.getServer());
    long now = Nemesis.clock(d, l.getGameTime());
    if (d.elder[FACTION] == ALIVE) {
      d.elder[FACTION] = ROBBED;
      d.elderAt[FACTION] = now;
      d.log(now, NemesisData.Chron.ELDER_ROBBED, FACTION, "Maren", p.getPlainTextName(), 0);
    }
    var mole = Mole.of(d, p.getUUID(), FACTION);
    if (mole != null) {
      mole.orders &= ~Mole.OPEN;
      mole.loyalty = Math.min(100, mole.loyalty + 10);
    }
    hunted(p, HUNT_NIGHTS);
    b.getPersistentData().putInt(ALARM, b.tickCount + ALARM_TICKS);
    l.playSound(null, b.blockPosition(), net.minecraft.sounds.SoundEvents.BELL_BLOCK, net.minecraft.sounds.SoundSource.HOSTILE, 3f, .5f);
    Noctis.say(p, T.tr("§cA bell begins to ring somewhere under the manor. Countess Maren will wake in ninety seconds, and she will know who was in the room."));
    d.setDirty();
  }

  /** Nights the Countess will hunt this player: the larger of what is owed and what is asked. */
  static void hunted(ServerPlayer p, int nights) {
    var tag = Noctis.data(p);
    tag.putInt(HUNT, Math.max(tag.getIntOr(HUNT, 0), nights));
    tag.putLong(HUNT_NEXT, Math.min(tag.getLongOr(HUNT_NEXT, Noctis.now(p)), Noctis.now(p)));
  }

  /**
   * One night's hunt (called from Dread#hunt on the night check): the Countess is made in the dark near the thief, once a night, until the
   * nights are spent. The last night closes the case: the House has no more to send.
   */
  static boolean hunt(ServerPlayer p, ServerLevel l) {
    var tag = Noctis.data(p);
    int nights = tag.getIntOr(HUNT, 0);
    if (nights <= 0 || tag.getLongOr(HUNT_NEXT, 0) > Noctis.now(p)) return false;
    if (!l.getEntitiesOfClass(Dread.Boss.class, p.getBoundingBox().inflate(96)).isEmpty()) return false;
    var pos = Veil.near(l, p, 10, 6);
    for (int i = 0; i < 5 && pos == null; i++) pos = Veil.near(l, p, 10, 6);
    // under a roof or in a cave there is no surface to walk out of: she steps out of the dark behind the player
    if (pos == null) pos = p.blockPosition().relative(p.getDirection().getOpposite(), 6);
    tag.putInt(HUNT, nights - 1);
    tag.putLong(HUNT_NEXT, Noctis.now(p) + 24000);
    Dread.spawn(l, pos, KIND, p);
    Noctis.say(p, nights > 1 ? T.tr("§cCountess Maren has come for what was taken. %s more nights before the House gives it up.", nights - 1) : T.tr("§cCountess Maren comes for the last time. The House has nothing more to send."));
    if (nights == 1) {
      var d = Nemesis.data(l.getServer());
      if (d.elder[FACTION] == ROBBED) {
        d.elder[FACTION] = SPENT;
        d.elderAt[FACTION] = Nemesis.clock(d, l.getGameTime());
        d.setDirty();
      }
    }
    return true;
  }

  /**
   * What the chart does about an Elder. A gift (KIN) is followed by an abdication seven days later: the House's strongest
   * captain of rank 5 (a Mole's patronage counts) is named heir and carries her blessing into the contest for the Prince's seat.
   * Returns whether something happened.
   */
  static boolean succession(NemesisData d, long now) {
    if (d.elder[FACTION] != KIN || now < d.elderAt[FACTION] + ABDICATE_DAYS * Nemesis.DAY) return false;
    Rec heir = null;
    for (int k = Nemesis.MAX_RANK - 1; k >= 4 && heir == null; k--) {
      for (var r : d.fac[FACTION]) if (r.rank == k && r.state.seated() && r.state != State.CAPTIVE && (heir == null || Nemesis.claim(r) > Nemesis.claim(heir))) heir = r;
    }
    for (var r : d.fac[FACTION]) r.heir = false;
    if (heir != null) heir.heir = true;
    d.elder[FACTION] = ABDICATED;
    d.elderAt[FACTION] = now;
    d.log(now, NemesisData.Chron.ELDER_ABDICATED, FACTION, "Maren", heir == null ? "" : heir.name, 0);
    d.setDirty();
    return true;
  }

  static Rec heir(NemesisData d, int faction) {
    for (var r : d.fac[faction]) if (r.heir && r.state != State.DEAD) return r;
    return null;
  }

  static Rec best(NemesisData d, int rank) {
    Rec best = null;
    for (var r : d.fac[FACTION]) if (r.rank == rank && r.state.seated() && (best == null || Nemesis.power(r) > Nemesis.power(best))) best = r;
    return best;
  }

  /** She was given the Tessera's worth in trust, not taken from: the Elder stands down, and the House's best remember a favour. */
  static void gave(ServerLevel l, ServerPlayer p) {
    var d = Nemesis.data(l.getServer());
    if (d.elder[FACTION] != ALIVE) return;
    d.elder[FACTION] = KIN;
    long now = Nemesis.clock(d, l.getGameTime());
    d.elderAt[FACTION] = now;
    d.log(now, NemesisData.Chron.ELDER_GAVE, FACTION, "Maren", p.getPlainTextName(), 0);
    for (var r : d.fac[FACTION]) if (r.state.seated() && r.rank >= 4) Nemesis.remember(r, Mem.FAVOUR, p.getUUID(), now, p.blockPosition().asLong());
    var s = l.getServer();
    WorldBrain.get(s).adjustEsteem(p.getUUID(), p.getPlainTextName(), FACTION, 25, Quests.clock(s));
    d.setDirty();
  }

  // ------------------------------------------------------------------ the conversation

  /** Opens a conversation with a waiting Seat boss. The words are the scripts maren_audience and maren_pre. */
  static boolean talk(ServerPlayer p, Dread.Boss b, String scriptId) {
    var sc = DialogueScripts.get(scriptId);
    if (sc == null || !DialogueNet.reachable(p) || Dialogue.SESSIONS.containsKey(p.getUUID()) || !waiting(b)) return false;
    var s = new Session();
    s.id = Dialogue.newId();
    s.player = p.getUUID();
    s.elder = LINE;
    s.boss = b.getUUID();
    s.portrait = b.getId();
    s.script = sc.id();
    Dialogue.SESSIONS.put(p.getUUID(), s);
    go(p, s, sc, "start", Component.empty());
    Dialogue.render(p, s);
    return true;
  }

  static Dread.Boss boss(ServerPlayer p, Session s) {
    return s.boss != null && ((ServerLevel) p.level()).getEntity(s.boss) instanceof Dread.Boss b && b.isAlive() ? b : null;
  }

  static boolean holds(ServerPlayer p, Session s) {
    var b = boss(p, s);
    return p.isAlive() && !p.isSpectator() && b != null && waiting(b) && p.distanceToSqr(b) <= Dialogue.REACH * Dialogue.REACH;
  }

  private static void go(ServerPlayer p, Session s, Script sc, String id, Component note) {
    s.node = id;
    s.page = () -> page(p, s, sc, id, note);
  }

  private static Page page(ServerPlayer p, Session s, Script sc, String id, Component note) {
    var n = sc.nodes().get(id);
    var acts = new ArrayList<Act>();
    for (int i = 0; i < n.options().size(); i++) {
      var o = n.options().get(i);
      boolean pass = true;
      for (var c : o.cond()) pass &= Dialogue.test(p, FACTION, c);
      Component lack = missing(p, o);
      if (!pass && !o.show()) continue;
      Component why = !pass ? (o.why() == null || o.why().isEmpty() ? T.tr("Not yet.") : Component.translatable(o.why())) : lack;
      boolean locked = !pass || lack != null;
      var view = new Opt(Component.translatable(o.text()), Component.empty(), locked, why == null ? Component.empty() : why, o.weight().ordinal());
      Component confirm = o.weight() != Weight.DEFINING ? null : Component.translatable(o.confirm());
      int index = i;
      acts.add(new Act(view, () -> !locked, confirm, () -> take(p, s, sc, id, index)));
    }
    if (n.options().isEmpty())
      acts.add(new Act(new Opt("maren_pre".equals(s.script) ? T.tr("Draw.") : T.tr("Leave."), Component.empty(), false, Component.empty(), 0), () -> true, null, () -> Dialogue.close(p)));
    return new Page(null, false, Component.translatable(n.line()), note, Map.of(), acts);
  }

  /** An option that asks for an item the player does not carry. */
  private static Component missing(ServerPlayer p, DialogueScripts.Option o) {
    for (var e : o.effects())
      if (e.startsWith("take:")) {
        var spec = e.substring(5);
        int star = spec.lastIndexOf('*');
        var item = star < 0 ? spec : spec.substring(0, star);
        int n = star < 0 ? 1 : Integer.parseInt(spec.substring(star + 1));
        if (!p.isCreative() && Quests.count(p, item) < n) return T.tr("You do not carry %s.", new net.minecraft.world.item.ItemStack(Quests.itemOf(item)).getHoverName());
      }
    return null;
  }

  private static void take(ServerPlayer p, Session s, Script sc, String id, int index) {
    var o = sc.nodes().get(id).options().get(index);
    var b = boss(p, s);
    if (b == null) {
      Dialogue.close(p);
      return;
    }
    boolean fight = false;
    for (var e : o.effects()) {
      if (e.equals("heist")) heist(p, b);
      else fight |= apply(p, e);
    }
    if (fight) {
      Dialogue.close(p);
      begin(b);
      return;
    }
    if (o.go().equals("end")) Dialogue.close(p);
    else go(p, s, sc, o.go(), Component.empty());
  }

  /** One effect of an answer. Returns true for {@code fight}, which the caller acts on last. Unknown effects are ignored: the scripts also carry the ones of the residents. */
  static boolean apply(ServerPlayer p, String e) {
    if (e.startsWith("flag:")) Quests.setFlag(p, e.substring(5));
    else if (e.startsWith("give:")) Elders.give(p, e.substring(5));
    else if (e.startsWith("take:")) {
      var spec = e.substring(5);
      int star = spec.lastIndexOf('*');
      if (!p.isCreative()) Quests.take(p, star < 0 ? spec : spec.substring(0, star), star < 0 ? 1 : Integer.parseInt(spec.substring(star + 1)));
    } else if (e.startsWith("esteem:")) esteem(p, e);
    else if (e.startsWith("bond:")) bond(p, e);
    else if (e.startsWith("tessera:")) {
      // tessera:<line id>:<how>
      var parts = e.split(":");
      if (parts.length == 3 && Bloodline.LINES[LINE].id().equals(parts[1])) {
        int how = Compact.howOf(parts[2]);
        if (Compact.award(p, LINE, how) && how == Compact.GIVEN) gave((ServerLevel) p.level(), p);
      }
    } else if (e.equals("fight")) return true;
    return false;
  }

  private static void esteem(ServerPlayer p, String effect) {
    var parts = effect.split(":");
    int faction = -1;
    for (int i = 0; i < Denizens.FACTIONS.length; i++) if (Denizens.FACTIONS[i].id().equals(parts[1])) faction = i;
    if (faction < 0) return;
    try {
      int by = Integer.parseInt(parts[parts.length - 1].replace("+", ""));
      var s = Quests.server(p);
      WorldBrain.get(s).adjustEsteem(p.getUUID(), p.getPlainTextName(), faction, by, Quests.clock(s));
    } catch (NumberFormatException ignored) {
      // a malformed effect must not break the conversation
    }
  }

  /** bond:&lt;line id&gt;:&lt;stage&gt;. The bond also raises a flag so that the scripts can ask for it. */
  private static void bond(ServerPlayer p, String effect) {
    var parts = effect.split(":");
    if (parts.length != 3 || !Bloodline.LINES[LINE].id().equals(parts[1])) return;
    try {
      int stage = Integer.parseInt(parts[2]);
      if (Compact.bond(p, LINE, stage)) Noctis.say(p, T.tr("§dBond with the Countess • stage %s of 3", Compact.bond(p, LINE)));
      for (int i = 1; i <= Compact.bond(p, LINE); i++) Quests.setFlag(p, "compact_" + Bloodline.LINES[LINE].id() + "_bond" + i);
    } catch (NumberFormatException ignored) {
      // ignored on purpose, see esteem
    }
  }

  /** A conversation with a Seat boss is over, however it ended. A siege scene that is closed starts the fight. */
  static void ended(ServerPlayer p, Session s) {
    if (s.boss == null) return;
    var b = boss(p, s);
    if (b != null && waiting(b) && "maren_pre".equals(s.script)) begin(b);
  }
}
