package br.noctis;

import br.noctis.NemesisData.Mem;
import br.noctis.NemesisData.Rec;
import br.noctis.NemesisData.State;
import br.noctis.QuestData.Weight;
import java.util.List;
import java.util.UUID;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.network.chat.Component;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.sounds.SoundSource;
import net.minecraft.tags.DamageTypeTags;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.InteractionResult;
import net.minecraft.world.effect.MobEffects;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.neoforged.bus.api.EventPriority;
import net.neoforged.neoforge.common.NeoForge;
import net.neoforged.neoforge.event.entity.living.LivingDamageEvent;
import net.neoforged.neoforge.event.entity.living.LivingIncomingDamageEvent;
import net.neoforged.neoforge.event.entity.player.PlayerInteractEvent;
import net.neoforged.neoforge.event.tick.ServerTickEvent;

/**
 * What is done with a Nemesis that has lost (docs/NEMESIS.md phase 4). A body that a player brings to fifteen percent of its health
 * goes down on its knees instead of dying, once. The player then decides: execute it, let it go, humiliate it, bind it, or make it
 * theirs. {@link #resolve} changes the record and nothing else, so the tests can run every verb without a world; {@link #perform}
 * is the same verb with the body, the items, the decision log and the ripples.
 */
final class NemesisVerbs {
  private NemesisVerbs() {}

  static final String DOWN = "noctisNemDown", VICTOR = "noctisNemVictor", SPENT = "noctisNemSpent", ALLY = "noctisNemAlly", ALLY_UNTIL = "noctisNemAllyUntil";
  static final float FALLS_AT = .15f;
  /** How long a Nemesis stays on its knees before it gets up and runs. */
  static final long KNEEL = 1200, ALLY_LIFE = 2400;

  enum Verb {
    EXECUTE,
    SPARE,
    HUMILIATE,
    CAPTURE,
    TURN,
    RANSOM,
    INTERROGATE,
    DISMISS
  }

  static void init() {
    var bus = NeoForge.EVENT_BUS;
    bus.addListener(EventPriority.LOWEST, NemesisVerbs::fall);
    bus.addListener(EventPriority.HIGH, NemesisVerbs::guard);
    bus.addListener(EventPriority.HIGH, NemesisVerbs::friendly);
    bus.addListener(NemesisVerbs::interact);
    bus.addListener(net.neoforged.neoforge.event.tick.ServerTickEvent.Post.class, Perf.w("NemesisVerbs.daily", NemesisVerbs::daily));
    bus.addListener(EventPriority.HIGHEST, NemesisVerbs::beatenBack);
  }

  /** How long an ally that was beaten back stays out of reach. */
  static final long ALLY_REST = 3 * Nemesis.DAY;

  /** An ally that would die fighting for its player leaves the field instead. Only another player's hand, or the verb, can end it. */
  static void beatenBack(net.neoforged.neoforge.event.entity.living.LivingDeathEvent e) {
    if (!Nemesis.enabled() || !(e.getEntity() instanceof Mob m) || !(m.level() instanceof ServerLevel l)) return;
    String held = m.getPersistentData().getStringOr(ALLY, "");
    if (held.isEmpty()) return;
    var owner = NemesisData.uuid(held);
    if (owner == null || e.getSource().getEntity() instanceof ServerPlayer by && !by.getUUID().equals(owner)) return;
    var d = Nemesis.data(l.getServer());
    var n = Nemesis.bodyOf(d, m);
    if (n == null || n.state == State.DEAD) return;
    e.setCanceled(true);
    m.setHealth(1);
    long now = Nemesis.clock(d, l.getGameTime());
    Nemesis.scar(n);
    NemesisLife.mistreated(n, 4);
    if (n.state != State.EXILED) {
      n.state = State.WOUNDED;
      n.until = now + ALLY_REST;
    }
    n.summoned = now + ALLY_REST - Nemesis.DAY;
    Nemesis.FIGHTS.values().removeIf(x -> x.mob().equals(m.getUUID()));
    d.setDirty();
    var p = l.getServer().getPlayerList().getPlayer(owner);
    if (p != null) Noctis.say(p, T.tr("§6%s was beaten back while fighting for you. They are wounded, and cannot answer your call for three days.", NemesisBody.title(n)));
    NemesisBody.vanish(l, m);
  }

