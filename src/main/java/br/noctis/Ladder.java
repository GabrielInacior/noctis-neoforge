package br.noctis;

import br.noctis.WorldBrain.Cause;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.UUID;
import net.minecraft.core.BlockPos;
import net.minecraft.core.component.DataComponents;
import net.minecraft.network.chat.Component;
import net.minecraft.network.chat.Style;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.sounds.SoundSource;
import net.minecraft.world.Difficulty;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.EntitySpawnReason;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.entity.raid.Raider;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.item.component.ItemLore;
import net.neoforged.neoforge.common.NeoForge;
import net.neoforged.neoforge.event.entity.EntityJoinLevelEvent;
import net.neoforged.neoforge.event.entity.living.LivingDamageEvent;
import net.neoforged.neoforge.event.entity.living.LivingDeathEvent;
import net.neoforged.neoforge.event.entity.player.PlayerContainerEvent;
import net.neoforged.neoforge.event.tick.PlayerTickEvent;

/**
 * The escalation ladder wired to the world (docs/FACTION_AI.md 4.8, build step 9a, first half): what the player does
 * becomes grudge and esteem in the {@link WorldBrain}, the rung of the ladder is announced to the player before it bites,
 * and each rung changes what the bodies do: prices, refusal of service, guards that challenge and then strike, and
 * hunters sent after a bounty.
 *
 * <p>The raids themselves (rung 5 and up) are not here. The planner will read {@link WorldBrain#raidPressure}, which
 * this class feeds through the grudge. Everything is server-thread only.
 *
 * <p>The pact flavours: vampire houses care for the Masquerade (a breach is also punished by their own elders) and send
 * an assassin by night; werewolf packs howl a warning at strangers on their ground, turn trespass into a grudge and send
 * a pack by night; the hunter Order attacks any shapeshifter on sight, serves a writ with the findings of its inquest
 * and sends bounty hunters at any hour.
 */
final class Ladder {
  private Ladder() {}

  /** What a player can do to a faction, the grudge it earns when seen and when not, and the esteem it costs. */
  enum Crime {
    ASSAULT(Cause.ASSAULT, 3, 1, -2),
    MURDER(Cause.KILLED_RESIDENT, 12, 4, -10),
    GUARD(Cause.KILLED_GUARD, 8, 3, -8),
    THEFT(Cause.THEFT, 4, 0, -3),
    FEEDING(Cause.FED_IN_PUBLIC, 10, 3, -6),
    BEAST(Cause.BEAST_SEEN, 5, 0, -2),
    TRESPASS(Cause.TRESPASS, 2, 0, 0),
    AIDED(Cause.AIDED_ENEMY, 3, 3, 0);
    final Cause cause;
    final int seen, unseen, esteem;

    Crime(Cause cause, int seen, int unseen, int esteem) {
      this.cause = cause;
      this.seen = seen;
      this.unseen = unseen;
      this.esteem = esteem;
    }
  }

  /** Cooldown in ticks between two bounty hunters of one faction, by rung (index 4 to 7). */
  static final int[] BOUNTY_COOLDOWN = {0, 0, 0, 0, 6000, 3600, 2400, 1200};
  static final int BOUNTY_LIFE = 9000;

  static final Map<UUID, long[]> NEXT_BOUNTY = new HashMap<>();
  static final Map<Long, Long> CHALLENGED = new HashMap<>();
  static final Map<UUID, Integer> OPEN = new HashMap<>();
  static final Map<UUID, long[]> WARNED = new HashMap<>();

  /** Every bounty hunter that is loaded, whoever they hunt and wherever they stand, so that the ones whose time is up can always be found and sent home. */
  static final List<Mob> HUNTING = new ArrayList<>();

  static void clear() {
    NEXT_BOUNTY.clear();
    CHALLENGED.clear();
    OPEN.clear();
    WARNED.clear();
    HUNTING.clear();
  }

  static void init() {
    var bus = NeoForge.EVENT_BUS;
    bus.addListener(Ladder::onJoin);
    bus.addListener(Ladder::onHurt);
    bus.addListener(Ladder::onDeath);
    bus.addListener(Ladder::onOpen);
    bus.addListener(Ladder::onClose);
    bus.addListener(net.neoforged.neoforge.event.tick.PlayerTickEvent.Post.class, Perf.w("Ladder.onTick", Ladder::onTick));
  }

  // ------------------------------------------------------------------ committing a deed

