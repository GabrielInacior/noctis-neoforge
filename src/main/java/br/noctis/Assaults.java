package br.noctis;

import static br.noctis.WorldBrain.F;

import br.noctis.WorldBrain.SState;
import java.util.ArrayList;
import java.util.List;
import java.util.UUID;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.network.chat.ClickEvent;
import net.minecraft.network.chat.Component;
import net.minecraft.network.chat.HoverEvent;
import net.minecraft.network.chat.MutableComponent;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.world.Difficulty;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.entity.raid.Raider;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.levelgen.Heightmap;
import net.neoforged.neoforge.common.NeoForge;
import net.neoforged.neoforge.common.util.BlockSnapshot;
import net.neoforged.neoforge.common.util.FakePlayerFactory;
import net.neoforged.neoforge.event.EventHooks;
import net.neoforged.neoforge.event.RegisterCommandsEvent;
import net.neoforged.neoforge.event.entity.EntityJoinLevelEvent;
import net.neoforged.neoforge.event.entity.living.LivingDeathEvent;
import net.neoforged.neoforge.event.entity.player.PlayerInteractEvent;
import net.neoforged.neoforge.event.tick.ServerTickEvent;

/**
 * Attacks on settlements (docs/FACTION_AI.md section 15). An attack is never started by a player arriving: it is a siege of
 * {@link Diplomacy}, born of a war with a named cause, held back by cooldowns that are saved with the realm, announced by an
 * ultimatum days before the host marches, and ended in one of five tiers whose consequences are the same whether a player
 * fought it, watched it or was a world away. The living world calls {@link #choose}, {@link #open}, {@link #due},
 * {@link #settle} and {@link #withdrawn}; the server tick calls {@link #tick}.
 */
final class Assaults {
  private Assaults() {}

  // ------------------------------------------------------------------ rules

  static final int WAR = 0, TREATY = 1, GRUDGE = 2, HUNGER = 3, PLAYER = 4, VENDETTA = 5, CRUSADE = 6;
  static final String[] CAUSE = {
    T.n("a war over land"), T.n("a broken treaty"), T.n("an old grudge"), T.n("empty stores"), T.n("what a stranger has done"), T.n("a sworn vengeance"), T.n("a crusade")
  };

  enum Tier {
    CRUSHED(T.n("The attackers were crushed")),
    HELD(T.n("The town held")),
    PYRRHIC(T.n("The town held, at a terrible price")),
    SACKED(T.n("The town was sacked")),
    WITHDRAWN(T.n("The attackers withdrew"));
    final String label;

    Tier(String label) {
      this.label = label;
    }
  }

  /** Siege flags. */
  static final int PREPARED = 1, PARLEYED = 2, SCOUTED = 4;
  static final int DEFEND = 1, ATTACK = 2;
  /** Ticks a player must have known before a fight starts in front of them. */
  static final long NOTICE = 2400;
  /** Ticks without a defender at the heart of a town, its guards dead, before it falls. */
  static final int BREACH = 600;
  static final long WAVE_LIFE = 4800, WAVE_PAUSE = 300;
  static final int MAX_SCARS = 64, MAX_PENDING = 64;

  /** Tests force the switch and the early grace here; null and -1 leave the config in charge. */
  static Boolean override;

  static long graceOverride = -1;

  /** Tests allow or forbid raiders to break and burn regardless of the config. */
  static Boolean griefOverride;

  static boolean enabled() {
    return override != null ? override : Config.townRaids() && Config.raidFrequency() > 0;
  }

  private static double frequency() {
    double f = Config.raidFrequency();
    return f <= 0 ? 1 : f;
  }

  static int warningSteps() {
    return Math.max(4, (int) Math.round(Config.townRaidWarningDays() * Realm.DAY / Realm.DIPLO));
  }

  static long grace() {
    return graceOverride >= 0 ? graceOverride : Config.townRaidGraceDays() * Realm.DAY;
  }

  static long townCooldown() {
    return (long) (Config.townRaidCooldownDays() * Realm.DAY / frequency());
  }

  /** The pause between two ultimatums anywhere in the world. */
  static long worldGap() {
    return (long) (10 * Realm.DAY / frequency());
  }

  /** The pause before a player who has just heard of an attack can be dragged into another. */
  static long playerCooldown() {
    return (long) (6 * Realm.DAY / frequency());
  }

  static int percent(int chance) {
    return (int) Math.clamp(Math.round(chance * frequency()), 0, 100);
  }

  // ------------------------------------------------------------------ choosing and opening

  /** May this war open an attack on anything now? The world cap, the world gap and the early grace. */
  static boolean mayOpen(Realm r, Realm.War w, long now) {
    if (!enabled() || r.sieges.size() >= Math.min(Realm.MAX_SIEGES, Config.townRaidMaxActive())) return false;
    if (r.lastAssault > 0 && now - r.lastAssault < worldGap()) return false;
    return now >= grace();
  }

  /** Is this town left alone for now: its own cooldown, or a player near it who has had enough for the week. */
  static boolean rested(MinecraftServer server, Realm r, WorldBrain b, WorldBrain.Settlement t, long now) {
    Long until = r.townCool.get(t.id);
    if (until != null && now < until) return false;
    if (server == null) return true;
    for (var p : server.getPlayerList().getPlayers()) {
      Long busy = r.playerCool.get(p.getUUID());
      if (busy != null && now < busy && b.dim(p.level().dimension().identifier()) == t.dim && flat(p, t) < 1200) return false;
    }
    return true;
  }

  private static double flat(net.minecraft.world.entity.Entity e, WorldBrain.Settlement t) {
    return Math.hypot(e.getX() - t.x, e.getZ() - t.z);
  }

  /** The cause the rumours will give for this war, seen from the town that is to be attacked. */
  static int causeOf(Realm r, Realm.War w, long now) {
    Long broken = r.broken.get(pair(w.a, w.b));
    if (broken != null && now - broken < 20 * Realm.DAY) return TREATY;
    if (w.goal == Realm.PURGE) return CRUSADE;
    if (w.goal == Realm.REVENGE) return GRUDGE;
    if (w.goal == Realm.PLUNDER) return HUNGER;
    return WAR;
  }

  static int pair(int a, int b) {
    return Math.min(a, b) * F + Math.max(a, b);
  }

  /**
   * A war host is decided on: the siege is opened in its ultimatum, days before a single soldier moves. The cause, the
   * commander and (when a player is the reason) who is to blame are fixed now, and the news goes out.
   */
  static Realm.Siege open(MinecraftServer server, Realm r, WorldBrain b, Realm.War w, WorldBrain.Settlement from, WorldBrain.Settlement target, int force, int held, long now) {
    var s = new Realm.Siege();
    s.war = w.id;
    s.target = target.id;
    s.attacker = w.a;
    s.defender = w.b;
    s.phase = Realm.ULTIMATUM;
    s.force = force;
    s.held = held;
    s.since = now;
    s.origin = from.id;
    s.cause = causeOf(r, w, now);
    if (server != null) provoked(server, r, b, s, now);
    r.sieges.add(s);
    r.lastAssault = now;
    // set at once and again at the end: an attack that evaporates (the town changed hands, the host has no home) still counts
    r.townCool.put(target.id, now + townCooldown());
    r.count(Realm.Stat.SIEGES);
    r.write(now, Realm.Ch.ULTIMATUM, w.a, w.b, target, s.cause);
    Gossip.start(r, Realm.W_WAR, w.a, w.b, 98, w.a, now);
    if (server != null) for (var p : server.getPlayerList().getPlayers()) if (concerns(b, p, s, target)) tell(r, b, p, s, target, now);
    r.setDirty();
    return s;
  }