  static boolean downed(Mob m) {
    return m.getPersistentData().getLongOr(DOWN, 0) > 0;
  }

  // ------------------------------------------------------------------ going down

  /** The blow that would take a Nemesis under fifteen percent puts it on its knees instead. */
  static void fall(LivingDamageEvent.Pre e) {
    if (!Nemesis.enabled() || !(e.getEntity() instanceof Mob m) || !(m.level() instanceof ServerLevel l)) return;
    if (!(e.getSource().getEntity() instanceof ServerPlayer p) || e.getSource().is(DamageTypeTags.BYPASSES_INVULNERABILITY)) return;
    var tag = m.getPersistentData();
    if (tag.getStringOr(NemesisBody.TAG, "").isEmpty() || tag.getIntOr(SPENT, 0) == 1 || RaidForces.unit(m) || tag.contains(ALLY)) return;
    float floor = m.getMaxHealth() * FALLS_AT;
    if (m.getHealth() - e.getNewDamage() > floor) return;
    var held = NemesisBody.LIVE.get(m.getUUID());
    if (held != null && held.duel == 2) return;
    var d = Nemesis.data(l.getServer());
    var n = Nemesis.bodyOf(d, m);
    if (n == null || n.state == State.DEAD) return;
    e.setNewDamage(Math.max(0, m.getHealth() - m.getMaxHealth() * .1f));
    down(l, m, n, p);
  }

  static void down(ServerLevel l, Mob m, Rec n, ServerPlayer p) {
    var tag = m.getPersistentData();
    tag.putLong(DOWN, Math.max(1, l.getGameTime()));
    tag.putString(VICTOR, p.getUUID().toString());
    tag.putInt(SPENT, 1);
    m.setNoAi(true);
    m.setTarget(null);
    m.clearFire();
    m.removeAllEffects();
    m.setGlowingTag(true);
    // whatever it called to its side goes with the fight, so that the choice can be made in peace
    var lv = NemesisBody.LIVE.get(m.getUUID());
    if (lv != null) {
      for (var id : lv.minions) if (l.getEntity(id) instanceof Mob minion) minion.discard();
      lv.minions.clear();
    }
    var d = Nemesis.data(l.getServer());
    Nemesis.know(n, p.getUUID(), 2);
    Nemesis.seen(n, WorldBrain.get(l).dim(l.dimension().identifier()), m.blockPosition().asLong(), Nemesis.clock(d, l.getGameTime()));
    d.setDirty();
    Nemesis.FIGHTS.values().removeIf(x -> x.mob().equals(m.getUUID()));
    l.playSound(null, m.getX(), m.getY(), m.getZ(), Sounds.get("nemesis.fall"), SoundSource.HOSTILE, 1.4f, 1);
    Noctis.say(p, T.tr("§6%s is beaten and on their knees. Press %s on them to decide what happens next.", NemesisBody.title(n), Component.keybind("key.use")));
    NemesisQuirks.hint(p);
  }

  /** Nothing touches a Nemesis on its knees: the choice is made in words. */
  static void guard(LivingIncomingDamageEvent e) {
    if (!(e.getEntity() instanceof Mob m) || m.level().isClientSide() || !downed(m)) return;
    if (e.getSource().is(DamageTypeTags.BYPASSES_INVULNERABILITY)) return;
    e.setCanceled(true);
  }

