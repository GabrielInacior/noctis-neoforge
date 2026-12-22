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
 * The Seat of an Elder (docs/PLAN_NEMESIS_CORE.md, Phases 1 to 4). An Elder woken in her own house is not a boss summoned at an altar. She
 * either receives the visitor, if the visitor has earned it, or defends her house with a Court taken from the Nemesis chart and a ward that
 * turns blows away while a Court body stands (a different ward for each Elder: {@link SeatKit}). A Seat boss is flagged
 * {@code noctisSeat}; a boss from a rite, a night hunt or a raid carries no flag, is a Field kill, and never gives a Tessera.
 *
 * <p>Four Elders can hold a Seat: Maren of House Vesper (a manor in the Overworld) and the three of Gehena, whose Seats are rooms that a
 * Court key opens ({@link SeatArena}). Everything that is the same for all four lives here; what is theirs alone is in {@link SeatKit}.
 */
final class Seat {
  private Seat() {}

  /**
   * One Elder who can hold a Seat: the bloodline line, the Nemesis faction whose chart is the road to the Seat, the Dread kind of the body,
   * the script prefix (slug_audience, slug_pre, slug_heist) and the Blood Level at which the Seat opens.
   */
  record Spec(int line, int faction, int kind, String slug, String name, int gate) {
    String audience() {
      return slug + "_audience";
    }

    String pre() {
      return slug + "_pre";
    }

    String heist() {
      return slug + "_heist";
    }

    /** The key of the bloodline, as the scripts write it. */
    String id() {
      return Bloodline.LINES[line].id();
    }

    /** The pact the Elder's blood belongs to (1 vampire, 2 werewolf, 3 hunter). */
    int pact() {
      return Bloodline.pact(line);
    }

    /** Does the House of this Elder stand on the Nemesis chart? The lodges of Oona and Hesper do not. */
    boolean charted() {
      return faction >= 0;
    }

    Component title() {
      return T.tr(name);
    }
  }

  static final Spec MAREN = new Spec(0, 0, 1, "maren", T.n("Countess Maren"), Noctis.ELDERS);
  /** The three Elders of Gehena: Rada of the Pale Dynasty, Naamah of the Court of Thorns, Steinar of the Cinder Pact (WORLD_MAP section 6). */
  static final Spec RADA = new Spec(1, 4, 10, "rada", T.n("Baba Rada"), 55);
  static final Spec NAAMAH = new Spec(2, 3, 11, "naamah", T.n("Mother Naamah"), 62);
  static final Spec STEINAR = new Spec(3, 5, 12, "steinar", T.n("Steinar Unpaid"), 70);
  /**
   * The five Elders of the Limiar and the north (Phase 5, WORLD_MAP section 6). Hrodulf and Bjarnulf hold lairs in the Overworld, Dagan the
   * ashen warren. Oona Who Answers and Hesper Rootbound have no clan on the Nemesis chart (their lodges are Seats on their own, faction -1):
   * their Court is raised on the spot and their state is the player's, not the world's.
   */
  static final Spec HRODULF = new Spec(4, 1, 2, "hrodulf", T.n("Alpha Hrodulf"), 18);
  static final Spec OONA = new Spec(5, -1, 13, "oona", T.n("Oona Who Answers"), 32);
  static final Spec DAGAN = new Spec(6, 6, 14, "dagan", T.n("Dagan the Lean"), 45);
  static final Spec HESPER = new Spec(7, -1, 15, "hesper", T.n("Hesper Rootbound"), 60);
  static final Spec BJARNULF = new Spec(12, 8, 9, "bjarnulf", T.n("Jarl Bjarnulf"), 18);
  /**
   * The four Elders of the hunters (Phase 6, WORLD_MAP section 6). Aldric holds the Dawn Order's chapel and is on the chart (faction 2);
   * Quell's Arcanum is the Penitent Order's school and he is on the chart through it (faction 7); Dorcas and Lamb have no clan on the
   * chart: the Gunwardens and the Nightblades are lodges, as Oona's and Hesper's are, with a Court raised on the spot.
   */
  static final Spec ALDRIC = new Spec(8, 2, 3, "aldric", T.n("Grandmaster Aldric"), 18);
  static final Spec DORCAS = new Spec(9, -1, 16, "dorcas", T.n("Marshal Dorcas Reed"), 35);
  static final Spec QUELL = new Spec(10, 7, 17, "quell", T.n("Magister Quell"), 50);
  static final Spec LAMB = new Spec(11, -1, 18, "lamb", T.n("Mister Lamb"), 65);
  static final Spec[] ALL = {MAREN, RADA, NAAMAH, STEINAR, HRODULF, OONA, DAGAN, HESPER, BJARNULF, ALDRIC, DORCAS, QUELL, LAMB};
  /** Maren's own constants, which the older code and the tests still use. */
  static final int KIND = MAREN.kind(), LINE = MAREN.line(), FACTION = MAREN.faction();