  /**
   * A player did something to a faction. Writes grudge (more when somebody saw it) and esteem, remembers why, lets the
   * rumour mill know when it was seen, lets the faction's enemies approve and its sworn allies resent a killing.
   * Returns the new grudge.
   */
  static int commit(ServerLevel l, ServerPlayer p, int faction, Crime c, BlockPos at, int witnesses, long now) {
    Peace.betray(l, p, faction, c, at, now);
    Territory.deed(l, p, faction, c, at, witnesses, now);
    var b = WorldBrain.get(l);
    int dim = b.dim(l.dimension().identifier());
    int amount = witnesses > 0 ? c.seen : c.unseen;
    int g = b.grudge(p.getUUID(), faction);
    if (amount > 0) g = b.addGrudge(p.getUUID(), p.getPlainTextName(), faction, amount, c.cause, dim, at.getX(), at.getZ(), witnesses, now);
    if (c.esteem != 0) b.adjustEsteem(p.getUUID(), p.getPlainTextName(), faction, c.esteem, now);
    if (witnesses > 0 && amount > 0) b.addRumour(c.cause, p.getPlainTextName(), amount * 4, dim, at.getX(), at.getZ(), now, 1 << faction);
    if (c == Crime.MURDER || c == Crime.GUARD || c == Crime.ASSAULT) {
      for (int x = 0; x < WorldBrain.F; x++) {
        if (x == faction) continue;
        int rel = b.relation(x, faction);
        if (rel <= -25) b.adjustEsteem(p.getUUID(), p.getPlainTextName(), x, rel <= -60 ? 4 : 2, now);
        else if (c == Crime.MURDER && witnesses > 0 && rel >= 60) b.addGrudge(p.getUUID(), p.getPlainTextName(), x, 3, c.cause, dim, at.getX(), at.getZ(), 0, now);
      }
    }
    return g;
  }

  /** A contract for one faction pleases it and angers the factions at war with it. */
  static void contractDone(ServerPlayer p, int faction, int rank) {
    if (!(p.level() instanceof ServerLevel l)) return;
    var b = WorldBrain.get(l);
    long now = l.getGameTime();
    int dim = b.dim(l.dimension().identifier());
    b.adjustEsteem(p.getUUID(), p.getPlainTextName(), faction, 6 + 2 * rank, now);
    for (int x = 0; x < WorldBrain.F; x++)
      if (x != faction && b.relation(x, faction) <= -60)
        b.addGrudge(p.getUUID(), p.getPlainTextName(), x, 2, Cause.AIDED_ENEMY, dim, p.getBlockX(), p.getBlockZ(), 0, now);
  }

  /** A trade done: a little esteem. */
  static void traded(ServerPlayer p, int faction) {
    if (!(p.level() instanceof ServerLevel l)) return;
    WorldBrain.get(l).adjustEsteem(p.getUUID(), p.getPlainTextName(), faction, 1, l.getGameTime());
  }

  // ------------------------------------------------------------------ the deeds, from the game's events

  /** A bounty hunter read back from a chunk: one whose time ran out while it was away leaves at once, the others are listed again. */
  static void onJoin(EntityJoinLevelEvent e) {
    if (!e.loadedFromDisk() || !(e.getLevel() instanceof ServerLevel l) || !(e.getEntity() instanceof Mob m) || m.getPersistentData().getIntOr("noctisBounty", 0) != 1) return;
    if (l.getGameTime() > m.getPersistentData().getLongOr("noctisBountyUntil", 0)) m.discard();
    else if (!HUNTING.contains(m)) HUNTING.add(m);
  }

  static void onHurt(LivingDamageEvent.Post e) {
    if (!(e.getEntity().level() instanceof ServerLevel l) || !(e.getSource().getEntity() instanceof ServerPlayer p) || !Config.brain()) return;
    if (e.getEntity() instanceof Denizens.Denizen d && d.isAlive()) assault(l, p, d, l.getGameTime());
  }

  /** A resident was hit: the victim and anybody who saw it remember, the settlement sounds the alarm, the faction hears. Repeated blows within half a minute are one offence. */
  static void assault(ServerLevel l, ServerPlayer p, Denizens.Denizen victim, long now) {
    var m = victim.mind;
    var b = WorldBrain.get(l);
    var s = m.settlement == null ? null : b.settlements.get(m.settlement);
    boolean fresh = m.remember(NpcBrain.Mem.HARMED, p.getUUID(), now, 20);
    m.fear = Math.max(m.fear, 90);
    if (!fresh) return;
    int seen = NpcBrain.witness(l, s, p, victim.blockPosition(), NpcBrain.Mem.HARMED, 20, now);
    if (s != null) NpcBrain.raise(l, s, NpcBrain.Alarm.CRIME, p.blockPosition(), p.getUUID(), now);
    commit(l, p, victim.faction(), Crime.ASSAULT, victim.blockPosition(), seen, now);
  }

  /** A townsperson was struck: whoever of the town saw it takes it as they would the blow on a resident. */
  static void assaultFolk(ServerLevel l, ServerPlayer p, TownFolk victim, long now) {
    var b = WorldBrain.get(l);
    var s = victim.settlement == null ? null : b.settlements.get(victim.settlement);
    // repeated blows within half a minute are one offence
    if (now - victim.struck < 600 && victim.struck > 0) return;
    victim.struck = now;
    int seen = 1 + NpcBrain.witness(l, s, p, victim.blockPosition(), NpcBrain.Mem.HARMED, 20, now);
    if (s != null) NpcBrain.raise(l, s, NpcBrain.Alarm.CRIME, p.blockPosition(), p.getUUID(), now);
    commit(l, p, victim.faction(), Crime.ASSAULT, victim.blockPosition(), seen, now);
  }