  static void interact(PlayerInteractEvent.EntityInteract e) {
    if (!(e.getEntity() instanceof ServerPlayer p) || !(e.getTarget() instanceof Mob m) || e.getHand() != InteractionHand.MAIN_HAND || !downed(m)) return;
    e.setCanceled(true);
    e.setCancellationResult(InteractionResult.SUCCESS);
    var tag = m.getPersistentData();
    if (!p.getUUID().toString().equals(tag.getStringOr(VICTOR, ""))) {
      p.sendOverlayMessage(T.tr("This one is not yours to judge."));
      return;
    }
    var n = Nemesis.bodyOf(Nemesis.data(((ServerLevel) p.level()).getServer()), m);
    if (n != null) NemesisTalk.judge(p, m, n);
  }

  /** Twice a second while a body kneels: after a minute with nobody talking to it, it gets up and is gone. */
  static void tickDowned(ServerLevel l, Mob m, Rec n, long gt) {
    if (gt % 20 < 10) l.sendParticles(ParticleTypes.DAMAGE_INDICATOR, m.getX(), m.getY() + m.getBbHeight() + .2, m.getZ(), 1, .2, .1, .2, .02);
    if (NemesisTalk.holds(m)) {
      m.getPersistentData().putLong(DOWN, gt);
      return;
    }
    if (gt - m.getPersistentData().getLongOr(DOWN, gt) < KNEEL) return;
    if (NemesisQuirks.is(n, 2, 6)) {
      // oath-sworn: it does not get up, however long it is left
      NemesisQuirks.caught(l, NemesisData.uuid(m.getPersistentData().getStringOr(VICTOR, "")), n, 6);
      m.getPersistentData().putLong(DOWN, gt);
      return;
    }
    var d = Nemesis.data(l.getServer());
    escape(n, Nemesis.clock(d, gt));
    d.setDirty();
    var p = l.getServer().getPlayerList().getPlayer(NemesisData.uuid(m.getPersistentData().getStringOr(VICTOR, "")));
    if (p != null) Noctis.say(p, T.tr("§7You waited too long. %s is gone.", NemesisBody.title(n)));
    NemesisBody.vanish(l, m);
  }

  /** It got away on its own: a scar, some fear, a day out of sight. */
  static void escape(Rec n, long now) {
    if (n.state == State.DEAD) return;
    Nemesis.scar(n);
    n.fear = Math.min(100, n.fear + 10);
    n.state = State.HIDING;
    n.until = now + Nemesis.DAY;
  }

  // ------------------------------------------------------------------ the verbs

  static int turnLevel(Rec n) {
    return 8 + 3 * n.rank;
  }

  /** Why this Nemesis cannot be made the player's, or null when it can. */
  static Component cannotTurn(ServerPlayer p, Rec n) {
    var why = cannotTurn(n, p.getUUID(), Noctis.get(p, "path"), Web.level(p));
    if (why != null || p.isCreative()) return why;
    // one at Blood Level 1, two from 20, three from 35 (NemesisLife.maxRecruits)
    var d = Nemesis.data(Quests.server(p));
    int cap = NemesisLife.maxRecruits(Web.level(p));
    if (!p.getUUID().equals(n.turned) && NemesisLife.recruits(d, p.getUUID()) >= cap)
      return cap >= 3 ? T.tr("You already hold three, the most any will is able to keep.") : T.tr("You already hold %s. Another at Blood Level %s.", cap, cap == 1 ? 20 : 35);
    return null;
  }

  static Component cannotTurn(Rec n, UUID player, int path, int level) {
    if (path == 0) return T.tr("Only someone with a pact can hold an oath like this.");
    if (n.rank >= Nemesis.MAX_RANK) return T.tr("Nobody owns the head of a clan.");
    if (n.bloc() == 2 && NemesisBody.has(n, 6)) return T.tr("Oath-sworn. They would die first.");
    if (NemesisBody.remembers(n, player, Mem.BETRAYED)) return T.tr("You have betrayed them once already.");
    if (n.knowledge(player) < 2) return T.tr("You do not know them well enough to find the lever.");
    if (level < turnLevel(n)) return T.tr("A will like this takes Blood Level %s.", turnLevel(n));
    return null;
  }