  static final String SEAT = "noctisSeat", WAIT = "noctisWait", COURT = "noctisCourt";
  static final String SIEGE = "noctis_seat_siege", ASLEEP = "noctisAsleep", ALARM = "noctisAlarm";
  /** The ninety seconds between the lifted Tessera and the waking Elder. */
  static final int ALARM_TICKS = 1800;
  /** Player data: nights left of the Robbed Elder's hunt, the time the next one may begin, and which Elder hunts. */
  static final String HUNT = "seatHunt", HUNT_NEXT = "seatHuntNext", HUNT_KIND = "seatHuntKind";
  static final int HUNT_NIGHTS = 7;
  static final int SIEGE_PATIENCE = 600;
  static final int COURT_MAX = 3, STANDING_RECEIVES = 25, KIN_LIMIT = 2;
  /** Elder states in the chart (NemesisData#elder). */
  static final int ALIVE = 0, DEAD = 1, ROBBED = 2, KIN = 3, SPENT = 4, ABDICATED = 5;
  /** Days from a gift to the abdication, and the power an heir counts in the contest for the Prince's seat. */
  static final int ABDICATE_DAYS = 7, HEIR_BONUS = 25;
  /** Days that the Prince's seat stays empty after a Seat kill (the House is Orphaned), and the days an Avenger's bounty runs. */
  static final int ORPHAN_DAYS = 3, AVENGER_DAYS = 30;

  static Spec ofKind(int kind) {
    for (var s : ALL) if (s.kind() == kind) return s;
    return null;
  }

  static Spec ofLine(int line) {
    for (var s : ALL) if (s.line() == line) return s;
    return null;
  }

  static Spec ofFaction(int faction) {
    if (faction < 0) return null;
    for (var s : ALL) if (s.faction() == faction) return s;
    return null;
  }

  static Spec ofId(String lineId) {
    for (var s : ALL) if (s.id().equals(lineId)) return s;
    return null;
  }

  static Spec of(Dread.Boss b) {
    return ofKind(b.kind());
  }

  static boolean is(Dread.Boss b) {
    return b.getPersistentData().getIntOr(SEAT, 0) == 1;
  }

  static boolean asleep(Dread.Boss b) {
    return b.getPersistentData().getIntOr(ASLEEP, 0) == 1;
  }

  static boolean waiting(Dread.Boss b) {
    return b.getPersistentData().getIntOr(WAIT, 0) == 1;
  }

  /** Who a Seat stirs for: a vampire of the Seat's Blood Level who does not hold its Tessera yet. */
  static boolean mayWake(ServerPlayer p, Spec s) {
    return Noctis.get(p, "path") == s.pact() && Web.level(p) >= s.gate() && Compact.how(p, s.line()) == Compact.NONE;
  }

  static boolean mayWake(ServerPlayer p) {
    return mayWake(p, MAREN);
  }

  /** Why the Seat is silent for this visitor, or null when it is not. */
  static Component silence(ServerPlayer p, Spec s) {
    if (Noctis.get(p, "path") != s.pact()) return SeatText.silence(s, 0);
    if (Web.level(p) < s.gate()) return SeatText.silence(s, 1);
    if (Compact.how(p, s.line()) != Compact.NONE) return SeatText.silence(s, 2);
    return null;
  }

  static Component silence(ServerPlayer p) {
    return silence(p, MAREN);
  }

  // ------------------------------------------------------------------ chart

  /** How many of the House's Nemeses remember this player for the death of their kin. */
  static int kin(NemesisData d, ServerPlayer p, int faction) {
    int n = 0;
    if (faction < 0) return 0;
    for (var r : d.fac[faction]) for (var m : r.memory) if (m.kind == Mem.YOU_KILLED_KIN && p.getUUID().equals(m.player)) n++;
    return n;
  }

  static int kin(NemesisData d, ServerPlayer p) {
    return kin(d, p, FACTION);
  }

  /** She receives a visitor the House holds in some regard and who has not made a habit of killing it. */
  static boolean receives(NemesisData d, ServerPlayer p, Spec s) {
    return OathStanding.standing(p, s.line()) >= STANDING_RECEIVES && kin(d, p, s.faction()) <= KIN_LIMIT;
  }

