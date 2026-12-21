package br.noctis;

import br.noctis.NemesisData.Chron;
import br.noctis.NemesisData.Mem;
import java.util.HashMap;
import java.util.Map;
import java.util.UUID;
import net.minecraft.core.BlockPos;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.sounds.SoundSource;
import net.neoforged.neoforge.event.tick.ServerTickEvent;

/**
 * The Verdict (docs/LORE.md section 7): the last Tessera of a vampire, played in the Hall at the altar of the Elder the player swore to,
 * after the other three are in the Corona. Three ways to close the socket: take it (the Echo becomes the boss, the damage rule of the
 * Hall is lifted for that fight, the oath is lost for good), use the secret (Stolen, the Echo is deaf for seven days, the Prince is an
 * enemy), or say what the Elder wanted (Given, the Echo is a portrait). The words are the scripts oath_&lt;line&gt;_verdict; every rule is here.
 * The Corona completes when the fourth Tessera is held, whichever way it came ({@link #corona}).
 */
final class Verdict {
  private Verdict() {}

  /** Player data: the end of the lifted damage rule (game time), the oath lost for good, the Echo's deafness, the ending. */
  static final String UNTIL = "verdictUntil", ORPHANED = "orphaned", DEAF = "echoDeaf", ENDING = "compactEnd";
  /** Boss data: this Elder is the Echo of a Verdict, and whose. */
  static final String TAG = "noctisVerdict", OWNER = "noctisVerdictOwner";
  static final long FIGHT_TICKS = 12000, DEAF_TICKS = 7 * 24000L;
  static final int TYRANT = 1, HIDDEN_HAND = 2, CONCORD = 3;

  /** The fights in progress: the owner and the boss, so that a fight left behind is swept. */
  private static final Map<UUID, UUID> FIGHTS = new HashMap<>();
  /** The fights that begin when the Echo has said its last words: the owner and the line. */
  private static final Map<UUID, Integer> PENDING = new HashMap<>();

  static void init() {
    net.neoforged.neoforge.common.NeoForge.EVENT_BUS.addListener(net.neoforged.neoforge.event.tick.ServerTickEvent.Post.class, Perf.w("Verdict.tick", Verdict::tick));
  }

  // ------------------------------------------------------------------ who may

  /** The three other Tesserae are in the Corona and the sworn Elder's socket is dark. */
  static boolean ready(ServerPlayer p) {
    int line = Bloodline.line(p), pact = Noctis.get(p, "path");
    if (pact < 1 || pact > 3 || line < 0 || !Compact.obtainable(line) || orphaned(p)) return false;
    if (Compact.how(p, line) != Compact.NONE) return false;
    for (int k : Bloodline.linesOf(pact)) if (k != line && Compact.how(p, k) == Compact.NONE) return false;
    return true;
  }

  static boolean orphaned(net.minecraft.world.entity.player.Player p) {
    return Noctis.data(p).getIntOr(ORPHANED, 0) != 0;
  }

  /** The Echo does not answer: the oath was broken by a kill, or the secret is still raw. */
  static boolean deaf(ServerPlayer p) {
    return orphaned(p) || Noctis.data(p).getLongOr(DEAF, 0) > p.level().getGameTime();
  }

  /** The scholars of the line will not teach this player a foreign art. */
  static boolean lessonsClosed(ServerPlayer p) {
    return deaf(p);
  }

  /** Is the damage rule of the Hall lifted for this player: a Verdict fight is on. */
  static boolean lifted(net.minecraft.world.entity.player.Player p) {
    return Noctis.data(p).getLongOr(UNTIL, 0) > p.level().getGameTime();
  }

  // ------------------------------------------------------------------ the three answers

  /** An answer of the Verdict script: {@code kill}, {@code betray} or {@code befriend}. */
  static void take(ServerPlayer p, int line, String how) {
    if (!ready(p) || line != Bloodline.line(p) || !(p.level() instanceof ServerLevel l)) return;
    var spec = Seat.ofLine(line);
    if (spec == null) return;
    switch (how) {
      case "kill" -> PENDING.put(p.getUUID(), line);
      case "betray" -> betray(l, p, spec);
      case "befriend" -> befriend(l, p, spec);
      default -> {}
    }
  }

  /** The Echo has said its last words: a pending fight begins. */
  static void after(ServerPlayer p) {
    var line = PENDING.remove(p.getUUID());
    if (line == null || !Hall.inHall(p) || !p.isAlive() || !(p.level() instanceof ServerLevel l)) return;
    var spec = Seat.ofLine(line);
    int pact = Noctis.get(p, "path");
    var at = new BlockPos(Hall.originX(pact), Hall.FLOOR + 1, 0);
    var boss = Dread.spawn(l, at, spec.kind(), p);
    if (boss == null) return;
    var tag = boss.getPersistentData();
    tag.putInt(Seat.SEAT, 1);
    tag.putInt(TAG, 1);
    tag.putString(OWNER, p.getUUID().toString());
    boss.setInvulnerable(false);
    boss.bar().setVisible(true);
    Noctis.data(p).putLong(UNTIL, l.getGameTime() + FIGHT_TICKS);
    FIGHTS.put(p.getUUID(), boss.getUUID());
    Noctis.say(p, T.tr("§cThe Echo steps down from its altar and the Hall stops protecting you. It will not stop until one of you is gone."));
  }

  /** The Echo fell (called from {@link Seat#fell}): the oath is broken for good and the rule of the Hall is whole again. */
  static void fell(Dread.Boss b, ServerLevel l) {
    if (b.getPersistentData().getIntOr(TAG, 0) != 1) return;
    var owner = owner(b, l);
    if (owner == null) return;
    FIGHTS.remove(owner.getUUID());
    Noctis.data(owner).remove(UNTIL);
    Noctis.data(owner).putInt(ORPHANED, 1);
    Noctis.say(owner, T.tr("§4You struck down the Elder you swore to. The oath is broken for good: the Echo will never speak to you again, and the scholars of the line will not teach you."));
  }