  /** Who a Nemesis that is driven out of its clan would go to: the last player who let it live or did it a kindness. */
  static UUID refuge(Rec n) {
    UUID out = null;
    for (var m : n.memory) {
      if (m.player == null) continue;
      if (m.kind == Mem.SPARED || m.kind == Mem.FAVOUR) out = m.player;
      else if (m.player.equals(out) && (m.kind == Mem.HUMILIATED || m.kind == Mem.BETRAYED)) out = null;
    }
    return out;
  }

  static int ransomSilver(Rec n) {
    return 4 * n.rank;
  }

  /**
   * What a verb does to the record, and only to the record. Returns false when the verb does not apply to the state the record is
   * in (a dead Nemesis, a ransom for one that is not held, an interrogation by somebody who is not the captor).
   */
  static boolean resolve(NemesisData d, Rec n, Verb v, UUID player, String pname, long now, long pos) {
    if (n.state == State.DEAD) return false;
    switch (v) {
      case EXECUTE -> {
        n.captor = null;
        n.turned = null;
        n.defect = null;
        Mole.end(n);
        Nemesis.playerWon(d, n, player, pname, now, pos, n.seenDim);
      }
      case SPARE -> {
        n.captor = null;
        n.defect = null;
        n.state = State.WOUNDED;
        n.until = now + 2 * Nemesis.DAY;
        n.fear = Math.min(100, n.fear + 15);
        Nemesis.remember(n, Mem.SPARED, player, now, pos);
        Nemesis.know(n, player, 3);
      }
      case HUMILIATE -> {
        n.captor = null;
        n.defect = null;
        if (n.rank > 1) Nemesis.promote(d, n, n.rank - 1, now, false);
        Nemesis.scar(n);
        n.xp = Math.min(n.xp, Nemesis.XP[n.rank]);
        n.state = State.WOUNDED;
        n.until = now + 3 * Nemesis.DAY;
        n.fear = Math.min(100, n.fear + 30);
        Nemesis.remember(n, Mem.HUMILIATED, player, now, pos);
        Nemesis.know(n, player, 3);
        Mole.shaken(d, n.faction, player, 6);
        d.pend |= 1 << n.faction;
      }
      case CAPTURE -> {
        if (n.state == State.CAPTIVE) return false;
        Nemesis.unlink(d, n);
        n.state = State.CAPTIVE;
        n.captor = player;
        n.defect = null;
        n.until = now;
        Nemesis.know(n, player, 2);
        Mole.shaken(d, n.faction, player, 6);
      }
      case TURN -> {
        n.captor = null;
        n.defect = null;
        if (n.state != State.EXILED) n.state = State.ALIVE;
        n.turned = player;
        Mole.begin(n);
        n.fear = 0;
        n.memory.removeIf(x -> player.equals(x.player) && x.kind != Mem.FAVOUR);
        Nemesis.remember(n, Mem.FAVOUR, player, now, pos);
        Nemesis.know(n, player, 3);
      }
      case RANSOM -> {
        if (!player.equals(n.captor)) return false;
        n.captor = null;
        n.state = State.WOUNDED;
        n.until = now + 2 * Nemesis.DAY;
        Nemesis.remember(n, Mem.SPARED, player, now, pos);
        Nemesis.know(n, player, 3);
      }
      case INTERROGATE -> {
        if (!player.equals(n.captor) && !player.equals(n.turned)) return false;
        Nemesis.know(n, player, 3);
        var rival = d.get(n.rival);
        if (rival != null) Nemesis.know(rival, player, 2);
        for (var o : d.fac[n.faction]) if (o.rank == n.rank + 1 && o.state.seated()) Nemesis.know(o, player, 1);
      }
      case DISMISS -> {
        if (n.state != State.EXILED) Nemesis.exile(d, n, now);
        n.defect = null;
        n.turned = null;
        Mole.end(n);
      }
    }
    d.pend |= 1 << n.faction;
    d.setDirty();
    return true;
  }

  private static Weight weight(Verb v) {
    return switch (v) {
      case EXECUTE, TURN -> Weight.DEFINING;
      case INTERROGATE -> Weight.MINOR;
      default -> Weight.MAJOR;
    };
  }