  static void killedFolk(ServerLevel l, ServerPlayer p, TownFolk dead, long now) {
    var b = WorldBrain.get(l);
    var s = dead.settlement == null ? null : b.settlements.get(dead.settlement);
    int seen = NpcBrain.witness(l, s, p, dead.blockPosition(), NpcBrain.Mem.CRIME, 60, now);
    if (s != null) NpcBrain.raise(l, s, NpcBrain.Alarm.CRIME, p.blockPosition(), p.getUUID(), now);
    commit(l, p, dead.faction(), Crime.MURDER, dead.blockPosition(), seen, now);
  }

  static void onDeath(LivingDeathEvent e) {
    if (!(e.getEntity().level() instanceof ServerLevel l) || !(e.getSource().getEntity() instanceof ServerPlayer p) || !Config.brain()) return;
    killed(l, p, e.getEntity(), l.getGameTime());
  }

  /** A resident or a guard died at a player's hands: the faction hears, the witnesses remember. Bounty hunters and anything else are ignored. */
  static void killed(ServerLevel l, ServerPlayer p, net.minecraft.world.entity.LivingEntity dead, long now) {
    var b = WorldBrain.get(l);
    if (dead instanceof Denizens.Denizen d) {
      var s = d.mind.settlement == null ? null : b.settlements.get(d.mind.settlement);
      int seen = NpcBrain.witness(l, s, p, d.blockPosition(), NpcBrain.Mem.CRIME, 60, now);
      if (s != null) NpcBrain.raise(l, s, NpcBrain.Alarm.CRIME, p.blockPosition(), p.getUUID(), now);
      commit(l, p, d.faction(), Crime.MURDER, d.blockPosition(), seen, now);
    } else if (dead instanceof Raider r && NpcBrain.isGuard(r) && r.getPersistentData().getIntOr("noctisBounty", 0) == 0) {
      int f = Math.max(0, NpcBrain.guardFaction(r));
      var site = NpcBrain.guardSettlement(r);
      var s = site == null ? null : b.settlements.get(site);
      int seen = NpcBrain.witness(l, s, p, r.blockPosition(), NpcBrain.Mem.CRIME, 40, now);
      if (s != null) NpcBrain.raise(l, s, NpcBrain.Alarm.CRIME, p.blockPosition(), p.getUUID(), now);
      commit(l, p, f, Crime.GUARD, r.blockPosition(), seen, now);
    }
  }

  /** Opening a chest in a settlement remembers how much was in it; closing it with less is theft if anybody saw. */
  static void onOpen(PlayerContainerEvent.Open e) {
    if (e.getEntity() instanceof ServerPlayer p && Config.brain()) OPEN.put(p.getUUID(), held(e.getContainer()));
  }

  static void onClose(PlayerContainerEvent.Close e) {
    if (!(e.getEntity() instanceof ServerPlayer p) || !(p.level() instanceof ServerLevel l) || !Config.brain()) return;
    var before = OPEN.remove(p.getUUID());
    if (before != null && held(e.getContainer()) < before) looted(l, p, l.getGameTime());
  }

  /** Items in the container part of a menu (not the player's own slots). */
  static int held(net.minecraft.world.inventory.AbstractContainerMenu menu) {
    int n = 0;
    for (var slot : menu.slots) if (!(slot.container instanceof net.minecraft.world.entity.player.Inventory)) n += slot.getItem().getCount();
    return n;
  }

  /** Took something from a container: theft when it happened in a settlement whose faction does not trust the player and a resident saw. */
  static void looted(ServerLevel l, ServerPlayer p, long now) {
    var b = WorldBrain.get(l);
    var s = b.within(l.dimension().identifier(), p.getBlockX(), p.getBlockZ(), 6, -1);
    if (s == null || b.esteem(p.getUUID(), s.faction) >= 50) return;
    int seen = NpcBrain.witness(l, s, p, p.blockPosition(), NpcBrain.Mem.CRIME, 20, now);
    if (seen == 0) return;
    NpcBrain.raise(l, s, NpcBrain.Alarm.CRIME, p.blockPosition(), p.getUUID(), now);
    commit(l, p, s.faction, Crime.THEFT, p.blockPosition(), seen, now);
  }