  /** A player who is the reason: a Nemesis commander sworn against them, or a friend of the town whom the attacker hates. */
  private static void provoked(MinecraftServer server, Realm r, WorldBrain b, Realm.Siege s, long now) {
    if (Nemesis.enabled()) {
      var d = Nemesis.data(server);
      var lead = Nemesis.leader(d, s.attacker, 3, Nemesis.clock(d, now), n -> false);
      if (lead != null) {
        s.commander = lead.id;
        s.commanderName = lead.name;
        if (lead.vow != null && b.esteem(lead.vow, s.defender) >= 30) {
          s.cause = VENDETTA;
          s.blame = lead.vow;
          return;
        }
      }
    }
    for (var p : server.getPlayerList().getPlayers())
      if (b.rung(p.getUUID(), s.attacker) >= 5 && b.esteem(p.getUUID(), s.defender) >= 50) {
        s.cause = PLAYER;
        s.blame = p.getUUID();
        return;
      }
  }

  /** Who hears the ultimatum: those near the town, those who know either side well, and whoever is blamed. */
  static boolean concerns(WorldBrain b, ServerPlayer p, Realm.Siege s, WorldBrain.Settlement t) {
    if (p.getUUID().equals(s.blame)) return true;
    if (b.dim(p.level().dimension().identifier()) == t.dim && flat(p, t) < 1200) return true;
    var id = p.getUUID();
    return Math.abs(b.esteem(id, s.defender)) >= 30 || Math.abs(b.esteem(id, s.attacker)) >= 30 || b.grudge(id, s.defender) >= 30 || b.grudge(id, s.attacker) >= 30;
  }

  static String code(Realm.Siege s) {
    return s.id.toString().substring(0, 8);
  }

  private static MutableComponent button(Realm.Siege s, String act, Component label, Component hover) {
    return Component.literal(" §e[")
        .append(label)
        .append(Component.literal("§e]"))
        .withStyle(x -> x.withClickEvent(new ClickEvent.RunCommand("/noctis siege " + act + " " + code(s))).withHoverEvent(new HoverEvent.ShowText(hover)));
  }

  private static Component days(Realm.Siege s, WorldBrain.Settlement t, WorldBrain b) {
    var o = s.origin == null ? null : b.settlements.get(s.origin);
    double road = o == null ? 600 : Math.hypot(o.x - t.x, o.z - t.z);
    int left = s.phase == Realm.ULTIMATUM ? warningSteps() - s.steps : 0;
    double d = (left + 6 + 24 + 3 * t.tier) * (double) Realm.DIPLO / Realm.DAY + road / Parties.SPEED[Parties.WARBAND] / Realm.DAY;
    return Component.literal(Integer.toString(Math.max(1, (int) Math.round(d))));
  }

  /** The messenger: what is coming, why, how long there is and what can be done about it. */
  static void tell(Realm r, WorldBrain b, ServerPlayer p, Realm.Siege s, WorldBrain.Settlement t, long now) {
    s.told.put(p.getUUID(), now);
    r.playerCool.put(p.getUUID(), now + playerCooldown());
    var place = PlaceNames.label(t);
    var att = Denizens.FACTIONS[s.attacker].title();
    var def = Denizens.FACTIONS[s.defender].title();
    if (s.phase == Realm.ULTIMATUM) Noctis.say(p, T.tr("§6A messenger of %s cries an ultimatum: %s (held by %s) is to be attacked. The cause: %s.", att, place, def, T.tr(CAUSE[s.cause])));
    else Noctis.say(p, T.tr("§6%s is coming for %s (held by %s). The cause: %s.", att, place, def, T.tr(CAUSE[s.cause])));
    if (s.commanderName != null) Noctis.say(p, T.tr("§7%s is said to lead the host.", s.commanderName));
    Noctis.say(p, T.tr("§7Days before the assault: about %s. The town is at %s, %s.", days(s, t, b), Component.literal(Integer.toString(t.x)), Component.literal(Integer.toString(t.z))));
    var row = Component.empty()
        .append(button(s, "defend", T.tr("Stand with the town"), T.tr("Fight for the town when the assault comes.")))
        .append(button(s, "attack", T.tr("Join the attackers"), T.tr("Fight for the host when the assault comes.")))
        .append(button(s, "warn", T.tr("Warn them"), T.tr("In the town: its guard makes ready.")))
        .append(button(s, "pay", T.tr("Buy them off: %s silver", price(s)), T.tr("In the town or at the host's home: they may turn back.")))
        .append(button(s, "sabotage", T.tr("Sabotage"), T.tr("At the host's home or beside its column: weaken it, if you are not caught.")));
    Noctis.say(p, row);
    p.sendOverlayMessage(T.tr("§c%s is under threat", place));
  }

  static int price(Realm.Siege s) {
    return Math.clamp(8 + s.force / 8, 8, 48);
  }

  // ------------------------------------------------------------------ what a player can do about it

  static Realm.Siege byCode(Realm r, String code) {
    for (var s : r.sieges) if (code(s).equals(code)) return s;
    return null;
  }

  static boolean side(ServerPlayer p, String code, int side) {
    var l = (ServerLevel) p.level();
    var r = Realm.book(l);
    var s = byCode(r, code);
    if (s == null) return gone(p);
    s.side.put(p.getUUID(), side);
    s.told.putIfAbsent(p.getUUID(), l.getGameTime());
    r.setDirty();
    Noctis.say(p, side == DEFEND ? T.tr("§aYou will stand with %s. Be in the town when the host arrives.", Denizens.FACTIONS[s.defender].title()) : T.tr("§cYou will march with %s. Be at the town when the host arrives.", Denizens.FACTIONS[s.attacker].title()));
    return true;
  }

  private static boolean gone(ServerPlayer p) {
    Noctis.say(p, T.tr("§8That attack is over."));
    return false;
  }

  private static boolean at(ServerPlayer p, WorldBrain b, WorldBrain.Settlement t) {
    return t != null && b.dim(p.level().dimension().identifier()) == t.dim && flat(p, t) <= t.radius + 96;
  }

  static boolean warn(ServerPlayer p, String code) {
    var l = (ServerLevel) p.level();
    var r = Realm.book(l);
    var b = WorldBrain.get(l);
    var s = byCode(r, code);
    if (s == null) return gone(p);
    var t = b.settlements.get(s.target);
    if (!at(p, b, t)) {
      Noctis.say(p, T.tr("§7You must be in the town to warn it."));
      return false;
    }
    if ((s.flags & PREPARED) != 0 || s.phase == Realm.ASSAULT) {
      Noctis.say(p, T.tr("§7They already know."));
      return false;
    }
    long now = l.getGameTime();
    s.flags |= PREPARED;
    t.garrison = Math.min(100, t.garrison + 6);
    var h = r.hold(t);
    if (h != null) h.morale = Math.min(100, h.morale + 10);
    b.adjustEsteem(p.getUUID(), p.getPlainTextName(), s.defender, 5, now);
    b.shiftGrudge(p.getUUID(), p.getPlainTextName(), s.attacker, 5, now);
    l.playSound(null, p.blockPosition(), SoundEvents.BELL_BLOCK, SoundSource.BLOCKS, 3f, .9f);
    Noctis.say(p, T.tr("§aThe bell rings. %s makes ready: more guards, and nobody caught asleep.", PlaceNames.label(t)));
    r.setDirty();
    return true;
  }