  private static int conscience(Verb v) {
    return switch (v) {
      case EXECUTE, HUMILIATE -> 1;
      case SPARE -> -1;
      default -> 0;
    };
  }

  /**
   * A player does a verb to a Nemesis, with everything that goes with it. {@code body} may be null (a captive is judged from the
   * Clans screen). {@code scene} is true when a written scene led here: the scene has already moved the conscience, paid its
   * items and scheduled its ripples, so only the record and the body are touched.
   */
  static boolean perform(ServerPlayer p, Rec n, Verb v, Mob body, boolean scene) {
    var l = (ServerLevel) p.level();
    MinecraftServer s = l.getServer();
    var d = Nemesis.data(s);
    long now = Nemesis.clock(d, l.getGameTime());
    long pos = (body != null ? body.blockPosition() : p.blockPosition()).asLong();
    if (n.state == State.DEAD) return false;
    if (v == Verb.CAPTURE && !p.isCreative() && Quests.count(p, "minecraft:lead") < 1) return false;
    if (v == Verb.TURN && !scene && cannotTurn(p, n) != null) return false;
    if (body != null) NemesisScenes.duelEnded(p, n, NemesisBody.LIVE.get(body.getUUID()), v);

    if (v == Verb.EXECUTE) {
      n.captor = null;
      n.turned = null;
      n.defect = null;
      Nemesis.won(s, l, p, n, body != null ? body.blockPosition() : p.blockPosition(), now);
      NemesisQuirks.fellTo(l, p, n, body != null ? body.blockPosition() : p.blockPosition());
    } else if (!resolve(d, n, v, p.getUUID(), p.getPlainTextName(), now, pos)) return false;

    if (!scene) {
      int c = conscience(v);
      var ripples = v == Verb.SPARE ? List.of(new Quests.Fx.Spec(5, "nemesis_returns")) : v == Verb.HUMILIATE ? List.of(new Quests.Fx.Spec(6, "nemesis_returns")) : List.<Quests.Fx.Spec>of();
      var fx = new Quests.Fx(c, List.of(), List.of(), n.faction, 0, v == Verb.EXECUTE ? 4 : v == Verb.SPARE ? -4 : 0, ripples);
      if (weight(v) != Weight.MINOR) Quests.decide(p, null, "nemesis." + v.name().toLowerCase(java.util.Locale.ROOT) + "." + n.id + "." + now, v.name(), weight(v), fx);
      if (v == Verb.RANSOM) {
        Quests.give(p, new ItemStack(Foundry.item("silver_ingot"), ransomSilver(n)));
        WorldBrain.get(s).shiftGrudge(p.getUUID(), p.getPlainTextName(), n.faction, -6, l.getGameTime());
      }
    }
    if (v == Verb.CAPTURE && !p.isCreative()) Quests.take(p, "minecraft:lead", 1);

    var name = NemesisBody.title(n);
    Component told =
        switch (v) {
          case EXECUTE -> null;
          case SPARE -> T.tr("§7%s gets up slowly, and does not look back until the trees.", name);
          case HUMILIATE -> T.tr("§7%s leaves without their rank. They will want it back from you.", name);
          case CAPTURE -> T.tr("§6%s is your prisoner. Open the map (%s) and choose Factions to question or ransom them.", name, net.minecraft.network.chat.Component.keybind("key.noctis.map"));
          case TURN -> T.tr("§6%s is yours now. They will send word, and come when you call them from the Factions screen (map, %s).", name, net.minecraft.network.chat.Component.keybind("key.noctis.map"));
          case RANSOM -> T.tr("§6%s of silver changes hands, and a door is left open.", ransomSilver(n));
          case INTERROGATE -> T.tr("§6%s talks. Their file in the Clans screen is complete.", name);
          case DISMISS -> T.tr("§7%s walks out of both your life and their clan's.", name);
        };
    if (told != null) Noctis.say(p, told);
    if (body == null) body = NemesisBody.find(s, n);
    if (body != null) {
      var bl = (ServerLevel) body.level();
      if (v == Verb.EXECUTE) {
        bl.sendParticles(ParticleTypes.SOUL, body.getX(), body.getY() + 1, body.getZ(), 30, .35, .7, .35, .03);
        drop(bl, body, n);
        body.getPersistentData().remove(NemesisBody.TAG);
        NemesisBody.LIVE.remove(body.getUUID());
        body.getPersistentData().remove(DOWN);
        body.discard();
      } else {
        body.getPersistentData().remove(DOWN);
        NemesisBody.vanish(bl, body);
      }
    } else if (v == Verb.EXECUTE) Quests.give(p, NemesisBody.trophy(n));
    d.setDirty();
    return true;
  }