  /**
   * The Masquerade: a vampire or werewolf fed, or changed, with residents looking. Each faction that saw takes it by its
   * pact: the hunters fear a breach most, the packs little, the vampire houses punish the breaker themselves (it is their
   * secret too). Called by the Veil after its own mortals have been counted.
   */
  static void masquerade(ServerPlayer p, boolean feeding) {
    if (!(p.level() instanceof ServerLevel l) || !Config.brain()) return;
    long now = l.getGameTime();
    var seen = l.getEntitiesOfClass(Denizens.Denizen.class, p.getBoundingBox().inflate(12), d -> d.isAlive() && !d.isSleeping() && d.hasLineOfSight(p));
    if (seen.isEmpty()) return;
    int[] count = new int[WorldBrain.F];
    for (var d : seen) {
      count[d.faction()]++;
      d.mind.remember(feeding ? NpcBrain.Mem.FEEDING : NpcBrain.Mem.FORM, p.getUUID(), now, feeding ? 40 : 20);
      d.mind.fear = Math.max(d.mind.fear, feeding ? 85 : 50);
    }
    var b = WorldBrain.get(l);
    for (int f = 0; f < WorldBrain.F; f++) {
      if (count[f] == 0) continue;
      int bloc = WorldBrain.bloc(f);
      var s = b.within(l.dimension().identifier(), p.getBlockX(), p.getBlockZ(), 24, f);
      if (feeding) {
        // percent of the full grudge: hunters 100, packs 50, vampire houses 60 and their elders' displeasure on top
        int pct = bloc == 2 ? 100 : bloc == 1 ? 50 : 60;
        int amount = Crime.FEEDING.seen * pct / 100;
        b.addGrudge(p.getUUID(), p.getPlainTextName(), f, amount, Cause.FED_IN_PUBLIC, b.dim(l.dimension().identifier()), p.getBlockX(), p.getBlockZ(), count[f], now);
        b.adjustEsteem(p.getUUID(), p.getPlainTextName(), f, Crime.FEEDING.esteem * (bloc == 0 ? 2 : 1), now);
        b.addRumour(Cause.FED_IN_PUBLIC, p.getPlainTextName(), amount * 4, b.dim(l.dimension().identifier()), p.getBlockX(), p.getBlockZ(), now, 1 << f);
        if (bloc == 0 && Noctis.get(p, "path") == 1) Noctis.say(p, T.tr("§4The elders of %s will hear of this.", Denizens.FACTIONS[f].title()));
        else Noctis.say(p, T.tr("§7Residents of %s saw it.", Denizens.FACTIONS[f].title()));
        if (s != null) NpcBrain.raise(l, s, NpcBrain.Alarm.CRIME, p.blockPosition(), p.getUUID(), now);
      } else if (bloc == 2) {
        if (s != null) NpcBrain.raise(l, s, NpcBrain.Alarm.BEAST, p.blockPosition(), p.getUUID(), now);
        commit(l, p, f, Crime.BEAST, p.blockPosition(), count[f], now);
      }
    }
  }

  /** A resident of the hunter Order saw a shapeshifter walking among them: a grudge, once per memory. Others only remember. */
  static void beastSeen(ServerLevel l, ServerPlayer p, Denizens.Denizen d, WorldBrain.Settlement s, long now) {
    if (d.bloc() == 2) commit(l, p, d.faction(), Crime.BEAST, d.blockPosition(), 1, now);
  }

  // ------------------------------------------------------------------ what each rung does

  static int rung(ServerPlayer p, int faction) {
    return WorldBrain.get(p.level()).rung(p.getUUID(), faction);
  }

  /** The silver the faction has set on a player's head: nothing under the Bounty rung. */
  static int bounty(int grudge) {
    return WorldBrain.rungOf(grudge) < 4 ? 0 : 20 + (grudge - 54) * 5;
  }

  /** What the faction would ask to forget (a placeholder price until the peace step; it is quoted in the writ). */
  static int peacePrice(int grudge) {
    return 10 + grudge * 3;
  }

  /** Percent added to (or taken off) the price a faction's merchants ask of this player. */
  static int pricePct(int esteem, int rung) {
    if (rung >= 2) return 40;
    if (rung == 1) return 25;
    if (esteem >= 75) return -15;
    if (esteem >= 50) return -10;
    if (esteem >= 25) return -5;
    return esteem <= -25 ? 10 : 0;
  }

  enum Meet {
    OK,
    REFUSED,
    RESTING,
    AFRAID
  }

  /**
   * A player speaks to a resident. Decides whether they will deal at all (afraid; the faction's grudge; asleep by day for a
   * vampire noble), remembers the meeting, and lets the resident say what it remembers, or, if it likes the player, pass
   * on a rumour. Sends the lines itself.
   */
  static Meet meet(ServerPlayer p, Denizens.Denizen d) {
    return meet(p, d, NpcBrain.night((ServerLevel) p.level()));
  }

  static Meet meet(ServerPlayer p, Denizens.Denizen d, boolean night) {
    return meet(p, d, night, line -> Noctis.say(p, line));
  }