  static boolean pay(ServerPlayer p, String code) {
    var l = (ServerLevel) p.level();
    var r = Realm.book(l);
    var b = WorldBrain.get(l);
    var s = byCode(r, code);
    if (s == null) return gone(p);
    var t = b.settlements.get(s.target);
    var o = s.origin == null ? null : b.settlements.get(s.origin);
    if (!at(p, b, t) && !at(p, b, o)) {
      Noctis.say(p, T.tr("§7Their envoys wait in the threatened town and at the host's home. Go to one of them."));
      return false;
    }
    if ((s.flags & PARLEYED) != 0 || s.phase == Realm.ASSAULT) {
      Noctis.say(p, T.tr("§7They will not hear you again."));
      return false;
    }
    Item silver = Foundry.item("silver_ingot");
    int cost = price(s);
    if (!p.isCreative() && p.getInventory().countItem(silver) < cost) {
      Noctis.say(p, T.tr("§7You need %s silver ingots.", cost));
      return false;
    }
    long now = l.getGameTime();
    s.flags |= PARLEYED;
    int chance = Math.clamp(45 + b.esteem(p.getUUID(), s.attacker) / 2 - b.grudge(p.getUUID(), s.attacker) / 3 + (s.cause == HUNGER ? 25 : 0) - (s.cause == CRUSADE || s.cause == VENDETTA ? 30 : 0), 5, 90);
    if (r.rnd(100) >= chance) {
      Noctis.say(p, T.tr("§c%s laughs at your silver. Keep it.", Denizens.FACTIONS[s.attacker].title()));
      r.setDirty();
      return false;
    }
    if (!p.isCreative()) p.getInventory().clearOrCountMatchingItems(x -> x.is(silver), cost, p.inventoryMenu.getCraftSlots());
    s.side.putIfAbsent(p.getUUID(), DEFEND);
    b.adjustEsteem(p.getUUID(), p.getPlainTextName(), s.defender, 8, now);
    b.adjustEsteem(p.getUUID(), p.getPlainTextName(), s.attacker, 3, now);
    Noctis.say(p, T.tr("§aThe silver is taken and the host is called home."));
    Diplomacy.breakSiege(r, b, s, now, "paid");
    return true;
  }

  static boolean sabotage(ServerPlayer p, String code) {
    var l = (ServerLevel) p.level();
    var r = Realm.book(l);
    var b = WorldBrain.get(l);
    var s = byCode(r, code);
    if (s == null) return gone(p);
    if (s.sabotaged.contains(p.getUUID()) || s.phase == Realm.ASSAULT) {
      Noctis.say(p, T.tr("§7They are watching for you now."));
      return false;
    }
    var o = s.origin == null ? null : b.settlements.get(s.origin);
    var party = Parties.byId(r, s.party);
    boolean camp = (s.phase == Realm.ULTIMATUM || s.phase == Realm.MUSTER) && at(p, b, o);
    boolean column = party != null && b.dim(l.dimension().identifier()) == party.dim && Math.hypot(p.getX() - party.where()[0], p.getZ() - party.where()[1]) <= 64;
    if (!camp && !column) {
      Noctis.say(p, T.tr("§7Get close to their stores: at the host's home before it leaves, or beside its column."));
      return false;
    }
    long now = l.getGameTime();
    s.sabotaged.add(p.getUUID());
    s.side.putIfAbsent(p.getUUID(), DEFEND);
    s.force = Math.max(0, s.force - Math.max(10, s.force / 4));
    if (party != null) party.members = Math.max(1, party.members - party.members / 4);
    if (r.rnd(100) < 35) {
      int dim = b.dim(l.dimension().identifier());
      b.addGrudge(p.getUUID(), p.getPlainTextName(), s.attacker, 15, WorldBrain.Cause.OTHER, dim, p.getBlockX(), p.getBlockZ(), 2, now);
      Noctis.say(p, T.tr("§cThe stores burn, but you were seen. %s will remember.", Denizens.FACTIONS[s.attacker].title()));
    } else Noctis.say(p, T.tr("§aWet powder, cut straps, spoiled bread: the host is weaker, and nobody saw you."));
    r.setDirty();
    return true;
  }

  static void list(ServerPlayer p) {
    var l = (ServerLevel) p.level();
    var r = Realm.book(l);
    var b = WorldBrain.get(l);
    boolean any = false;
    for (var s : r.sieges) {
      var t = b.settlements.get(s.target);
      if (t == null || !(s.told.containsKey(p.getUUID()) || concerns(b, p, s, t))) continue;
      any = true;
      tell(r, b, p, s, t, l.getGameTime());
    }
    for (var c : r.scars) {
      var t = b.settlements.get(c.town);
      if (t == null || b.dim(l.dimension().identifier()) != t.dim || flat(p, t) > 1200) continue;
      any = true;
      Noctis.say(p, T.tr("§7%s: %s. Dead: %s. Prisoners: %s.", PlaceNames.label(t), T.tr(c.tier.label), c.dead, c.prisoners.size()));
    }
    if (!any) Noctis.say(p, T.tr("§8No town you know of is threatened."));
  }

  // ------------------------------------------------------------------ the assault

  /**
   * The siege has run its course. With a player at the town the last day is fought in front of them (after they have had
   * their notice); otherwise the books decide it. Returns false when the siege was not ended this step.
   */
  static boolean due(MinecraftServer server, Realm r, WorldBrain b, Realm.Siege s, Realm.War w, WorldBrain.Settlement t, int need, long now) {
    var level = server == null ? null : Raids.levelOf(server, b, t.dim);
    if (level != null && level.getDifficulty() != Difficulty.PEACEFUL && level.hasChunkAt(new BlockPos(t.x, t.y, t.z)) && s.steps < need + 8) {
      ServerPlayer witness = null;
      for (var p : level.players()) if (!p.isSpectator() && flat(p, t) < 128) witness = p;
      if (witness != null) {
        Long knew = s.told.get(witness.getUUID());
        if (knew == null) tell(r, b, witness, s, t, now);
        else if (now - knew >= NOTICE) {
          start(level, r, b, s, t, now);
          return true;
        }
        return false;
      }
    }
    settle(r, b, s, w, t, roll(r, s, w, t), now);
    return true;
  }

  static int defence(Realm.Siege s, WorldBrain.Settlement t) {
    return t.garrison + t.walls * 10 + t.tier * 6 + (t.supplies > 30 ? 6 : 0) + ((s.flags & PREPARED) != 0 ? 24 : 0);
  }