  static boolean receives(NemesisData d, ServerPlayer p) {
    return receives(d, p, MAREN);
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

  /** Is a Court body of this Elder still standing? While one is, the ward holds. */
  static boolean warded(Dread.Boss b) {
    return is(b) && courtLeft(b) > 0;
  }

  static int courtLeft(Dread.Boss b) {
    if (!(b.level() instanceof ServerLevel l)) return 0;
    var id = b.getUUID().toString();
    return l.getEntitiesOfClass(Mob.class, b.getBoundingBox().inflate(48), m -> m.isAlive() && id.equals(m.getPersistentData().getStringOr(COURT, ""))).size();
  }

  // ------------------------------------------------------------------ arrival and the fight

  /** A Seat boss has just been made by the lair, the door or a command. She waits: no attack, no blow, no bar, until she is spoken to or drawn on. */
  static void arrive(ServerLevel l, Dread.Boss b, ServerPlayer visitor) {
    var s = of(b);
    var d = Nemesis.data(l.getServer());
    // a Prince who is the visitor's own Mole has sent the Court home: the Elder is alone, and asleep
    if (s.charted() && d.elder[s.faction()] == ALIVE && Mole.seatOpen(d, visitor.getUUID(), s.faction())) sleep(b, visitor);
    else arrive(l, b, visitor, receives(d, visitor, s));
  }

  /** The Seat opened by a Mole: the Elder sleeps and the Tessera is within reach. */
  static void sleep(Dread.Boss b, ServerPlayer visitor) {
    var tag = b.getPersistentData();
    tag.putInt(SEAT, 1);
    tag.putInt(WAIT, 1);
    tag.putInt(ASLEEP, 1);
    b.setInvulnerable(true);
    b.setTarget(null);
    b.bar().setVisible(false);
    Noctis.say(visitor, SeatText.sleeping(of(b)));
  }

  /** As above, with the mode decided by the caller: the lair decides by standing, the operator's command by what it was asked. */
  static void arrive(ServerLevel l, Dread.Boss b, ServerPlayer visitor, boolean receiving) {
    var tag = b.getPersistentData();
    var s = of(b);
    tag.putInt(SEAT, 1);
    tag.putInt(WAIT, 1);
    b.setInvulnerable(true);
    b.setTarget(null);
    b.bar().setVisible(false);
    if (receiving) {
      Noctis.say(visitor, SeatText.expect(s));
      return;
    }
    Noctis.say(visitor, SeatText.awake(s));
    tag.putInt(SIEGE, b.tickCount + SIEGE_PATIENCE);
  }

  /**
   * While an enemy waits at the door of a siege: she speaks when the player is close enough for the screen to hold (the lair wakes at
   * 14 blocks, the conversation reaches 8), tries again when something else held the screen (a Nemesis speaking first, for one),
   * and draws when the patience runs out so that a player who walked away does not leave her standing for ever.
   */
  static void siegeTick(Dread.Boss b, ServerLevel l) {
    if (alarm(b, l)) return;
    if (asleep(b)) SeatKit.liftTick(b, l);
    else SeatKit.waitingTick(b, l);
    int until = b.getPersistentData().getIntOr(SIEGE, 0);
    if (until == 0) return;
    if (b.tickCount >= until) {
      begin(b);
      return;
    }
    if (b.tickCount % 10 != 0 || Dialogue.SESSIONS.values().stream().anyMatch(s -> b.getUUID().equals(s.boss))) return;
    var near = l.getNearestPlayer(b, Dialogue.REACH - 2);
    if (near instanceof ServerPlayer sp && !sp.isCreative() && !sp.isSpectator()) talk(sp, b, of(b).pre());
  }

  /** The ninety seconds after the heist: a bell under the house, and then she wakes. Returns true while it runs. */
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
    var s = of(b);
    for (var p : l.players()) if (p.distanceToSqr(b) < 4096) Noctis.say(p, SeatText.rouse(s));
    SeatKit.began(b, l);
    return false;
  }

  /** Operator command: an Elder, at home in front of the player, receiving or defending her House. */
  static Dread.Boss summon(ServerPlayer p, Spec s, boolean receiving) {
    var l = (ServerLevel) p.level();
    var at = p.blockPosition().relative(p.getDirection(), 4);
    var boss = Dread.spawn(l, at, s.kind(), null);
    if (boss != null) arrive(l, boss, p, receiving);
    return boss;
  }

  static Dread.Boss summon(ServerPlayer p, boolean receiving) {
    return summon(p, MAREN, receiving);
  }