  /** The same, with what the resident says handed to {@code out} (the dialogue screen) instead of the chat. */
  static Meet meet(ServerPlayer p, Denizens.Denizen d, boolean night, java.util.function.Consumer<Component> out) {
    var l = (ServerLevel) p.level();
    var b = WorldBrain.get(l);
    long now = l.getGameTime();
    var m = d.mind;
    int f = d.faction();
    var f0 = Denizens.FACTIONS[f];
    var name = T.col(f0.color(), d.getName());
    int bloc = d.bloc();
    int rung = Peace.effectiveRung(l, p, f, b.rung(p.getUUID(), f), now);
    int formReact = NpcBrain.inForm(p) ? NpcBrain.formReaction(bloc, Noctis.get(p, "path")) : 0;
    if (formReact == 2 || m.fear >= 80 && m.worst(p.getUUID()) != null) {
      out.accept(T.tr("%s §7• “Stay away from me!”", name));
      return Meet.AFRAID;
    }
    if (rung >= 3) {
      out.accept(
          switch (bloc) {
            case 0 -> T.tr("%s §7• “The house has no business with you. Leave.”", name);
            case 1 -> T.tr("%s §7• “The pack has no meat for you. Go.”", name);
            default -> T.tr("%s §7• “Your name is on the Order's roll. We do not serve you.”", name);
          });
      return Meet.REFUSED;
    }
    if (d.role() == 4 && rung >= 1 && !p.isShiftKeyDown()) {
      out.accept(T.tr("%s §7• “No contracts for those in disfavour.”", name));
      return Meet.REFUSED;
    }
    boolean nocturnal = bloc == 0 && (d.role() == 4 || d.rank() >= 3);
    if (nocturnal && m.slot == NpcBrain.Slot.REST && m.alert == 0 && !night) {
      out.accept(T.tr("%s §7• “Return at dusk. The house sleeps.”", name));
      return Meet.RESTING;
    }
    var worst = m.worst(p.getUUID());
    boolean traded = m.saw(p.getUUID(), NpcBrain.Mem.TRADED);
    m.remember(NpcBrain.Mem.MET, p.getUUID(), now, 1);
    if (now >= m.greetAt) {
      m.greetAt = now + 1200;
      if (worst != null)
        out.accept(
            switch (worst.kind()) {
              case HARMED -> T.tr("%s §7• “You. I remember what you did.”", name);
              case CRIME -> T.tr("%s §7• “I saw what you did. I have not forgotten.”", name);
              case FORM -> T.tr("%s §7• “I saw what you become. Keep your distance.”", name);
              default -> T.tr("%s §7• “I saw you at that throat. Do not come near me.”", name);
            });
      else if (traded) out.accept(T.tr("%s §7• “Good to see you again. Your coin is always welcome.”", name));
      else if (rung == 0 && b.esteem(p.getUUID(), f) >= 25) {
        var line = rumourFor(l, f, p, now);
        out.accept(line == null ? T.tr("%s §7• “Nothing stirs worth the telling.”", name) : T.tr("%s §7• “%s”", name, line));
      }
    }
    return Meet.OK;
  }

  /** A word from the ledger, in the manner of the pact: the houses tell of intrigue, the packs of ground won and lost, the Order of crimes and sightings. */
  static Component rumourFor(ServerLevel l, int faction, ServerPlayer p, long now) {
    var b = WorldBrain.get(l);
    int bloc = WorldBrain.bloc(faction);
    var heard = Gossip.talk(Realm.book(l), b, faction, now);
    if (heard != null && l.getRandom().nextInt(3) != 0) return heard;
    WorldBrain.Kind[] order =
        switch (bloc) {
          case 0 -> new WorldBrain.Kind[] {WorldBrain.Kind.RELATION, WorldBrain.Kind.FLIP, WorldBrain.Kind.LOSS};
          case 1 -> new WorldBrain.Kind[] {WorldBrain.Kind.FLIP, WorldBrain.Kind.LOSS, WorldBrain.Kind.RELATION};
          default -> new WorldBrain.Kind[] {WorldBrain.Kind.LOSS, WorldBrain.Kind.FLIP, WorldBrain.Kind.RELATION};
        };
    if (bloc == 2) {
      for (var it = b.rumours.descendingIterator(); it.hasNext(); ) {
        var r = it.next();
        if (now - r.time() <= 72000 && !r.subject().equals(p.getPlainTextName()))
          return T.tr("%s was seen near %s, %s: %s.", r.subject(), r.x(), r.z(), T.tr(r.kind().label));
      }
    }
    for (var kind : order)
      for (var it = b.ledger.descendingIterator(); it.hasNext(); ) {
        var e = it.next();
        if (e.kind() == kind && now - e.time() <= 72000) return WorldCommand.describe(e);
      }
    for (var it = b.rumours.descendingIterator(); it.hasNext(); ) {
      var r = it.next();
      if (now - r.time() <= 72000 && !r.subject().equals(p.getPlainTextName())) return T.tr("%s was seen near %s, %s: %s.", r.subject(), r.x(), r.z(), T.tr(r.kind().label));
    }
    return null;
  }

  // ------------------------------------------------------------------ guards

  /** Is a guard of this faction an enemy of this player right now? Wanted for a crime the settlement is ringing about, Watched with a grudge, a shapeshifter before the Order. */
  static boolean hostile(Entity guard, int faction, ServerPlayer p) {
    var l = (ServerLevel) guard.level();
    var b = WorldBrain.get(l);
    int rung = b.rung(p.getUUID(), faction);
    var site = NpcBrain.guardSettlement(guard);
    var s = site == null ? null : b.settlements.get(site);
    long now = l.getGameTime();
    if (s != null && s.alertKind == NpcBrain.Alarm.CRIME.ordinal() && now < s.alertUntil && p.getUUID().equals(s.alertWho)) return true;
    if (Peace.safe(l, p, faction, now)) return false;
    if (rung >= 4) return true;
    if (rung >= 3 && s != null) {
      double dx = guard.getX() - s.x, dz = guard.getZ() - s.z;
      if (Math.sqrt(dx * dx + dz * dz) <= s.radius + 24) return true;
    }
    return WorldBrain.bloc(faction) == 2 && NpcBrain.inForm(p);
  }