  /** The books: the share of the attacker in the two strengths decides whether the town falls, and by how much it holds. */
  static Tier roll(Realm r, Realm.Siege s, Realm.War w, WorldBrain.Settlement t) {
    int attack = s.force, defend = defence(s, t);
    double odds = attack / (double) Math.max(1, attack + defend) + (w.goal == Realm.PURGE ? 0.05 : 0);
    double p = Math.clamp(odds - 0.2, 0.05, 0.85), u = r.unit();
    if (u < p) return Tier.SACKED;
    double rest = (u - p) / (1 - p);
    return rest < 0.3 ? Tier.PYRRHIC : rest < 0.75 ? Tier.HELD : Tier.CRUSHED;
  }

  static final String FOE = "noctisAssault", GUARD = "noctisDefender", SCOUT = "noctisScout", CAPTIVE = "noctisTownCaptive";

  static void start(ServerLevel l, Realm r, WorldBrain b, Realm.Siege s, WorldBrain.Settlement t, long now) {
    s.phase = Realm.ASSAULT;
    s.steps = 0;
    s.wave = 0;
    s.waves = Math.clamp(1 + s.force / 90, 1, 3);
    s.waveAt = now;
    s.breach = 0;
    s.foesSent = s.foesLost = s.guardsSent = s.guardsLost = 0;
    var party = Parties.byId(r, s.party);
    if (party != null) {
      for (var id : party.bodies) {
        var e = l.getEntity(id);
        if (e != null) e.discard();
      }
      party.gone = true;
      if (!r.inParties) r.parties.remove(party);
    }
    int men = Math.clamp(2 + t.garrison / 12 + t.walls / 2 + ((s.flags & PREPARED) != 0 ? 2 : 0), 2, 8);
    for (int i = 0; i < men; i++) {
      var m = soldier(l, b, t, s.defender, angle(b, s, t) + i * .5 - 1, 6 + i % 4, i);
      if (m == null) continue;
      m.getPersistentData().putString(GUARD, s.id.toString());
      s.guards.add(m.getUUID());
      s.guardsSent++;
    }
    l.playSound(null, t.x, t.y, t.z, Sounds.get("raid.horn." + side(s.attacker) + ".i3"), SoundSource.HOSTILE, 6f, 1f);
    say(l, s, t, T.tr("§4The assault on %s begins!", PlaceNames.label(t)));
    wave(l, r, b, s, t, now);
  }

  private static String side(int f) {
    int bloc = WorldBrain.bloc(f);
    return bloc == 0 ? "vampire" : bloc == 1 ? "wolf" : "hunter";
  }

  /** The direction the host comes from. */
  private static double angle(WorldBrain b, Realm.Siege s, WorldBrain.Settlement t) {
    var o = s.origin == null ? null : b.settlements.get(s.origin);
    return o == null ? 0 : Math.atan2(o.z - t.z, o.x - t.x);
  }

  private static Raider soldier(ServerLevel l, WorldBrain b, WorldBrain.Settlement t, int faction, double angle, double radius, int i) {
    var centre = new BlockPos(t.x, t.y, t.z);
    var pos = RaidForces.spot(l, centre, angle, radius, i * 7 + 1);
    if (pos == null) {
      var near = centre.offset((int) (Math.cos(angle) * radius), 0, (int) (Math.sin(angle) * radius));
      if (!l.hasChunkAt(near)) return null;
      pos = l.getHeightmapPos(Heightmap.Types.MOTION_BLOCKING_NO_LEAVES, near);
    }
    var m = Clans.spawn(l, pos, Denizens.FACTIONS[faction].clan(), i % 3);
    if (m == null) return null;
    m.getPersistentData().putInt("noctisFaction", faction);
    m.setCustomName(T.tr("%s §7• %s", Denizens.FACTIONS[faction].title(), T.tr("Soldier")));
    return m;
  }

  private static void wave(ServerLevel l, Realm r, WorldBrain b, Realm.Siege s, WorldBrain.Settlement t, long now) {
    s.wave++;
    s.waveAt = now;
    int n = (int) Math.clamp(Math.round((3 + s.force / 40) * Config.raidScale()), 3, 10);
    double a = angle(b, s, t);
    for (int i = 0; i < n; i++) {
      var m = soldier(l, b, t, s.attacker, a + (i - n / 2) * .09, Math.clamp(t.radius, 16, 32), i + s.wave * 11);
      if (m == null) continue;
      m.getPersistentData().putString(FOE, s.id.toString());
      if (s.wave == s.waves && s.commanderName != null && i == 0) {
        m.setCustomName(T.tr("%s §7• %s", s.commanderName, Denizens.FACTIONS[s.attacker].title()));
        m.getPersistentData().putInt("noctisCommander", 1);
        var hp = m.getAttribute(net.minecraft.world.entity.ai.attributes.Attributes.MAX_HEALTH);
        if (hp != null) hp.setBaseValue(hp.getBaseValue() * 2);
        m.setHealth(m.getMaxHealth());
      }
      s.foes.add(m.getUUID());
      s.foesSent++;
    }
    say(l, s, t, T.tr("§c%s • wave %s of %s", Denizens.FACTIONS[s.attacker].title(), s.wave, s.waves));
    r.setDirty();
  }

  private static void say(ServerLevel l, Realm.Siege s, WorldBrain.Settlement t, Component c) {
    for (var p : l.players()) if (flat(p, t) < 160) p.sendSystemMessage(c);
  }

  private static List<Mob> alive(ServerLevel l, List<UUID> ids) {
    var out = new ArrayList<Mob>();
    for (var id : ids) if (l.getEntity(id) instanceof Mob m && m.isAlive()) out.add(m);
    return out;
  }

  /** One second of a fight. */
  static void fight(MinecraftServer server, Realm r, WorldBrain b, Realm.Siege s, long now) {
    var t = b.settlements.get(s.target);
    var w = r.wars.stream().filter(x -> x.id.equals(s.war)).findFirst().orElse(null);
    if (t == null || w == null) {
      Diplomacy.breakSiege(r, b, s, now, "gone");
      return;
    }
    var l = Raids.levelOf(server, b, t.dim);
    if (l == null) return;
    boolean watched = false;
    for (var p : l.players()) if (!p.isSpectator() && flat(p, t) < 160) watched = true;
    if (!watched || !l.hasChunkAt(new BlockPos(t.x, t.y, t.z))) {
      // the witnesses left: what they had done is kept, the books finish it
      s.force = Math.max(8, s.force - (s.foesSent == 0 ? 0 : s.force * s.foesLost / Math.max(1, s.foesSent * 2)));
      t.garrison = Math.max(2, t.garrison - s.guardsLost * 2);
      cleanup(l, s);
      settle(r, b, s, w, t, roll(r, s, w, t), now);
      return;
    }
    var foes = alive(l, s.foes);
    var guards = alive(l, s.guards);
    for (var m : foes) if (m.getTarget() == null && m.getNavigation().isDone()) m.getNavigation().moveTo(t.x + .5, m.getY(), t.z + .5, 1.0);
    for (var m : guards) if (m.getTarget() == null && !foes.isEmpty() && m.getNavigation().isDone()) m.getNavigation().moveTo(foes.getFirst(), 1.0);
    for (var m : foes)
      if (m.getTarget() == null)
        for (var p : l.players())
          if (s.side.getOrDefault(p.getUUID(), 0) == DEFEND && !p.isCreative() && !p.isSpectator() && p.distanceToSqr(m) < 16 * 16) m.setTarget(p);
    if (foes.isEmpty()) {
      if (s.wave < s.waves) {
        if (now - s.waveAt >= WAVE_PAUSE) wave(l, r, b, s, t, now);
        return;
      }
      double lost = s.guardsSent == 0 ? 0 : s.guardsLost / (double) s.guardsSent;
      finish(l, r, b, s, w, t, lost >= 0.6 ? Tier.PYRRHIC : lost <= 0.25 ? Tier.CRUSHED : Tier.HELD, now);
      return;
    }
    boolean heart = !guards.isEmpty();
    for (var p : l.players()) if (!p.isSpectator() && s.side.getOrDefault(p.getUUID(), 0) != ATTACK && p.isAlive() && flat(p, t) < 16) heart = true;
    s.breach = heart ? Math.max(0, s.breach - 10) : s.breach + 20;
    if (s.breach >= BREACH) finish(l, r, b, s, w, t, Tier.SACKED, now);
    else if (now - s.waveAt > WAVE_LIFE) finish(l, r, b, s, w, t, foes.size() > guards.size() ? Tier.SACKED : Tier.HELD, now);
  }