  private static void drop(ServerLevel l, Mob body, Rec n) {
    var e = new net.minecraft.world.entity.item.ItemEntity(l, body.getX(), body.getY() + .5, body.getZ(), NemesisBody.trophy(n));
    e.setUnlimitedLifetime();
    l.addFreshEntity(e);
  }

  // ------------------------------------------------------------------ the ones that are yours

  static boolean summonReady(Rec n, long now) {
    return n.turned != null && n.state != State.DEAD && n.state != State.CAPTIVE && n.state != State.WOUNDED && (n.summoned == 0 || now - n.summoned >= Nemesis.DAY);
  }

  /** A turned Nemesis comes to fight beside its player for two minutes, once a day. Returns its body, or null. */
  static Mob summon(ServerPlayer p, Rec n) {
    var l = (ServerLevel) p.level();
    var d = Nemesis.data(l.getServer());
    long now = Nemesis.clock(d, l.getGameTime());
    if (!p.getUUID().equals(n.turned) || !summonReady(n, now) || NemesisBody.find(l.getServer(), n) != null) return null;
    var at = RaidForces.spot(l, p.blockPosition(), l.getRandom().nextDouble() * Math.PI * 2, 4, 0);
    if (at == null) at = p.blockPosition();
    var m = NemesisBody.spawn(l, n, at);
    if (m == null) return null;
    var tag = m.getPersistentData();
    tag.putString(ALLY, p.getUUID().toString());
    tag.putLong(ALLY_UNTIL, l.getGameTime() + ALLY_LIFE);
    tag.putInt(SPENT, 1);
    if (n.summoned > 0 && now - n.summoned < Nemesis.DAY) NemesisLife.mistreated(n, 3);
    n.summoned = now;
    d.setDirty();
    Noctis.say(p, T.tr("§6%s answers your call.", NemesisBody.title(n)));
    return m;
  }

  static void tickAlly(ServerLevel l, Mob m, UUID owner, long gt) {
    var p = l.getServer().getPlayerList().getPlayer(owner);
    if (p == null || p.level() != l || !p.isAlive() || gt >= m.getPersistentData().getLongOr(ALLY_UNTIL, 0) || m.distanceToSqr(p) > 96 * 96) {
      NemesisBody.vanish(l, m);
      return;
    }
    LivingEntity best = null;
    double bd = Double.MAX_VALUE;
    var hurt = p.getLastHurtByMob();
    var struck = p.getLastHurtMob();
    for (var o : l.getEntitiesOfClass(Mob.class, p.getBoundingBox().inflate(28), o -> o != m && o.isAlive())) {
      if (o.getTarget() != p && o != hurt && o != struck) continue;
      if (owner.toString().equals(o.getPersistentData().getStringOr(ALLY, ""))) continue;
      double dist = o.distanceToSqr(m);
      if (dist < bd) {
        bd = dist;
        best = o;
      }
    }
    m.setTarget(best);
    if (best == null && m.distanceToSqr(p) > 36) m.getNavigation().moveTo(p, 1.1);
    Noctis.buff(m, MobEffects.GLOWING, 30, 0);
  }