  /**
   * Replaces {@link Clans#friendly} for a guard or hunter deciding whom to fight: the standing of the clan still counts,
   * guards keep the peace with every resident of a faction they are not at war with (the clan raiders attacked residents
   * before), and the ladder turns guards against a player they have a reason to arrest.
   */
  static boolean friendly(Entity self, int clan, Entity target) {
    // a raider of a staged raid never makes peace with the player it came for
    if (target instanceof ServerPlayer && !self.getPersistentData().getStringOr("noctisRaid", "").isEmpty()) return false;
    int gf = NpcBrain.isGuard(self) ? NpcBrain.guardFaction(self) : -1;
    if (target instanceof Denizens.Denizen d) {
      if (gf >= 0) return d.faction() == gf || WorldBrain.get(self.level().getServer()).relation(gf, d.faction()) > -25;
      return Denizens.FACTIONS[d.faction()].clan() == clan;
    }
    if (target instanceof ServerPlayer p) {
      if (self.getPersistentData().getStringOr("noctisBountyOf", "").equals(p.getStringUUID())) return false;
      if (!Clans.friendly(clan, target)) return false;
      return gf < 0 || !hostile(self, gf, p);
    }
    return Clans.friendly(clan, target);
  }

  /** A guard challenges a player it has a file on, in the voice of its pact, once every half minute. */
  static void challenge(ServerLevel l, Raider g, int faction, WorldBrain.Settlement s, long now) {
    var near = l.getNearestPlayer(g.getX(), g.getY(), g.getZ(), 9, true);
    if (!(near instanceof ServerPlayer p) || !g.hasLineOfSight(p) || rung(p, faction) < 2) return;
    long key = p.getUUID().getLeastSignificantBits() * 31 + g.getId();
    var last = CHALLENGED.get(key);
    if (last != null && now - last < 600) return;
    if (CHALLENGED.size() > 512) CHALLENGED.clear();
    CHALLENGED.put(key, now);
    var who = g.getDisplayName();
    Noctis.say(
        p,
        switch (WorldBrain.bloc(faction)) {
          case 0 -> T.tr("%s §7• “The house knows your face. Mind your manners, stranger.”", who);
          case 1 -> T.tr("%s §7• “We smell trouble on you. Keep to the road.”", who);
          default -> T.tr("%s §7• “Halt. Your name is on the Order's roll. Keep your hands in sight.”", who);
        });
  }

  // ------------------------------------------------------------------ announcing the rungs

  static void onTick(PlayerTickEvent.Post e) {
    if (!(e.getEntity() instanceof ServerPlayer p) || !(p.level() instanceof ServerLevel l) || !Config.brain()) return;
    int t = p.tickCount;
    long now = l.getGameTime();
    if (t % 40 == 13) deliver(l, p, now);
    if (t % 100 == 41) trespass(l, p, now);
    if (t % 200 == 77) bounties(l, p, now);
  }

  /**
   * Tells the player where they stand with every faction that has changed its mind since the last notice: a line for the
   * rung they have reached, the letter or the notice when the rung brings one, a relief when it falls, and a warning
   * when they are within four points of the next rung. What has been told is kept in the player's file.
   */
  static void deliver(ServerLevel l, ServerPlayer p, long now) {
    var b = WorldBrain.get(l);
    var file = b.file(p.getUUID(), false);
    if (file == null) return;
    for (int f = 0; f < WorldBrain.F; f++) {
      int g = file.grudge[f], rung = WorldBrain.rungOf(g), told = file.told[f] & 7;
      boolean flag = (file.told[f] & 8) != 0;
      boolean near = rung < 7 && g > 0 && g >= WorldBrain.RUNG_AT[rung] - 4;
      int now4 = rung | (near ? 8 : 0);
      if (file.told[f] == now4) continue;
      file.told[f] = now4;
      b.setDirty();
      var title = Denizens.FACTIONS[f].title();
      if (rung > told) {
        for (int r = told + 1; r <= rung; r++) if (r == 3 || r == 4) give(p, notice(l, f, r, file, g));
        Noctis.say(p, announcement(f, rung, title, g));
        l.playSound(null, p.blockPosition(), net.minecraft.sounds.SoundEvents.RAID_HORN.value(), SoundSource.PLAYERS, 1f, rung >= 4 ? .7f : 1.2f);
      } else if (rung < told) {
        Noctis.say(p, T.tr("%s §7has put aside some of its anger: %s.", title, T.tr(WorldBrain.RUNG_NAME[rung])));
      } else if (near && !flag) {
        Noctis.say(p, T.tr("%s §7is losing patience. Another misdeed will bring you to: %s.", title, T.tr(WorldBrain.RUNG_NAME[rung + 1])));
      }
    }
  }