  private static void finish(ServerLevel l, Realm r, WorldBrain b, Realm.Siege s, Realm.War w, WorldBrain.Settlement t, Tier tier, long now) {
    cleanup(l, s);
    settle(r, b, s, w, t, tier, now);
  }

  static void cleanup(ServerLevel l, Realm.Siege s) {
    for (var list : List.of(s.foes, s.guards)) {
      for (var id : list) {
        var e = l.getEntity(id);
        if (e != null) e.discard();
      }
      list.clear();
    }
  }

  // ------------------------------------------------------------------ consequences

  private static final String[] RESIDENTS = {"Anwen", "Bram", "Cressida", "Dorran", "Elsbet", "Fitch", "Gwenda", "Hollis", "Ivo", "Jessamy", "Kester", "Liese", "Merrit", "Nan", "Osric", "Perpetua", "Quill", "Rowan", "Sabeth", "Tobin", "Una", "Wendel"};

  /** What an ended attack left in a town. */
  static final class Scar {
    UUID town, jail;
    int attacker, defender, dead;
    Tier tier = Tier.HELD;
    long time, banner = Long.MIN_VALUE;
    final List<String> prisoners = new ArrayList<>();
  }

  /** News owed to a player: the end of an attack they had a hand or a stake in, and their pay. */
  record News(UUID player, UUID town, String site, int attacker, int defender, Tier tier, int cause, int dead, int prisoners, int side, int silver, int standing, boolean taken, int foes, int foesLost) {}

  /**
   * The end of an attack, the same for every way of getting there: ground and banners, the garrison and the people, stores
   * and prices, standing with both sides, the war, the grudges, the commander, the chronicle, the rumours, and the news and
   * pay owed to every player with a part in it.
   */
  static void settle(Realm r, WorldBrain b, Realm.Siege s, Realm.War w, WorldBrain.Settlement t, Tier tier, long now) {
    var hold = r.hold(t);
    var from = s.origin == null ? null : b.settlements.get(s.origin);
    var party = Parties.byId(r, s.party);
    int old = t.faction;
    int survivors = party != null ? Math.max(1, party.members) : Math.max(1, s.force / 12);
    var scar = new Scar();
    scar.town = t.id;
    scar.attacker = s.attacker;
    scar.defender = s.defender;
    scar.tier = tier;
    scar.time = now;
    scar.jail = s.origin;
    boolean taken = false;
    w.battles++;
    if (t.state == SState.BESIEGED.ordinal()) t.state = SState.STRAINED.ordinal();
    switch (tier) {
      case SACKED -> {
        r.count(Realm.Stat.FALLS);
        scar.dead = 2 + r.rnd(2 + t.tier * 2);
        int captives = 1 + r.rnd(3);
        for (int i = 0; i < captives; i++) scar.prisoners.add(RESIDENTS[r.rnd(RESIDENTS.length)]);
        var fa = b.factions[s.attacker];
        if (hold != null) {
          hold.morale = Math.max(0, hold.morale - 30);
          hold.losses = Math.min(60, hold.losses + 25 + scar.dead);
          hold.damage = Math.max(hold.damage, 2);
          hold.raided = now;
        }
        switch (w.goal) {
          case Realm.PLUNDER -> {
            if (hold != null) for (int g = 0; g < Realm.G; g++) {
              Economy.add(fa, g, Math.round(hold.stock[g] * 0.8f));
              hold.stock[g] *= 0.2f;
            }
            t.state = SState.BURNING.ordinal();
            t.garrison = Math.max(3, t.garrison / 3);
            if (hold != null) hold.damage = 3;
            r.write(now, Realm.Ch.SIEGE_FELL, s.attacker, old, t, 0);
          }
          case Realm.PURGE -> {
            t.state = SState.FALLEN.ordinal();
            t.garrison = 0;
            if (hold != null) {
              hold.damage = 3;
              for (int g = 0; g < Realm.G; g++) hold.stock[g] = 0;
            }
            Economy.add(fa, Realm.RELICS, 2 + t.tier);
            r.write(now, Realm.Ch.INQUISITION, s.attacker, old, t, 0);
          }
          default -> {
            taken = true;
            t.faction = s.attacker;
            t.state = SState.OCCUPIED.ordinal();
            t.garrison = Math.max(4, survivors * 2);
            if (hold != null) {
              hold.occupier = old;
              hold.unrest = 60;
              for (int g = 0; g < Realm.G; g++) hold.stock[g] *= 0.6f;
            }
            b.claim(t.dim, t.x, t.z, s.attacker, now);
            r.write(now, Realm.Ch.SIEGE_FELL, s.attacker, old, t, 0);
          }
        }
        r.fac[old].grief[s.attacker] = Math.min(100, r.fac[old].grief[s.attacker] + 25);
        w.score = Math.min(100, w.score + 32);
        r.fac[s.attacker].hope = Math.min(95, r.fac[s.attacker].hope + 8);
        r.fac[old].fear = Math.min(100, r.fac[old].fear + 12);
        Gossip.start(r, Realm.W_RAIDED, old, s.attacker, 100, s.attacker, now);
      }
      case PYRRHIC -> {
        scar.dead = 1 + r.rnd(1 + t.tier);
        t.garrison = Math.max(3, t.garrison / 2);
        if (hold != null) {
          hold.damage = Math.max(hold.damage, 1);
          hold.losses = Math.min(60, hold.losses + 10 + scar.dead);
          hold.morale = Math.max(0, hold.morale - 8);
          hold.raided = now;
        }
        w.score = Math.max(-100, w.score - 6);
        r.fac[old].grief[s.attacker] = Math.min(100, r.fac[old].grief[s.attacker] + 12);
        r.write(now, Realm.Ch.SIEGE_PYRRHIC, s.attacker, old, t, 0);
        Gossip.start(r, Realm.W_WEAK, old, -1, 90, s.attacker, now);
      }
      case HELD -> {
        t.garrison = Math.max(3, t.garrison - 4);
        if (hold != null) {
          hold.morale = Math.min(100, hold.morale + 6);
          hold.raided = now;
        }
        w.score = Math.max(-100, w.score - 16);
        r.write(now, Realm.Ch.SIEGE_BROKEN, s.attacker, old, t, 0);
      }
      case CRUSHED -> {
        if (hold != null) hold.morale = Math.min(100, hold.morale + 15);
        if (from != null && from.faction == s.attacker) from.garrison = Math.max(3, from.garrison - 8);
        survivors = 0;
        w.score = Math.max(-100, w.score - 32);
        r.fac[s.attacker].fear = Math.min(100, r.fac[s.attacker].fear + 15);
        r.fac[s.attacker].hope = Math.max(5, r.fac[s.attacker].hope - 15);
        r.fac[old].hope = Math.min(95, r.fac[old].hope + 10);
        r.write(now, Realm.Ch.SIEGE_CRUSHED, s.attacker, old, t, 0);
        // a beaten aggressor often sues for a truce
        if (r.rnd(2) == 0) {
          Diplomacy.sign(r, b, Realm.TRUCE, s.attacker, old, now, 8 + r.rnd(6), -1, 0);
          r.wars.remove(w);
          r.count(Realm.Stat.PEACES);
        }
      }
      case WITHDRAWN -> {}
    }
    if (from != null && from.faction == s.attacker) from.garrison = Math.min(100, from.garrison + survivors / 2);
    r.scars.removeIf(c -> c.town.equals(t.id));
    r.scars.add(scar);
    while (r.scars.size() > MAX_SCARS) r.scars.removeFirst();
    close(r, b, s, t, tier, scar, taken, now);
    b.setDirty();
  }