  /** The fight begins: the Court comes out of the chart and the ward goes up. Safe to call twice. */
  static void begin(Dread.Boss b) {
    if (!is(b) || !waiting(b) || !(b.level() instanceof ServerLevel l)) return;
    var s = of(b);
    b.getPersistentData().putInt(WAIT, 0);
    b.getPersistentData().remove(SIEGE);
    b.setInvulnerable(false);
    b.bar().setVisible(true);
    var d = Nemesis.data(l.getServer());
    if (s.charted()) Nemesis.ensureSeeded(d, s.faction(), Nemesis.clock(d, l.getGameTime()));
    int i = 0;
    var names = new java.util.ArrayList<String>();
    // the lodges of Oona and Hesper have no clan on the chart: their Court is raised on the spot
    if (!s.charted()) names.addAll(s.pact() == 3 ? HunterKit.raise(l, b, s) : WolfKit.raise(l, b, s));
    for (var rec : s.charted() ? pickCourt(d, s.faction()) : List.<Rec>of()) {
      var at = spot(l, b.blockPosition(), i++);
      var body = NemesisBody.find(l.getServer(), rec);
      if (body != null && body.level() == l) body.teleportTo(at.getX() + .5, at.getY(), at.getZ() + .5);
      else {
        // a body that stands in another dimension is sent home in smoke, and the record gets a new one here
        if (body != null && body.level() instanceof ServerLevel there) NemesisBody.vanish(there, body);
        body = NemesisBody.spawn(l, rec, at);
      }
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
      if (p.distanceToSqr(b) < 4096) Noctis.say(p, n == 0 ? SeatText.courtless(s) : SeatText.court(s, String.join(", ", names)));
    SeatKit.began(b, l);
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

  /** Damage the Seat boss takes. Every Elder has her own ward ({@link SeatKit#ward}); Maren's halves every blow while her Court stands. */
  static float ward(Dread.Boss b, float damage) {
    return SeatKit.ward(b, damage);
  }

  /** As above, with the blow's source: the wolves' wards care who struck and from where ({@link WolfKit#ward}). */
  static float ward(Dread.Boss b, net.minecraft.world.damagesource.DamageSource source, float damage) {
    return SeatKit.ward(b, HunterKit.ward(b, source, WolfKit.ward(b, source, damage)));
  }

  // ------------------------------------------------------------------ the Elder falls

  /**
   * An Elder has died. At her Seat every vampire of the blood near her who has not got her Tessera gets it, and the chart changes once.
   * In the Field nothing is given; but a Field kill ends the hunt of a Robbed Elder, and the chart learns it.
   */
  static void fell(Dread.Boss b, ServerLevel l, DamageSource source) {
    var s = of(b);
    if (s == null) return;
    Verdict.fell(b, l);
    boolean seat = is(b);
    var d = Nemesis.data(l.getServer());
    if (!s.charted()) {
      // a lodge Elder is not on the chart: the Tessera is the whole of the consequence, and the hunt, if any, ends with the kill
      if (seat)
        for (var p : l.players()) {
          if (p.distanceToSqr(b) > 4096 || Noctis.get(p, "path") != s.pact()) continue;
          Compact.award(p, s.line(), Compact.SLAIN);
        }
      if (source.getEntity() instanceof ServerPlayer k) Noctis.data(k).putInt(HUNT, 0);
      return;
    }
    ServerPlayer first = null;
    if (seat)
      for (var p : l.players()) {
        if (p.distanceToSqr(b) > 4096 || Noctis.get(p, "path") != s.pact()) continue;
        if (Compact.award(p, s.line(), Compact.SLAIN) && first == null) first = p;
      }
    var killer = source.getEntity() instanceof ServerPlayer k ? k : first;
    boolean robbed = d.elder[s.faction()] == ROBBED;
    if (!seat && (!robbed || killer == null || Noctis.data(killer).getIntOr(HUNT, 0) <= 0)) return;
    if (killer != null) Noctis.data(killer).putInt(HUNT, 0);
    if (d.elder[s.faction()] != ALIVE && !robbed) return;
    d.elder[s.faction()] = DEAD;
    long now = Nemesis.clock(d, l.getGameTime());
    d.elderAt[s.faction()] = now;
    d.log(now, NemesisData.Chron.ELDER_FELL, s.faction(), shortName(s), killer == null ? "" : killer.getPlainTextName(), 0);
    if (killer == null) return;
    orphan(d, s, killer, now, b.blockPosition().asLong());
    var srv = l.getServer();
    WorldBrain.get(srv).adjustEsteem(killer.getUUID(), killer.getPlainTextName(), s.faction(), -30, Quests.clock(srv));
    d.setDirty();
  }

  /**
   * The House is Orphaned (docs/LORE.md section 8.1). The Prince and the Court remember whose hand it was; the Prince's seat stays empty
   * for three days after a kill, and whoever takes it is the Avenger, who hits harder and carries the House's bounty on the killer for
   * thirty days; the House's grudge goes to the raid rung. All of it is set here, once.
   */
  static void orphan(NemesisData d, Spec s, ServerPlayer killer, long now, long where) {
    var prince = best(d, s.faction(), 6);
    for (var r : d.fac[s.faction()])
      if (r.state.seated() && r.rank >= 4) {
        Nemesis.remember(r, Mem.YOU_KILLED_KIN, killer.getUUID(), now, where);
        if (r == prince) r.bounty += 400;
      }
    d.orphanUntil[s.faction()] = now + ORPHAN_DAYS * Nemesis.DAY;
    d.avengeUntil[s.faction()] = now + AVENGER_DAYS * Nemesis.DAY;
    var srv = killer.level().getServer();
    WorldBrain.get(srv).shiftGrudge(killer.getUUID(), killer.getPlainTextName(), s.faction(), 40, killer.level().getGameTime());
    // the Prince who sits now avenges too, and one who takes the seat in the next thirty days is made the Avenger in Nemesis#promote
    if (prince != null) avenge(prince, d, s.faction(), killer.getUUID(), now);
    d.avenger[s.faction()] = killer.getUUID();
  }

  /** A Prince of an Orphaned House: the Avenger. It hits harder (NemesisBody#dress) and carries the House's bounty on the killer. */
  static void avenge(Rec prince, NemesisData d, int faction, java.util.UUID killer, long now) {
    prince.epithet = NemesisData.Epithet.AVENGER;
    prince.epithetArg = "";
    if (prince.bounty < 400) prince.bounty += 400;
    d.pend |= 1 << faction;
  }

  /** The name the chronicle uses: the first word of the Elder's title. */
  static String shortName(Spec s) {
    return switch (s.slug()) {
      case "rada" -> "Rada";
      case "naamah" -> "Naamah";
      case "steinar" -> "Steinar";
      case "hrodulf" -> "Hrodulf";
      case "oona" -> "Oona";
      case "dagan" -> "Dagan";
      case "hesper" -> "Hesper";
      case "bjarnulf" -> "Bjarnulf";
      case "aldric" -> "Aldric";
      case "dorcas" -> "Dorcas";
      case "quell" -> "Quell";
      case "lamb" -> "Lamb";
      default -> "Maren";
    };
  }

  // ------------------------------------------------------------------ the heist and the hunt

  /**
   * The Tessera is to be lifted from the sleeping Elder. Maren gives it up at once; Baba Rada must be lifted from in silence
   * ({@link SeatKit#lifting}), and the others, whose pages are the lock, are answered in the script.
   */
  static void heist(ServerPlayer p, Dread.Boss b) {
    if (!asleep(b)) return;
    if (SeatKit.lifting(b, p)) return;
    steal(p, b);
  }

  /** The Tessera is in the thief's hand: it is Stolen at once, the Elder is Robbed, the Prince's Order is spent, and the bell rings. */
  static void steal(ServerPlayer p, Dread.Boss b) {
    if (!asleep(b) || !(p.level() instanceof ServerLevel l)) return;
    var s = of(b);
    if (!Compact.award(p, s.line(), Compact.STOLEN)) return;
    var d = Nemesis.data(l.getServer());
    long now = Nemesis.clock(d, l.getGameTime());
    if (s.charted() && d.elder[s.faction()] == ALIVE) {
      d.elder[s.faction()] = ROBBED;
      d.elderAt[s.faction()] = now;
      d.log(now, NemesisData.Chron.ELDER_ROBBED, s.faction(), shortName(s), p.getPlainTextName(), 0);
    }
    var mole = s.charted() ? Mole.of(d, p.getUUID(), s.faction()) : null;
    if (mole != null) {
      mole.orders &= ~Mole.OPEN;
      mole.loyalty = Math.min(100, mole.loyalty + 10);
    }
    hunted(p, s, HUNT_NIGHTS);
    b.getPersistentData().putInt(ALARM, b.tickCount + ALARM_TICKS);
    l.playSound(null, b.blockPosition(), net.minecraft.sounds.SoundEvents.BELL_BLOCK, net.minecraft.sounds.SoundSource.HOSTILE, 3f, .5f);
    Noctis.say(p, SeatText.bell(s));
    d.setDirty();
  }

  /** The thief was caught: the Elder wakes in two seconds, with the Tessera still hers, and the fight begins in her own room. */
  static void rouse(Dread.Boss b, ServerPlayer p) {
    if (!asleep(b)) return;
    b.getPersistentData().putInt(ALARM, b.tickCount + 40);
    Noctis.say(p, T.tr("§cShe wakes with your hand still on the glass."));
  }

  /** Nights the Elder will hunt this player: the larger of what is owed and what is asked. */
  static void hunted(ServerPlayer p, Spec s, int nights) {
    var tag = Noctis.data(p);
    if (nights >= tag.getIntOr(HUNT, 0)) tag.putInt(HUNT_KIND, s.kind());
    tag.putInt(HUNT, Math.max(tag.getIntOr(HUNT, 0), nights));
    tag.putLong(HUNT_NEXT, Math.min(tag.getLongOr(HUNT_NEXT, Noctis.now(p)), Noctis.now(p)));
  }

  static void hunted(ServerPlayer p, int nights) {
    hunted(p, MAREN, nights);
  }

  /** The Elder that hunts this player. */
  static Spec hunter(ServerPlayer p) {
    var s = ofKind(Noctis.data(p).getIntOr(HUNT_KIND, KIND));
    return s == null ? MAREN : s;
  }

  /**
   * A place to stand in the dark in front of the player: 8 to 14 blocks away, in the half of the circle they face, on a floor that holds
   * and under open air, nearest the line of their gaze. Null when the player is walled in. (The Phase 2 hunt put her six blocks
   * behind them when no such place was found.)
   */
  static BlockPos ahead(ServerLevel l, ServerPlayer p) {
    var look = p.getLookAngle();
    double yaw = Math.atan2(look.z, look.x);
    BlockPos best = null;
    double top = -9;
    for (int ring = 8; ring <= 14; ring += 3)
      for (int k = -6; k <= 6; k++) {
        double a = yaw + k * Math.PI / 12;
        int x = (int) Math.floor(p.getX() + Math.cos(a) * ring), z = (int) Math.floor(p.getZ() + Math.sin(a) * ring);
        for (int dy = 4; dy >= -6; dy--) {
          var at = new BlockPos(x, (int) Math.floor(p.getY()) + dy, z);
          if (!l.isLoaded(at) || !l.isPositionEntityTicking(at) || !l.getBlockState(at).isAir() || !l.getBlockState(at.above()).isAir() || !l.getBlockState(at.below()).blocksMotion() || !l.getFluidState(at.below()).isEmpty()) continue;
          double score = 1 - Math.abs(k) / 6.0 - ring / 40.0;
          if (score > top) {
            top = score;
            best = at;
          }
          break;
        }
      }
    return best;
  }

  /**
   * One night's hunt (called from Dread#hunt on the night check): the Elder is made in the dark ahead of the thief, once a night, until
   * the nights are spent. The last night closes the case: the House has no more to send. When there is no place to stand in front of the
   * player (a cave, a roofed hall) she does not come that night and the hunt waits for the next check.
   */
  static boolean hunt(ServerPlayer p, ServerLevel l) {
    var tag = Noctis.data(p);
    int nights = tag.getIntOr(HUNT, 0);
    if (nights <= 0 || tag.getLongOr(HUNT_NEXT, 0) > Noctis.now(p)) return false;
    if (!l.getEntitiesOfClass(Dread.Boss.class, p.getBoundingBox().inflate(96)).isEmpty()) return false;
    var s = hunter(p);
    var pos = ahead(l, p);
    if (pos == null) return false;
    var boss = Dread.spawn(l, pos, s.kind(), p);
    // a place where the world refuses a new entity does not spend the night
    if (boss == null || boss.isRemoved()) return false;
    boss.getPersistentData().putInt(BossGuard.ROAM, 1);
    tag.putInt(HUNT, nights - 1);
    tag.putLong(HUNT_NEXT, Noctis.now(p) + 24000);
    Noctis.say(p, nights > 1 ? SeatText.hunt(s, nights - 1) : SeatText.huntLast(s));
    if (nights == 1) {
      var d = Nemesis.data(l.getServer());
      if (s.charted() && d.elder[s.faction()] == ROBBED) {
        d.elder[s.faction()] = SPENT;
        d.elderAt[s.faction()] = Nemesis.clock(d, l.getGameTime());
        d.setDirty();
      }
    }
    return true;
  }

  /**
   * What the chart does about an Elder. A gift (KIN) is followed by an abdication seven days later: the player chose the heir at the
   * table (or, if they did not, the House's strongest captain of rank 5, a Mole's patronage counted, is named) and the heir carries the
   * blessing into the contest for the Prince's seat. Returns whether something happened.
   */
  static boolean succession(NemesisData d, Spec s, long now) {
    int f = s.faction();
    if (d.elder[f] != KIN || now < d.elderAt[f] + ABDICATE_DAYS * Nemesis.DAY) return false;
    Rec heir = heir(d, f);
    for (int k = Nemesis.MAX_RANK - 1; k >= 4 && heir == null; k--) {
      for (var r : d.fac[f]) if (r.rank == k && r.state.seated() && r.state != State.CAPTIVE && (heir == null || Nemesis.claim(r) > Nemesis.claim(heir))) heir = r;
    }
    for (var r : d.fac[f]) r.heir = false;
    if (heir != null) heir.heir = true;
    d.elder[f] = ABDICATED;
    d.elderAt[f] = now;
    d.log(now, NemesisData.Chron.ELDER_ABDICATED, f, shortName(s), heir == null ? "" : heir.name, 0);
    d.setDirty();
    return true;
  }

  static boolean succession(NemesisData d, long now) {
    return succession(d, MAREN, now);
  }

  /** The abdicating Elder's heir, or null. */
  static Rec heir(NemesisData d, int faction) {
    for (var r : d.fac[faction]) if (r.heir && r.state != State.DEAD) return r;
    return null;
  }

  /** Who the player may name heir: the two strongest of rank 5, and of rank 4 when fewer than two stand there. They must be free to sit. */
  static List<Rec> heirs(NemesisData d, int faction) {
    var out = new ArrayList<Rec>();
    if (faction < 0) return out;
    for (int rank : new int[] {5, 4}) {
      var tier = new ArrayList<Rec>();
      for (var r : d.fac[faction]) if (r.rank == rank && r.state.seated() && r.state != State.CAPTIVE) tier.add(r);
      tier.sort(Comparator.comparingDouble((Rec r) -> Nemesis.claim(r)).reversed());
      for (var r : tier) if (out.size() < 2) out.add(r);
    }
    return out;
  }

  /** The player's choice at the table: the chosen captain is named heir now, with the favour owed to the giver. */
  static void name(ServerPlayer p, Spec s, Rec heir) {
    var d = Nemesis.data(((ServerLevel) p.level()).getServer());
    for (var r : d.fac[s.faction()]) r.heir = false;
    heir.heir = true;
    Nemesis.remember(heir, Mem.FAVOUR, p.getUUID(), Nemesis.clock(d, p.level().getGameTime()), p.blockPosition().asLong());
    Nemesis.gain(heir, 150);
    d.pend |= 1 << s.faction();
    d.setDirty();
    Noctis.say(p, T.tr("§6%s will sit when %s is gone, and will remember who chose.", Nemesis.plain(heir), T.tr(s.name())));
  }

  static Rec best(NemesisData d, int faction, int rank) {
    Rec best = null;
    for (var r : d.fac[faction]) if (r.rank == rank && r.state.seated() && (best == null || Nemesis.power(r) > Nemesis.power(best))) best = r;
    return best;
  }

  static Rec best(NemesisData d, int rank) {
    return best(d, FACTION, rank);
  }

  /** The Tessera was given freely: the Elder stands down, and the House's best remember a favour. */
  static void gave(ServerLevel l, ServerPlayer p, Spec s) {
    var d = Nemesis.data(l.getServer());
    if (!s.charted() || d.elder[s.faction()] != ALIVE) return;
    d.elder[s.faction()] = KIN;
    long now = Nemesis.clock(d, l.getGameTime());
    d.elderAt[s.faction()] = now;
    d.log(now, NemesisData.Chron.ELDER_GAVE, s.faction(), shortName(s), p.getPlainTextName(), 0);
    for (var r : d.fac[s.faction()]) if (r.state.seated() && r.rank >= 4) Nemesis.remember(r, Mem.FAVOUR, p.getUUID(), now, p.blockPosition().asLong());
    var srv = l.getServer();
    WorldBrain.get(srv).adjustEsteem(p.getUUID(), p.getPlainTextName(), s.faction(), 25, Quests.clock(srv));
    d.setDirty();
  }

  static void gave(ServerLevel l, ServerPlayer p) {
    gave(l, p, MAREN);
  }

  // ------------------------------------------------------------------ the conversation

  /** Opens a conversation with a waiting Seat boss. The words are the scripts slug_audience, slug_pre and slug_heist. */
  static boolean talk(ServerPlayer p, Dread.Boss b, String scriptId) {
    var sc = DialogueScripts.get(scriptId);
    if (sc == null || !DialogueNet.reachable(p) || Dialogue.SESSIONS.containsKey(p.getUUID()) || !waiting(b)) return false;
    var s = new Session();
    s.id = Dialogue.newId();
    s.player = p.getUUID();
    s.elder = of(b).line();
    s.boss = b.getUUID();
    s.portrait = b.getId();
    s.script = sc.id();
    Dialogue.SESSIONS.put(p.getUUID(), s);
    go(p, s, sc, "start", Component.empty());
    Dialogue.render(p, s);
    return true;
  }

  /** The player has used a waiting Elder: the audience, or the heist when she sleeps. */
  static void use(ServerPlayer p, Dread.Boss b) {
    var s = of(b);
    if (s == null || !(mayWake(p, s) || p.isCreative())) return;
    talk(p, b, asleep(b) ? s.heist() : s.audience());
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
    var spec = ofLine(s.elder);
    if (id.equals("@heir")) return heirPage(p, spec);
    var n = sc.nodes().get(id);
    var acts = new ArrayList<Act>();
    for (int i = 0; i < n.options().size(); i++) {
      var o = n.options().get(i);
      boolean pass = true;
      for (var c : o.cond()) pass &= Dialogue.test(p, spec.faction(), c);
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
      acts.add(new Act(new Opt(s.script.endsWith("_pre") ? T.tr("Draw.") : T.tr("Leave."), Component.empty(), false, Component.empty(), 0), () -> true, null, () -> Dialogue.close(p)));
    return new Page(null, false, Component.translatable(n.line()), note, Map.of(), acts);
  }

  /** The table after the gift: which of her captains sits when the Elder is gone. */
  private static Page heirPage(ServerPlayer p, Spec spec) {
    var d = Nemesis.data(((ServerLevel) p.level()).getServer());
    var acts = new ArrayList<Act>();
    for (var r : heirs(d, spec.faction())) {
      var label = Component.empty().append(Nemesis.plain(r)).append(Component.literal("  ")).append(Nemesis.rankName(r.bloc(), r.rank));
      acts.add(new Act(new Opt(label, Component.empty(), false, Component.empty(), 2), () -> true, null, () -> {
        name(p, spec, r);
        Dialogue.close(p);
      }));
    }
    acts.add(new Act(new Opt(T.tr("Let the House decide."), Component.empty(), false, Component.empty(), 0), () -> true, null, () -> Dialogue.close(p)));
    return new Page(null, false, T.tr("%s turns the glass over once more. \"When I am gone, someone sits here. Two of my captains could bear it. Which?\"", T.tr(spec.name())), Component.empty(), Map.of(), acts);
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
    boolean fight = false, heir = false;
    for (var e : o.effects()) {
      if (e.equals("heist")) heist(p, b);
      else if (e.equals("steal")) steal(p, b);
      else if (e.equals("rouse")) rouse(b, p);
      else if (e.equals("lull")) WolfKit.lull(p, b);
      else if (e.equals("heir")) heir = true;
      else if (e.equals("read")) SeatKit.startReading(p, b);
      else if (e.equals("vigil")) SeatKit.startVigil(p, b);
      else fight |= apply(p, e);
    }
    if (fight) {
      Dialogue.close(p);
      begin(b);
      return;
    }
    if (heir && !heirs(Nemesis.data(((ServerLevel) p.level()).getServer()), of(b).faction()).isEmpty()) {
      go(p, s, sc, "@heir", Component.empty());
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
      var s = parts.length == 3 ? ofId(parts[1]) : null;
      if (s != null) {
        int how = Compact.howOf(parts[2]);
        if (Compact.award(p, s.line(), how) && how == Compact.GIVEN) gave((ServerLevel) p.level(), p, s);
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
  static void bond(ServerPlayer p, String effect) {
    var parts = effect.split(":");
    var s = parts.length == 3 ? ofId(parts[1]) : null;
    if (s == null) return;
    try {
      int stage = Integer.parseInt(parts[2]);
      if (Compact.bond(p, s.line(), stage)) Noctis.say(p, SeatText.bond(s, Compact.bond(p, s.line())));
      for (int i = 1; i <= Compact.bond(p, s.line()); i++) Quests.setFlag(p, "compact_" + s.id() + "_bond" + i);
    } catch (NumberFormatException ignored) {
      // ignored on purpose, see esteem
    }
  }

  /** A conversation with a Seat boss is over, however it ended. A siege scene that is closed starts the fight. */
  static void ended(ServerPlayer p, Session s) {
    if (s.boss == null) return;
    var b = boss(p, s);
    if (b != null && waiting(b) && s.script.endsWith("_pre")) begin(b);
  }
}