  /** The line a faction sends for a rung. */
  static Component announcement(int f, int rung, Component title, int grudge) {
    int bloc = WorldBrain.bloc(f);
    return switch (rung) {
      case 1 -> T.tr("%s §7has turned a cold shoulder to you. Prices rise and nobles stop offering contracts.", title);
      case 2 ->
          switch (bloc) {
            case 0 -> T.tr("%s §7watches you now. Servants fall silent when you enter and its guards will challenge you.", title);
            case 1 -> T.tr("%s §7has your scent. Its sentries growl a warning and will challenge you in their lands.", title);
            default -> T.tr("%s §7has opened a file on you. Its sentries will challenge you on sight.", title);
          };
      case 3 ->
          switch (bloc) {
            case 0 -> T.tr("§cA sealed letter of %s reaches you. It names your offences and the price of peace.", title);
            case 1 -> T.tr("§cA howl of %s carries your name across the hills. A moot summons arrives, tied in bone.", title);
            default -> T.tr("§cA writ of %s is nailed where you sleep. Its guards will strike on sight and no merchant will serve you.", title);
          };
      case 4 -> T.tr("§4%s has posted a bounty of %s silver on you. Hunters are on the road.", title, bounty(grudge));
      case 5 -> T.tr("§4%s has marked those who stood by you for reprisal. Its caravans no longer serve you.", title);
      case 6 -> T.tr("§4%s is at open war with you. Expect an assault on what you hold.", title);
      default -> T.tr("§4%s has named you its sworn enemy. Its leaders take the field.", title);
    };
  }

  /** The letter (rung 3) or the wanted notice (rung 4): a renamed sheet of paper naming the offences, the price of peace or the reward. */
  static ItemStack notice(ServerLevel l, int f, int rung, WorldBrain.PlayerFile file, int grudge) {
    var stack = new ItemStack(Items.PAPER);
    var title = Denizens.FACTIONS[f].title();
    int bloc = WorldBrain.bloc(f);
    stack.set(
        DataComponents.ITEM_NAME,
        rung == 4
            ? T.tr("Wanted Notice of %s", title)
            : switch (bloc) {
              case 0 -> T.tr("Sealed Letter of %s", title);
              case 1 -> T.tr("Moot Summons of %s", title);
              default -> T.tr("Writ of %s", title);
            });
    var lines = new ArrayList<Component>();
    var plain = Style.EMPTY.withItalic(false);
    lines.add(
        (rung == 4
                ? T.tr("Wanted: %s", file.name)
                : switch (bloc) {
                  case 0 -> T.tr("The house is displeased with %s.", file.name);
                  case 1 -> T.tr("The pack has smelled the trail of %s.", file.name);
                  default -> T.tr("The Order has opened an inquest into %s.", file.name);
                })
            .withStyle(plain));
    for (var c : file.causes) if (c.faction() == f) lines.add(T.tr("• %s", T.tr(c.kind().label)).withStyle(plain));
    lines.add((rung == 4 ? T.tr("Reward: %s silver", bounty(grudge)) : T.tr("Price of peace: %s silver", peacePrice(grudge))).withStyle(plain));
    stack.set(DataComponents.LORE, new ItemLore(lines));
    return stack;
  }

  static void give(ServerPlayer p, ItemStack stack) {
    if (!p.getInventory().add(stack)) p.drop(stack, false);
  }

  // ------------------------------------------------------------------ trespass (the packs)

  /** A stranger standing in ground a werewolf pack holds is warned by a howl, then charged with trespass while a pack member can see them. */
  static void trespass(ServerLevel l, ServerPlayer p, long now) {
    if (p.isCreative() || p.isSpectator()) return;
    var b = WorldBrain.get(l);
    int f = WorldBrain.owner(l, p.blockPosition());
    if (f < 0 || WorldBrain.bloc(f) != 1 || Noctis.get(p, "path") == 2 || b.esteem(p.getUUID(), f) >= 25) return;
    var s = b.within(l.dimension().identifier(), p.getBlockX(), p.getBlockZ(), 96, f);
    var g = s == null ? null : NpcBrain.group(s.id);
    if (g == null) return;
    boolean watched = false;
    for (var d : g.folk) if (d.isAlive() && d.distanceToSqr(p) < 48 * 48 && d.hasLineOfSight(p)) watched = true;
    for (var r : g.guards) if (r.isAlive() && r.distanceToSqr(p) < 48 * 48 && r.hasLineOfSight(p)) watched = true;
    if (!watched) return;
    var warned = WARNED.computeIfAbsent(p.getUUID(), k -> new long[WorldBrain.F]);
    if (now - warned[f] > 2400) {
      warned[f] = now;
      l.playSound(null, p.blockPosition(), Sounds.get("art.howl"), SoundSource.NEUTRAL, 3f, .8f);
      Noctis.say(p, T.tr("§7A howl warns you off the ground of %s.", Denizens.FACTIONS[f].title()));
    } else if (now / 100 % 3 == 0) commit(l, p, f, Crime.TRESPASS, p.blockPosition(), 1, now);
  }

  // ------------------------------------------------------------------ bounty hunters

  /** Was the player close enough to a settlement of this faction for its hunters to find them? */
  static boolean reachable(WorldBrain b, ServerLevel l, ServerPlayer p, int faction, double dist) {
    int dim = b.dimIfKnown(l.dimension().identifier());
    for (var s : b.settlements.values()) {
      if (s.faction != faction || s.dim != dim) continue;
      double dx = s.x - p.getX(), dz = s.z - p.getZ();
      if (dx * dx + dz * dz <= dist * dist) return true;
    }
    return false;
  }