  /** A host that never fought: paid off, ambushed on the road, relieved, worn out or called home by a peace. */
  static void withdrawn(Realm r, WorldBrain b, Realm.Siege s, WorldBrain.Settlement t, long now) {
    r.write(now, Realm.Ch.SIEGE_WITHDRAWN, s.attacker, s.defender, t, 0);
    close(r, b, s, t, Tier.WITHDRAWN, null, false, now);
  }

  private static void close(Realm r, WorldBrain b, Realm.Siege s, WorldBrain.Settlement t, Tier tier, Scar scar, boolean taken, long now) {
    var party = Parties.byId(r, s.party);
    if (party != null) {
      party.gone = true;
      if (!r.inParties) r.parties.remove(party);
    }
    r.sieges.remove(s);
    r.strays.addAll(s.foes);
    r.strays.addAll(s.guards);
    r.townCool.put(t.id, now + townCooldown());
    if (s.commander != null) r.fates.add(new Realm.Fate(s.commander, tier));
    var players = new java.util.LinkedHashSet<>(s.told.keySet());
    players.addAll(s.side.keySet());
    for (var id : players) {
      int side = s.side.getOrDefault(id, 0);
      int silver = 0, standing = 0;
      boolean defended = tier != Tier.SACKED;
      if (side == DEFEND) {
        silver = defended ? tier == Tier.CRUSHED ? 16 : tier == Tier.WITHDRAWN ? 4 : 10 : 0;
        standing = tier == Tier.CRUSHED ? 14 : defended ? 8 : 3;
        b.adjustEsteem(id, "", s.defender, standing, now);
        b.shiftGrudge(id, "", s.attacker, tier == Tier.WITHDRAWN ? 3 : 8, now);
        if (b.grudge(id, s.defender) > 0) b.shiftGrudge(id, "", s.defender, -10, now);
      } else if (side == ATTACK) {
        silver = tier == Tier.SACKED ? 14 : 0;
        standing = tier == Tier.SACKED ? 10 : 2;
        b.adjustEsteem(id, "", s.attacker, standing, now);
        b.shiftGrudge(id, "", s.defender, 15, now);
      }
      if (r.news.size() >= MAX_PENDING) r.news.removeFirst();
      r.news.add(new News(id, t.id, t.site, s.attacker, s.defender, tier, s.cause, scar == null ? 0 : scar.dead, scar == null ? 0 : scar.prisoners.size(), side, silver, standing, taken, s.foesSent, s.foesLost));
    }
    r.setDirty();
  }

  /** The end-of-raid summary. */
  static List<Component> lines(News n) {
    var out = new ArrayList<Component>();
    var att = Denizens.FACTIONS[n.attacker()].title();
    var def = Denizens.FACTIONS[n.defender()].title();
    out.add(T.tr("§6Battle report • %s • %s", PlaceNames.label(n.town(), n.site()), T.tr(n.tier().label)));
    out.add(T.tr("§7%s against %s. The cause: %s.", att, def, T.tr(CAUSE[n.cause()])));
    if (n.foes() > 0) out.add(T.tr("§7%s of %s attackers fell.", n.foesLost(), n.foes()));
    if (n.taken()) out.add(T.tr("§7%s now holds the town and posts its own guard.", att));
    if (n.dead() > 0 || n.prisoners() > 0) out.add(T.tr("§7Townsfolk dead: %s. Taken prisoner to the raiders' home: %s. Prisoners can be freed.", n.dead(), n.prisoners()));
    if (n.tier() == Tier.SACKED) out.add(T.tr("§7Shelves are half empty and prices are up until the town recovers."));
    if (n.side() == DEFEND) out.add(T.tr("§7Your standing with %s rises by %s.", def, n.standing()));
    if (n.side() == ATTACK) out.add(T.tr("§7Your standing with %s rises by %s, and %s will not forget.", att, n.standing(), def));
    if (n.silver() > 0) out.add(T.tr("§aYour share: %s silver ingots.", n.silver()));
    return out;
  }

  private static void deliver(MinecraftServer server, Realm r) {
    for (var it = r.news.iterator(); it.hasNext(); ) {
      var n = it.next();
      var p = server.getPlayerList().getPlayer(n.player());
      if (p == null || p.tickCount < 100) continue;
      for (var line : lines(n)) Noctis.say(p, line);
      if (n.silver() > 0) {
        give(p, new ItemStack(Foundry.item("silver_ingot"), n.silver()));
        if (n.tier() == Tier.CRUSHED && n.side() == DEFEND) give(p, new ItemStack(Foundry.item(Denizens.FACTIONS[n.defender()].gem())));
        Web.gainXp(p, n.tier() == Tier.CRUSHED ? 220 : 120);
      }
      it.remove();
      r.setDirty();
    }
  }

  private static void give(ServerPlayer p, ItemStack stack) {
    if (!p.getInventory().add(stack)) p.drop(stack, false);
  }

  /** What an attack does to the Nemesis who led it, once the server is at hand. */
  private static void fates(MinecraftServer server, Realm r, long now) {
    if (r.fates.isEmpty()) return;
    if (Nemesis.enabled())
      for (var f : r.fates)
        if (f.tier() != Tier.WITHDRAWN) Nemesis.raidEnd(server, f.nemesis(), f.tier() == Tier.SACKED ? Nemesis.Result.BREACHED : f.tier() == Tier.PYRRHIC ? Nemesis.Result.STALEMATE : Nemesis.Result.REPELLED, now);
    r.fates.clear();
    r.setDirty();
  }