  private static ServerPlayer owner(Dread.Boss b, ServerLevel l) {
    try {
      return l.getServer().getPlayerList().getPlayer(UUID.fromString(b.getPersistentData().getStringOr(OWNER, "")));
    } catch (IllegalArgumentException e) {
      return null;
    }
  }

  private static void betray(ServerLevel l, ServerPlayer p, Seat.Spec s) {
    if (!Compact.award(p, s.line(), Compact.STOLEN)) return;
    var d = Nemesis.data(l.getServer());
    long now = Nemesis.clock(d, l.getGameTime());
    if (!s.charted()) {
      // a lodge has no Prince and no chart: the Echo is deaf, and that is the whole of it
      Noctis.data(p).putLong(DEAF, l.getGameTime() + DEAF_TICKS);
      Noctis.say(p, T.tr("§7The Echo is deaf to you for seven days."));
      return;
    }
    if (d.elder[s.faction()] == Seat.ALIVE) {
      d.elder[s.faction()] = Seat.ROBBED;
      d.elderAt[s.faction()] = now;
      d.log(now, Chron.ELDER_ROBBED, s.faction(), Seat.shortName(s), p.getPlainTextName(), 0);
    }
    var prince = Seat.best(d, s.faction(), 6);
    if (prince != null) {
      Nemesis.remember(prince, Mem.BETRAYED, p.getUUID(), now, p.blockPosition().asLong());
      prince.bounty += 300;
    }
    Noctis.data(p).putLong(DEAF, l.getGameTime() + DEAF_TICKS);
    WorldBrain.get(l.getServer()).adjustEsteem(p.getUUID(), p.getPlainTextName(), s.faction(), -30, Quests.clock(l.getServer()));
    d.setDirty();
    Noctis.say(p, T.tr("§7The Echo is deaf to you for seven days. The Prince of the House has been told who knew."));
  }

  private static void befriend(ServerLevel l, ServerPlayer p, Seat.Spec s) {
    if (!Compact.award(p, s.line(), Compact.GIVEN)) return;
    Seat.gave(l, p, s);
    var srv = l.getServer();
    if (s.charted()) WorldBrain.get(srv).adjustEsteem(p.getUUID(), p.getPlainTextName(), s.faction(), 25, Quests.clock(srv));
    Noctis.say(p, T.tr("§6The Echo is a portrait now. It does not speak and it does not mind. The House has no living Elder, and you are the head of your own blood."));
  }

  // ------------------------------------------------------------------ the Corona

  /**
   * The fourth Tessera is held, however it came: the Corona is whole. The ending is read from how the four were got (two or more
   * Slain: the Tyrant; else two or more Stolen: the Hidden Hand; else the Concord) and the story of the vampire is told to its end.
   * Once.
   */
  static void corona(ServerPlayer p) {
    int pact = Noctis.get(p, "path");
    if (pact < 1 || pact > 3 || Noctis.data(p).getIntOr(ENDING, 0) != 0) return;
    int slain = 0, stolen = 0, given = 0;
    for (int k : Bloodline.linesOf(pact)) {
      switch (Compact.how(p, k)) {
        case Compact.SLAIN -> slain++;
        case Compact.STOLEN -> stolen++;
        case Compact.GIVEN -> given++;
        default -> {
          return;
        }
      }
    }
    int ending = slain >= 2 ? TYRANT : stolen >= 2 ? HIDDEN_HAND : CONCORD;
    Noctis.data(p).putInt(ENDING, ending);
    Quests.setFlag(p, "compact_" + new String[] {"", "vampire", "wolf", "hunter"}[pact] + "_done");
    p.level().playSound(null, p.blockPosition(), Sounds.get("rite.complete"), SoundSource.PLAYERS, 1.6f, .6f);
    Noctis.say(p, T.tr("§6The Corona is whole. The Tesserae burn in their sockets, and the Hall of Oaths is quiet in the way a finished sentence is quiet. The inlay at the crossing is warm under your boots."));
    Noctis.say(p, T.tr("§6Your name in the chronicle is %s.", ending(ending)));
    Web.gainXp(p, (int) Math.round(Web.need(Web.level(p)) * Web.BOSS_SHARE));
  }

  static net.minecraft.network.chat.Component ending(int ending) {
    return switch (ending) {
      case TYRANT -> T.tr("the Tyrant");
      case HIDDEN_HAND -> T.tr("the Hidden Hand");
      default -> T.tr("the Concord");
    };
  }

  // ------------------------------------------------------------------ upkeep

  /** A fight whose owner left the Hall, died or logged out is over: the Echo goes home and the rule of the Hall is whole. */
  static void tick(ServerTickEvent.Post e) {
    if (FIGHTS.isEmpty() || e.getServer().getTickCount() % 40 != 0) return;
    var hall = e.getServer().getLevel(Hall.KEY);
    for (var it = FIGHTS.entrySet().iterator(); it.hasNext(); ) {
      var en = it.next();
      var owner = e.getServer().getPlayerList().getPlayer(en.getKey());
      var boss = hall == null ? null : hall.getEntity(en.getValue());
      boolean over = boss == null || !boss.isAlive() || owner == null || !owner.isAlive() || owner.level() != hall;
      if (!over) continue;
      if (boss != null && boss.isAlive()) boss.discard();
      if (owner != null) Noctis.data(owner).remove(UNTIL);
      it.remove();
    }
  }
}