  /** Hunters the faction already has on this player. */
  static List<Mob> hunters(ServerLevel l, ServerPlayer p, int faction) {
    var out = new ArrayList<Mob>();
    for (var m : l.getEntitiesOfClass(Mob.class, p.getBoundingBox().inflate(96), e -> e.getPersistentData().getIntOr("noctisBounty", 0) == 1))
      if (m.getPersistentData().getIntOr("noctisFaction", -1) == faction && m.getPersistentData().getStringOr("noctisBountyOf", "").equals(p.getStringUUID())) out.add(m);
    return out;
  }

  /**
   * From the Bounty rung a faction sends hunters after the player, one party at a time, every few minutes: a lone
   * assassin by night for a vampire house, a small pack by night for the wolves, a pair of hunters at any hour for the
   * Order. They are never sent at a player who has just arrived or into peaceful difficulty, they give up after
   * {@link #BOUNTY_LIFE} ticks, and the ones already there are told whom to chase.
   */
  static void bounties(ServerLevel l, ServerPlayer p, long now) {
    sendHome(now);
    var b = WorldBrain.get(l);
    if (p.isCreative() || p.isSpectator() || l.getDifficulty() == Difficulty.PEACEFUL) return;
    for (int f = 0; f < WorldBrain.F; f++) {
      int rung = Peace.effectiveRung(l, p, f, b.rung(p.getUUID(), f), now);
      if (rung < 4) continue;
      var mine = hunters(l, p, f);
      for (var m : mine) {
        if (now > m.getPersistentData().getLongOr("noctisBountyUntil", 0)) m.discard();
        else if (m.getTarget() == null) m.setTarget(p);
      }
      if (p.tickCount < 1200 || !reachable(b, l, p, f, 192)) continue;
      int bloc = WorldBrain.bloc(f);
      if (bloc < 2 && !NpcBrain.night(l)) continue;
      var next = NEXT_BOUNTY.computeIfAbsent(p.getUUID(), k -> new long[WorldBrain.F]);
      int cap = rung >= 7 ? 3 : rung >= 5 ? 2 : 1;
      if (now < next[f] || hunters(l, p, f).size() >= cap) continue;
      var pos = SPOT.apply(l, p);
      if (pos == null) continue;
      next[f] = now + BOUNTY_COOLDOWN[Math.min(7, rung)];
      sendHunters(l, p, f, pos, rung, now);
    }
  }

  /**
   * Bounty hunters never despawn by themselves, so every one that is loaded is on a list and is removed when its time is up,
   * whether or not the player it hunts is still on the Bounty rung, in the same level or within reach. Dead and unloaded ones drop off the list.
   */
  static void sendHome(long now) {
    for (int i = HUNTING.size() - 1; i >= 0; i--) {
      var m = HUNTING.get(i);
      if (m.isRemoved()) HUNTING.remove(i);
      else if (now > m.getPersistentData().getLongOr("noctisBountyUntil", 0)) {
        m.discard();
        HUNTING.remove(i);
      }
    }
  }

  /** Spawns the party of a faction's bounty hunters around pos, aimed at the player. Returns how many came. */
  static int sendHunters(ServerLevel l, ServerPlayer p, int f, BlockPos pos, int rung, long now) {
    int bloc = WorldBrain.bloc(f), clan = Denizens.FACTIONS[f].clan(), n = 0;
    var title = Denizens.FACTIONS[f].title();
    var party = new ArrayList<Mob>();
    switch (bloc) {
      case 0 -> {
        var m = Clans.spawn(l, pos, clan, 2); // a hexweaver: the house's quiet knife
        if (m != null) {
          m.setCustomName(T.tr("Assassin of %s", title));
          Noctis.buff(m, net.minecraft.world.effect.MobEffects.SPEED, BOUNTY_LIFE, 0);
          party.add(m);
        }
      }
      case 1 -> {
        for (int i = 0; i < (rung >= 6 ? 3 : 2); i++) {
          var w = EntityType.WOLF.spawn(l, pos.offset(i * 2 - 1, 0, 0), EntitySpawnReason.EVENT);
          if (w != null) {
            w.setCustomName(T.tr("Pack Hunter of %s", title));
            party.add(w);
          }
        }
      }
      default -> {
        for (int i = 0; i < 2; i++) {
          var m = Clans.spawn(l, pos.offset(i * 2 - 1, 0, 0), clan, i);
          if (m != null) {
            m.setCustomName(T.tr("Bounty Hunter of %s", title));
            party.add(m);
          }
        }
      }
    }
    for (var m : party) {
      var tag = m.getPersistentData();
      tag.putInt("noctisBounty", 1);
      tag.putInt("noctisFaction", f);
      tag.putString("noctisBountyOf", p.getStringUUID());
      tag.putLong("noctisBountyUntil", now + BOUNTY_LIFE);
      m.setPersistenceRequired();
      m.setTarget(p);
      HUNTING.add(m);
      n++;
    }
    if (n > 0) {
      Noctis.say(p, T.tr("§7Hunters of %s have picked up your trail.", title));
      statHunters += n;
    }
    return n;
  }

  /** Where a party of hunters appears around a player (the Veil's search for open ground); the tests replace it. */
  static java.util.function.BiFunction<ServerLevel, ServerPlayer, BlockPos> SPOT = (l, p) -> Veil.near(l, p, 24, 12);

  /** Hunters sent since the server started (a counter for the readout). */
  static long statHunters;
}