  /** Added to a faction's prices by the state of the town a resident stands in. */
  static int surcharge(Realm r, WorldBrain.Settlement t) {
    if (t == null) return 0;
    var h = r.holds.get(t.id);
    return h == null ? 0 : Math.min(40, h.losses * 2 / 3 + h.damage * 5);
  }

  // ------------------------------------------------------------------ block changes that others may refuse

  /** Places one block as the war would: only with mobGriefing on, only into air, and only if no claim cancels the placement. */
  static boolean place(ServerLevel l, BlockPos pos, BlockState state) {
    if (!EventHooks.canEntityGrief(l, null) || !l.getBlockState(pos).isAir()) return false;
    var before = BlockSnapshot.create(l.dimension(), l, pos);
    l.setBlock(pos, state, 3);
    if (EventHooks.onBlockPlace(FakePlayerFactory.getMinecraft(l), before, Direction.UP)) {
      l.setBlock(pos, Blocks.AIR.defaultBlockState(), 3);
      return false;
    }
    return true;
  }

  /** May a raider break or set fire to this block? Off unless the server asks for it, and then still subject to mobGriefing and claims. */
  static boolean mayDamage(ServerLevel l, LivingEntity by, BlockPos pos) {
    if (!(griefOverride != null ? griefOverride : Config.raidGriefing())) return false;
    return EventHooks.canEntityGrief(l, by) && (by == null || EventHooks.onEntityDestroyBlock(by, pos, l.getBlockState(pos)));
  }

  private static net.minecraft.world.level.block.Block banner(int faction) {
    return switch (Denizens.FACTIONS[faction].color().charAt(1)) {
      case 'c' -> Blocks.RED_BANNER;
      case 'b' -> Blocks.LIGHT_BLUE_BANNER;
      case '6' -> Blocks.ORANGE_BANNER;
      case '5' -> Blocks.PURPLE_BANNER;
      case '9' -> Blocks.BLUE_BANNER;
      case 'e' -> Blocks.YELLOW_BANNER;
      default -> Blocks.GRAY_BANNER;
    };
  }

  // ------------------------------------------------------------------ the tick

  static void tick(MinecraftServer server, Realm r, WorldBrain b, long now) {
    for (var s : new ArrayList<>(r.sieges)) if (s.phase == Realm.ASSAULT && r.sieges.contains(s)) fight(server, r, b, s, now);
    if (now % 100 >= 20 && r.strays.isEmpty()) return;
    if (!r.strays.isEmpty()) {
      for (var l : server.getAllLevels())
        for (var id : r.strays) {
          var e = l.getEntity(id);
          if (e != null) e.discard();
        }
      r.strays.clear();
    }
    fates(server, r, now);
    deliver(server, r);
    for (var p : server.getPlayerList().getPlayers()) {
      if (p.isSpectator()) continue;
      var l = (ServerLevel) p.level();
      int dim = b.dimIfKnown(l.dimension().identifier());
      for (var s : r.sieges) {
        var t = b.settlements.get(s.target);
        if (t == null || t.dim != dim || flat(p, t) > t.radius + 96) continue;
        if (!s.told.containsKey(p.getUUID())) tell(r, b, p, s, t, now);
        else if (s.phase != Realm.ASSAULT) {
          p.sendOverlayMessage(T.tr("§6%s prepares for an attack", PlaceNames.label(t)));
          if (l.getRandom().nextInt(6) == 0) l.playSound(null, t.x, t.y + 2, t.z, SoundEvents.BELL_BLOCK, SoundSource.BLOCKS, 2f, .8f);
        }
        if (s.phase == Realm.ULTIMATUM || s.phase == Realm.MUSTER) scouts(l, r, b, s, t);
      }
      for (var c : r.scars) {
        var t = b.settlements.get(c.town);
        if (t != null && t.dim == dim && flat(p, t) < 80) banner(l, r, c, t);
        var jail = c.jail == null ? null : b.settlements.get(c.jail);
        if (jail != null && jail.dim == dim && !c.prisoners.isEmpty() && flat(p, jail) < 48) prisoners(l, c, jail);
      }
    }
  }

  /** Two outriders look the town over while the host gathers. Cutting them down weakens it. */
  private static void scouts(ServerLevel l, Realm r, WorldBrain b, Realm.Siege s, WorldBrain.Settlement t) {
    if ((s.flags & SCOUTED) != 0 || !l.hasChunkAt(new BlockPos(t.x, t.y, t.z)) || l.getDifficulty() == Difficulty.PEACEFUL) return;
    int made = 0;
    for (int i = 0; i < 2; i++) {
      var m = soldier(l, b, t, s.attacker, angle(b, s, t) + i * .4, Math.clamp(t.radius + 8, 24, 48), i + 3);
      if (m == null) continue;
      m.getPersistentData().putString(SCOUT, s.id.toString());
      m.setCustomName(T.tr("%s §7• %s", Denizens.FACTIONS[s.attacker].title(), T.tr("Outrider")));
      made++;
    }
    if (made > 0) {
      s.flags |= SCOUTED;
      r.setDirty();
    }
  }

  /** The occupier's colours over a town it took; taken down when the town is free or healed. */
  private static void banner(ServerLevel l, Realm r, Scar c, WorldBrain.Settlement t) {
    boolean flies = t.faction == c.attacker && t.state == SState.OCCUPIED.ordinal();
    if (flies && c.banner == Long.MIN_VALUE) {
      for (int i = 0; i < 8; i++) {
        var at = new BlockPos(t.x + (i % 3) * 2 - 2, 0, t.z + (i / 3) * 2 - 2);
        if (!l.hasChunkAt(at)) return;
        var spot = l.getHeightmapPos(Heightmap.Types.MOTION_BLOCKING_NO_LEAVES, at);
        if (place(l, spot, banner(c.attacker).defaultBlockState())) {
          c.banner = spot.asLong();
          r.setDirty();
          return;
        }
      }
    } else if (!flies && c.banner != Long.MIN_VALUE) {
      var at = BlockPos.of(c.banner);
      if (!l.hasChunkAt(at)) return;
      if (l.getBlockState(at).is(banner(c.attacker))) l.setBlock(at, Blocks.AIR.defaultBlockState(), 3);
      c.banner = Long.MIN_VALUE;
      r.setDirty();
    }
  }

  private static void prisoners(ServerLevel l, Scar c, WorldBrain.Settlement jail) {
    var box = new net.minecraft.world.phys.AABB(jail.x - 24, jail.y - 16, jail.z - 24, jail.x + 24, jail.y + 24, jail.z + 24);
    var there = l.getEntitiesOfClass(Denizens.Denizen.class, box, d -> d.getPersistentData().getStringOr(CAPTIVE, "").equals(c.town.toString()));
    for (int i = there.size(); i < c.prisoners.size(); i++) {
      var pos = RaidForces.spot(l, new BlockPos(jail.x, jail.y, jail.z), i * 1.9, 4 + i, i);
      if (pos == null) continue;
      var d = Denizens.spawn(l, pos, c.defender, 0, 1);
      if (d == null) continue;
      d.setNoAi(true);
      d.setCustomName(T.tr("%s §7• %s", c.prisoners.get(i), T.tr("Prisoner")));
      d.setCustomNameVisible(true); // whoever comes to free them has to find them
      d.getPersistentData().putString(CAPTIVE, c.town.toString());
      d.getPersistentData().putString("noctisName", c.prisoners.get(i));
    }
  }