  /** An ally never hurts its player, nor its player it. */
  static void friendly(LivingIncomingDamageEvent e) {
    var victim = e.getEntity();
    var attacker = e.getSource().getEntity();
    if (victim instanceof Player && attacker instanceof Mob m && victim.getUUID().toString().equals(m.getPersistentData().getStringOr(ALLY, ""))) e.setCanceled(true);
    else if (attacker instanceof Player && victim instanceof Mob m && attacker.getUUID().toString().equals(m.getPersistentData().getStringOr(ALLY, ""))) e.setCanceled(true);
  }

  /**
   * Once a day for every turned Nemesis: its loyalty drifts, and it sends word, or is found out by its clan (3 to 11 percent by rank, plus
   * suspicion), or sells its master when the loyalty is gone. A Mole that is lost is exiled and runs to its player. Returns whether it was
   * lost, and {@link #sold} says how.
   */
  static boolean dayOf(NemesisData d, Rec n, long now, java.util.Random rng) {
    return mole(d, n, now, rng) != Mole.Day.KEPT;
  }

  static Mole.Day mole(NemesisData d, Rec n, long now, java.util.Random rng) {
    n.informed = now;
    var day = Mole.day(d, n, now, rng);
    if (day != Mole.Day.KEPT) {
      var owner = n.turned;
      n.turned = null;
      Mole.end(n);
      Nemesis.exile(d, n, now);
      n.defect = owner;
      return day;
    }
    var pool = new java.util.ArrayList<Rec>();
    for (var o : d.fac[n.faction]) if (o != n && o.state.seated() && o.knowledge(n.turned) < 3) pool.add(o);
    if (!pool.isEmpty()) {
      var o = pool.get(rng.nextInt(pool.size()));
      Nemesis.know(o, n.turned, o.knowledge(n.turned) + 1);
    }
    d.setDirty();
    return day;
  }

  static void daily(ServerTickEvent.Post e) {
    if (!Nemesis.enabled()) return;
    var s = e.getServer();
    long gt = s.overworld().getGameTime();
    if (Math.floorMod(gt, 100) != 71) return;
    var d = Nemesis.data(s);
    long now = Nemesis.clock(d, gt);
    for (var list : d.fac)
      for (var n : new java.util.ArrayList<>(list)) {
        if (n.turned == null || n.state == State.DEAD) continue;
        var p = s.getPlayerList().getPlayer(n.turned);
        if (p == null) continue;
        // a raid on its player brings it without being asked
        var raids = Raids.book((ServerLevel) p.level());
        if (summonReady(n, now) && raids.underAttack(p.getUUID(), n.faction)) summon(p, n);
        if (now - n.informed < Nemesis.DAY) continue;
        if (n.informed == 0) {
          n.informed = now;
          continue;
        }
        var day = mole(d, n, now, d.rnd());
        if (day == Mole.Day.KEPT) {
          var work = NemesisLife.recruitDay(d, n, now, d.rnd());
          if (work != null) Noctis.say(p, Component.empty().append("§7").append(work));
          if (Mole.announced(n) < n.rank) {
            Mole.announce(n);
            Noctis.say(p, T.tr("§6A note under a stone: %s has taken the rank of %s. %s", NemesisBody.title(n), Nemesis.rankName(n.bloc(), n.rank), Mole.climb(d, n)));
          } else Noctis.say(p, T.tr("§7A note under a stone, in a hand you know: %s has sent word of its clan. Loyalty %s.", NemesisBody.title(n), n.loyalty));
          if (n.loyalty < 35) Noctis.say(p, T.tr("§e%s is growing cold. A supply of silver would warm them.", NemesisBody.title(n)));
        } else {
          boolean sold = day == Mole.Day.SOLD;
          Mole.exposed(s, d, p, n, sold, now);
          Noctis.say(p, sold ? T.tr("§c%s no longer believes in you, and has sold your name to its clan. They are looking for you.", NemesisBody.title(n)) : T.tr("§c%s has been found out. They are looking for you.", NemesisBody.title(n)));
        }
      }
  }
}