  static boolean free(ServerLevel l, ServerPlayer p, net.minecraft.world.entity.Entity e) {
    var r = Realm.book(l);
    var b = WorldBrain.get(l);
    var key = e.getPersistentData().getStringOr(CAPTIVE, "");
    var name = e.getPersistentData().getStringOr("noctisName", "");
    for (var c : r.scars) {
      if (!c.town.toString().equals(key) || !c.prisoners.remove(name)) continue;
      long now = l.getGameTime();
      var t = b.settlements.get(c.town);
      if (t != null) {
        var h = r.hold(t);
        if (h != null) {
          h.morale = Math.min(100, h.morale + 8);
          h.losses = Math.max(0, h.losses - 6);
        }
      }
      b.adjustEsteem(p.getUUID(), p.getPlainTextName(), c.defender, 6, now);
      b.shiftGrudge(p.getUUID(), p.getPlainTextName(), c.attacker, 6, now);
      give(p, new ItemStack(Foundry.item("silver_ingot"), 3));
      Noctis.say(p, T.tr("§a%s slips away home. %s will hear who opened the door.", name, Denizens.FACTIONS[c.defender].title()));
      e.discard();
      r.setDirty();
      return true;
    }
    e.discard();
    return false;
  }

  // ------------------------------------------------------------------ events

  static void init() {
    var bus = NeoForge.EVENT_BUS;
    bus.addListener(ServerTickEvent.Post.class, Perf.w("Assaults.tick", Assaults::onTick));
    bus.addListener(Assaults::onDeath);
    bus.addListener(Assaults::onJoin);
    bus.addListener(Assaults::onInteract);
    bus.addListener(Assaults::onTarget);
    bus.addListener((RegisterCommandsEvent e) -> register(e.getDispatcher()));
  }

  private static void onTick(ServerTickEvent.Post e) {
    var server = e.getServer();
    if (server.getTickCount() % 20 != 13 || !Config.brain()) return;
    var level = server.overworld();
    tick(server, Realm.book(server), WorldBrain.get(level), level.getGameTime());
  }

  static void onDeath(LivingDeathEvent e) {
    if (!(e.getEntity() instanceof Mob m) || !(m.level() instanceof ServerLevel l)) return;
    var tag = m.getPersistentData();
    var foe = tag.getStringOr(FOE, "");
    var guard = tag.getStringOr(GUARD, "");
    var scout = tag.getStringOr(SCOUT, "");
    if (foe.isEmpty() && guard.isEmpty() && scout.isEmpty()) return;
    var r = Realm.book(l);
    var id = !foe.isEmpty() ? foe : !guard.isEmpty() ? guard : scout;
    Realm.Siege s = null;
    for (var x : r.sieges) if (x.id.toString().equals(id)) s = x;
    if (s == null) return;
    var killer = e.getSource().getEntity() instanceof ServerPlayer p ? p : null;
    if (!scout.isEmpty()) {
      s.force = Math.max(0, s.force - Math.max(4, s.force / 10));
      if (killer != null) s.side.putIfAbsent(killer.getUUID(), DEFEND);
    } else if (!foe.isEmpty()) {
      s.foes.remove(m.getUUID());
      s.foesLost++;
      if (killer != null) {
        s.side.putIfAbsent(killer.getUUID(), DEFEND);
        if (tag.getIntOr("noctisCommander", 0) == 1 && s.commander != null) {
          Nemesis.raidDeath(l.getServer(), s.commander, l, killer.getUUID(), m.blockPosition(), l.getGameTime());
          s.commander = null;
        }
      }
    } else {
      s.guards.remove(m.getUUID());
      s.guardsLost++;
      if (killer != null) s.side.putIfAbsent(killer.getUUID(), ATTACK);
    }
    r.setDirty();
  }

  /** A player who took a side is not hunted by that side, whatever their reputation says. */
  static void onTarget(net.neoforged.neoforge.event.entity.living.LivingChangeTargetEvent e) {
    if (!(e.getNewAboutToBeSetTarget() instanceof ServerPlayer p) || !(p.level() instanceof ServerLevel l)) return;
    var tag = e.getEntity().getPersistentData();
    var foe = tag.getStringOr(FOE, "");
    var guard = tag.getStringOr(GUARD, "");
    if (foe.isEmpty() && guard.isEmpty()) return;
    for (var s : Realm.book(l).sieges)
      if (s.id.toString().equals(foe.isEmpty() ? guard : foe) && s.side.getOrDefault(p.getUUID(), 0) == (foe.isEmpty() ? DEFEND : ATTACK)) e.setCanceled(true);
  }

  /** A body of a fight that is over, read back from a chunk, leaves. */
  static void onJoin(EntityJoinLevelEvent e) {
    if (!e.loadedFromDisk() || !(e.getLevel() instanceof ServerLevel l) || !(e.getEntity() instanceof Mob m)) return;
    var tag = m.getPersistentData();
    var id = tag.getStringOr(FOE, tag.getStringOr(GUARD, tag.getStringOr(SCOUT, "")));
    if (id.isEmpty()) return;
    for (var s : Realm.book(l).sieges) if (s.id.toString().equals(id) && (s.foes.contains(m.getUUID()) || s.guards.contains(m.getUUID()) || !tag.getStringOr(SCOUT, "").isEmpty())) return;
    m.discard();
  }

  static void onInteract(PlayerInteractEvent.EntityInteract e) {
    if (!(e.getEntity() instanceof ServerPlayer p) || !(p.level() instanceof ServerLevel l) || e.getHand() != net.minecraft.world.InteractionHand.MAIN_HAND) return;
    if (e.getTarget().getPersistentData().getStringOr(CAPTIVE, "").isEmpty()) return;
    e.setCanceled(true);
    e.setCancellationResult(net.minecraft.world.InteractionResult.SUCCESS);
    free(l, p, e.getTarget());
  }

  private static void register(com.mojang.brigadier.CommandDispatcher<net.minecraft.commands.CommandSourceStack> d) {
    var siege = net.minecraft.commands.Commands.literal("siege").executes(c -> {
      list(c.getSource().getPlayerOrException());
      return 1;
    });
    for (var act : new String[] {"defend", "attack", "warn", "pay", "sabotage"})
      siege.then(net.minecraft.commands.Commands.literal(act).then(net.minecraft.commands.Commands.argument("code", com.mojang.brigadier.arguments.StringArgumentType.word()).executes(c -> {
        var p = c.getSource().getPlayerOrException();
        var code = com.mojang.brigadier.arguments.StringArgumentType.getString(c, "code");
        boolean ok = switch (act) {
          case "defend" -> side(p, code, DEFEND);
          case "attack" -> side(p, code, ATTACK);
          case "warn" -> warn(p, code);
          case "pay" -> pay(p, code);
          default -> sabotage(p, code);
        };
        return ok ? 1 : 0;
      })));
    d.register(net.minecraft.commands.Commands.literal("noctis").then(siege));
  }
}
