package br.noctis;

import br.noctis.NemesisData.Mem;
import br.noctis.NemesisData.Rec;
import br.noctis.NemesisData.State;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.Random;
import java.util.UUID;
import net.minecraft.core.BlockPos;
import net.minecraft.core.component.DataComponents;
import net.minecraft.core.particles.DustParticleOptions;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.network.chat.Component;
import net.minecraft.network.chat.MutableComponent;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.sounds.SoundSource;
import net.minecraft.tags.DamageTypeTags;
import net.minecraft.world.Difficulty;
import net.minecraft.world.effect.MobEffects;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.EntitySpawnReason;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.entity.item.ItemEntity;
import net.minecraft.world.entity.projectile.Projectile;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.item.component.ItemLore;
import net.neoforged.bus.api.EventPriority;
import net.neoforged.neoforge.common.NeoForge;
import net.neoforged.neoforge.event.entity.EntityJoinLevelEvent;
import net.neoforged.neoforge.event.entity.living.LivingDamageEvent;
import net.neoforged.neoforge.event.entity.living.LivingIncomingDamageEvent;
import net.neoforged.neoforge.event.entity.player.PlayerInteractEvent;
import net.neoforged.neoforge.event.server.ServerStoppedEvent;
import net.neoforged.neoforge.event.tick.ServerTickEvent;

/**
 * The bodies of the Nemesis system (docs/NEMESIS.md section 6): what a named individual looks like when it stands in the world, how
 * it comes to stand there, and how its traits change the fight.
 *
 * <p>A body is an ordinary mob (a fiend rig for the Houses and the Packs, a clan raider for the Orders) tied to its record by the
 * {@code noctisNemesis} tag. What the client needs to draw it (faction, rank, scars) rides on the style insertion of its custom name,
 * which is synced for free. Behaviour is in three places: {@link #think} twice a second for the bodies that are loaded,
 * {@link #incoming} for damage in and out, and {@link #landed} for what a blow does after it lands.
 *
 * <p>Survival rules, so that nobody is farmed: no encounter under Blood Level 5 (3 when there is unfinished business), never of a rank
 * above what the level allows, never near the player's bed, one encounter a day at most and three quiet days after a Nemesis has
 * killed the player; a body that kills the player walks away; while the player is under level 15 no single blow of a Nemesis takes
 * more than 35 percent of their health.
 */
final class NemesisBody {
  private NemesisBody() {}

  static final String TAG = "noctisNemesis", AMBIENT = "noctisNemAmbient", THRALL = "noctisThrall";
  static final String INSERT = "noctis.nemesis:";

  /** The fiend that plays each rank of the Houses and of the Packs. The Orders are clan raiders. */
  static final String[][] KINDS = {
    {"feral_vampire", "feral_vampire", "grave_knight", "grave_champion", "grave_herald", "vampire_matriarch"},
    {"young_werewolf", "wild_werewolf", "scarred_werewolf", "feral_brute", "packlord_werewolf", "packlord_werewolf"}
  };
  /** Health by rank as a multiple of 30. */
  static final double[] HEALTH = {1, 1, 1.35, 2, 3.5, 6, 8};

  static final int MIN_LEVEL = 5, REVENGE_LEVEL = 3, SAFE_LEVEL = 15;
  static final long ENCOUNTER_GAP = Nemesis.DAY, AFTER_DEATH = 3 * Nemesis.DAY, IDLE_LIFE = 3600;
  static final float HIT_CAP = .35f;

  /** Tests and the capture scene switch the roaming encounters off so that only what they spawn exists. */
  static boolean encounters = true;

  /** Runtime state of a loaded body. */
  static final class Live {
    UUID player, avenge, cub;
    long graceUntil, rashUntil, wildUntil, guardUntil, avengeUntil;
    int called, fed;
    final net.minecraft.resources.ResourceKey<net.minecraft.world.level.Level> dim;
    long born, lastFight, leaveAt = -1, stepAt, snareAt, snareDue, missing, barkAt;
    String lastBark = "";
    double snareX, snareZ;
    boolean engaged, parleyed, revealed, rushed, trap;
    /** The temperament's state (NemesisArc): the next move, whether it has fled, kept its honour, set its snares, or is in a frenzy. */
    long arcAt;
    boolean fledArc, honoured, webbed, frenzy, back;
    int calls;
    /** How it came (NemesisEncounters), the terms of a duel (0 none, 1 to yield, 2 to the death), the animal it holds and when its trap last bit. */
    NemesisEncounters.Kind kind = NemesisEncounters.Kind.PARLEY;
    int duel;
    UUID hostage;
    String hostageName = "";
    long trapAt;
    final List<UUID> minions = new ArrayList<>();

    Live(net.minecraft.resources.ResourceKey<net.minecraft.world.level.Level> dim, long now) {
      this.dim = dim;
      born = lastFight = now;
    }
  }

  static final Map<UUID, Live> LIVE = new HashMap<>();

  static void init() {
    var bus = NeoForge.EVENT_BUS;
    bus.addListener(NemesisBody::onJoin);
    bus.addListener(net.neoforged.neoforge.event.tick.ServerTickEvent.Post.class, Perf.w("NemesisBody.onTick", NemesisBody::onTick));
    bus.addListener(NemesisBody::incoming);
    bus.addListener(EventPriority.LOW, NemesisBody::cap);
    bus.addListener(NemesisBody::landed);
    bus.addListener(NemesisBody::bribe);
    bus.addListener((ServerStoppedEvent e) -> LIVE.clear());
    NemesisQuirks.init();
    NemesisScenes.init();
  }

  // ------------------------------------------------------------------ what it looks like

  /** The name over its head: rank and name in the colour of its faction, with what the renderer needs in the insertion. */
  static Component title(Rec n) {
    var inner = Component.empty().append(Nemesis.rankName(n.bloc(), n.rank)).append(" ").append(n.name);
    String ins = INSERT + n.faction + ":" + n.rank + ":" + n.scars + ":" + NemesisLook.seed(n) + ":" + (n.traits & 0xfff) + ":" + NemesisPersona.look(n);
    return T.col(Denizens.FACTIONS[n.faction].color(), inner).withStyle(s -> s.withInsertion(ins));
  }

  /** {faction, rank, scars, seed, traits, look} from a name made by {@link #title}, or null. {@code look} packs the scar sites, the sash and the trophies (NemesisPersona#look). */
  static int[] look(Component name) {
    if (name == null) return null;
    var ins = name.getStyle().getInsertion();
    if (ins == null || !ins.startsWith(INSERT)) return null;
    var parts = ins.substring(INSERT.length()).split(":");
    if (parts.length != 6) return null;
    var out = new int[6];
    try {
      for (int i = 0; i < 6; i++) out[i] = Integer.parseInt(parts[i]);
    } catch (NumberFormatException e) {
      return null;
    }
    out[0] = Math.clamp(out[0], 0, NemesisData.F - 1);
    out[1] = Math.clamp(out[1], 1, Nemesis.MAX_RANK);
    return out;
  }

  static float scale(Rec n) {
    float jitter = ((n.seed >>> 4) & 7) / 7f * .04f - .02f;
    return Math.clamp(.97f + .026f * (n.rank - 1) + jitter, .95f, 1.12f);
  }

  static String kind(int bloc, int rank) {
    return KINDS[bloc][Math.clamp(rank, 1, Nemesis.MAX_RANK) - 1];
  }

  /** Gives a body the size, health and strength of its record. A raid's leaders keep the numbers the raid gave them. */
  static void dress(Mob m, Rec n) {
    var tag = m.getPersistentData();
    tag.putString(TAG, n.id.toString());
    set(m, Attributes.SCALE, scale(n));
    int bloc = n.bloc();
    if (bloc == 0 && has(n, 3)) set(m, Attributes.KNOCKBACK_RESISTANCE, .5);
    if (bloc == 2 && has(n, 2) && tag.getIntOr("noctisNemPlate", 0) == 0) {
      var speed = m.getAttribute(Attributes.MOVEMENT_SPEED);
      if (speed != null) {
        speed.setBaseValue(speed.getBaseValue() * 5 / 6);
        tag.putInt("noctisNemPlate", 1);
      }
    }
    // the Avenger of an Orphaned House (Seat#orphan) is dressed again when it is named, and hits a third harder
    boolean avenger = n.epithet == NemesisData.Epithet.AVENGER;
    int dressed = n.rank + (avenger ? 8 : 0);
    var plated = m.getAttribute(Attributes.MOVEMENT_SPEED);
    if (plated != null) {
      var key = net.minecraft.resources.Identifier.fromNamespaceAndPath("noctis", "nemesis_plates");
      if (NemesisArc.speed(n) < 1) plated.addOrReplacePermanentModifier(new net.minecraft.world.entity.ai.attributes.AttributeModifier(key, NemesisArc.speed(n) - 1, net.minecraft.world.entity.ai.attributes.AttributeModifier.Operation.ADD_MULTIPLIED_TOTAL));
      else plated.removeModifier(key);
    }
    arm(m, n);
    if (RaidForces.unit(m) || tag.getIntOr("noctisNemDressed", 0) == dressed) return;
    tag.putInt("noctisNemDressed", dressed);
    // The body is made as a fiend first, and a fiend may have risen with the world or rolled an Elite (virtual health, x3): none of that is the Nemesis's health.
    Might.forgetRise(m);
    set(m, Attributes.MAX_HEALTH, 30 * HEALTH[n.rank] * (avenger ? 1.2 : 1));
    set(m, Attributes.ATTACK_DAMAGE, (3.5 + n.rank) * (avenger ? 1.35 : 1));
    NemesisPersona.fight(m, n);
    // A named enemy is as tall as the world of the player it hunts and taller than a raider (docs/MIGHT.md).
    Might.rezone(m, Might.nearestLevel(m.level(), m.position()), Might.NEMESIS_HP_EASE, Might.NEMESIS_DMG_EASE, true);
    m.setHealth(m.getMaxHealth());
  }

  /**
   * A long weapon reaches further and a short one less, as the body shows it: the game reads a mob's reach from the item in its hand,
   * which is never drawn on a Nemesis (its own weapon is part of the model).
   */
  static void arm(Mob m, Rec n) {
    var spec = NemesisLook.read(look(title(n)));
    float reach = NemesisLook.reach(NemesisLook.grip(spec));
    var stack = m.getMainHandItem();
    if (reach == 0) {
      stack.remove(DataComponents.ATTACK_RANGE);
      return;
    }
    if (stack.isEmpty()) {
      stack = new ItemStack(Items.STICK);
      m.setItemSlot(net.minecraft.world.entity.EquipmentSlot.MAINHAND, stack);
      m.setDropChance(net.minecraft.world.entity.EquipmentSlot.MAINHAND, 0);
    }
    stack.set(DataComponents.ATTACK_RANGE, new net.minecraft.world.item.component.AttackRange(0, reach, 0, reach, 0, 1));
  }

  /** The commander or the champion of a raid is this Nemesis: it wears its name, and is watched like any other body. */
  static void lead(ServerLevel l, Mob m, UUID id) {
    if (!Nemesis.enabled()) return;
    var d = Nemesis.data(l.getServer());
    var n = d.get(id);
    if (n == null) return;
    dress(m, n);
    m.setCustomName(title(n));
    n.entity = m.getUUID();
    Nemesis.seen(n, WorldBrain.get(l).dim(l.dimension().identifier()), m.blockPosition().asLong(), Nemesis.clock(d, l.getGameTime()));
    d.setDirty();
    live(m).parleyed = true;
  }

  /** The champion of a raid, whose first three traits get their perk from RaidForces.champion. */
  static boolean coded(Mob m) {
    return RaidForces.unit(m) && RaidForces.roleOf(m) == RaidForces.Role.CHAMPION;
  }

  /** A runner the raid's pack-caller has just howled for. */
  static void runner(Mob leader, Mob runner) {
    live(leader).minions.add(runner.getUUID());
  }

  private static void set(Mob m, net.minecraft.core.Holder<net.minecraft.world.entity.ai.attributes.Attribute> a, double value) {
    var at = m.getAttribute(a);
    if (at != null) at.setBaseValue(value);
  }

  static boolean has(Rec n, int bit) {
    return (n.traits & (1 << bit)) != 0;
  }

  // ------------------------------------------------------------------ putting one in the world

  /** A body of the Nemesis at a position, dressed and linked to its record. Null when nothing could be made. */
  static Mob spawn(ServerLevel l, Rec n, BlockPos at) {
    int bloc = n.bloc();
    Mob m;
    if (bloc == 2) m = Clans.spawn(l, at, 3, has(n, 5) || NemesisPersona.of(n).weapon() == NemesisLook.CROSSBOW ? 1 : 0);
    else {
      int i = Fiends.indexOf(kind(bloc, n.rank));
      if (i < 0) return null;
      if (!(Fiends.HOLDERS.get(i).get().create(l, EntitySpawnReason.EVENT) instanceof Mob made)) return null;
      m = made;
      m.snapTo(at.getX() + .5, at.getY(), at.getZ() + .5, l.getRandom().nextFloat() * 360, 0);
      m.finalizeSpawn(l, l.getCurrentDifficultyAt(at), EntitySpawnReason.EVENT, null);
      if (!l.addFreshEntity(m)) return null;
    }
    if (m == null) return null;
    Nemesis.link(n, m);
    var d = Nemesis.data(l.getServer());
    Nemesis.seen(n, WorldBrain.get(l).dim(l.dimension().identifier()), at.asLong(), Nemesis.clock(d, l.getGameTime()));
    d.setDirty();
    live(m);
    return m;
  }

  static Live live(Mob m) {
    return LIVE.computeIfAbsent(m.getUUID(), k -> new Live(m.level().dimension(), m.level().getGameTime()));
  }

  /** The loaded body of a record, or null. */
  static Mob find(MinecraftServer s, Rec n) {
    if (n.entity == null) return null;
    for (var l : s.getAllLevels()) if (l.getEntity(n.entity) instanceof Mob m && m.isAlive() && !m.isRemoved()) return m;
    return null;
  }

  /** The body leaves the world without dying: smoke, and the record keeps no body. */
  static void vanish(ServerLevel l, Mob m) {
    l.sendParticles(ParticleTypes.LARGE_SMOKE, m.getX(), m.getY() + 1, m.getZ(), 24, .35, .7, .35, .02);
    var lv = LIVE.remove(m.getUUID());
    if (lv != null) for (var id : lv.minions) if (l.getEntity(id) instanceof Mob minion) minion.discard();
    var d = Nemesis.data(l.getServer());
    var n = Nemesis.bodyOf(d, m);
    if (n != null && m.getUUID().equals(n.entity)) {
      n.entity = null;
      d.setDirty();
    }
    Nemesis.FIGHTS.values().removeIf(x -> x.mob().equals(m.getUUID()));
    m.discard();
  }

  static void onJoin(EntityJoinLevelEvent e) {
    if (e.getLevel().isClientSide() || !(e.getEntity() instanceof Mob m)) return;
    if (!m.getPersistentData().getStringOr(TAG, "").isEmpty()) live(m);
  }

  // ------------------------------------------------------------------ roaming encounters

  /** The highest rank that may come looking for a player of a Blood Level. */
  static int rankCap(int level) {
    return Math.clamp(2 + level / 10, 2, 5);
  }

  static boolean remembers(Rec n, UUID player, Mem... kinds) {
    for (var memory : n.memory) if (player.equals(memory.player)) for (var k : kinds) if (memory.kind == k) return true;
    return false;
  }

  /** The newest memory a Nemesis has of a player, or null. */
  static NemesisData.Memory newest(Rec n, UUID player) {
    NemesisData.Memory out = null;
    for (var memory : n.memory) if (player.equals(memory.player)) out = memory;
    return out;
  }

  /**
   * How much a Nemesis wants to meet a player now. 0: it stays home. {@code owner} is the faction that holds the ground,
   * {@code rung} the grudge rung of the Nemesis' faction with the player, {@code pact} the player's own bloc (-1 none) and
   * {@code met} whether any Nemesis has ever come for them: somebody who has never met one is found by a minor one of a rival pact,
   * so that the system introduces itself.
   */
  static int appetite(Rec n, UUID player, int level, int owner, int rung, boolean truce, int pact, boolean met) {
    if (truce || n.state != State.ALIVE || n.turned != null || n.rank > rankCap(level)) return 0;
    int w = 0;
    if (remembers(n, player, Mem.KILLED_YOU, Mem.YOU_FLED)) w += 8;
    if (remembers(n, player, Mem.HUMILIATED, Mem.BETRAYED)) w += 10;
    if (remembers(n, player, Mem.YOU_KILLED_KIN)) w += 3;
    if (remembers(n, player, Mem.SPARED)) w += 1;
    if (n.avenges != null && n.avenges.equals(player)) w += 14;
    if (NemesisFate.traitor(n, player)) w += 20;
    if (n.bounty > 0 && remembers(n, player, Mem.KILLED_YOU, Mem.YOU_KILLED_KIN, Mem.HUMILIATED)) w += 4;
    if (w == 0 && level < MIN_LEVEL) return 0;
    if (rung >= 3) w += rung;
    if (w == 0 && n.bloc() == pact) return 0;
    if (owner == n.faction) w += 2;
    if (w == 0 && !met && n.rank == 2) w = 1;
    if (w > 0 && n.bloc() == 1 && has(n, 6)) w *= 2;
    return w;
  }

  /** May anything come looking for this player at all, right now? */
  static boolean open(ServerPlayer p, ServerLevel l, long gameNow) {
    if (!p.isAlive() || p.isSpectator() || p.isCreative() || Noctis.get(p, "path") == 0) return false;
    if (l.getDifficulty() == Difficulty.PEACEFUL || Web.level(p) < REVENGE_LEVEL) return false;
    if (Noctis.data(p).getLongOr("nemNext", 0) > gameNow) return false;
    if (Dialogue.SESSIONS.containsKey(p.getUUID()) || NemesisTalk.SESSIONS.containsKey(p.getUUID())) return false;
    for (var lv : LIVE.values()) if (p.getUUID().equals(lv.player)) return false;
    return !NemesisQuirks.veiledFor(p.getUUID());
  }

  private static boolean atHome(ServerPlayer p, ServerLevel l) {
    var cfg = p.getRespawnConfig();
    return cfg != null && cfg.respawnData().dimension() == l.dimension() && cfg.respawnData().pos().distSqr(p.blockPosition()) < 48 * 48;
  }

  static boolean met(ServerPlayer p) {
    return Noctis.data(p).getIntOr("nemMet", 0) == 1;
  }

  private static void director(MinecraftServer s, long gt) {
    if (!encounters) return;
    var d = Nemesis.data(s);
    long now = Nemesis.clock(d, gt);
    for (var p : s.getPlayerList().getPlayers()) {
      var l = (ServerLevel) p.level();
      if (!open(p, l, gt)) continue;
      // one that has left its clan and wants to speak with this player comes first
      Rec pick = null;
      if (!atHome(p, l)) for (var list : d.fac) for (var n : list) if (p.getUUID().equals(n.defect) && find(s, n) == null) pick = n;
      boolean day = l.isBrightOutside();
      int chance = pick != null ? 4 : met(p) ? (day ? 36 : 14) : (day ? 48 : 20);
      if (l.getRandom().nextInt(chance) != 0) continue;
      if (pick == null) {
        // a world that has never needed its rosters draws them now
        for (int f = 0; f < NemesisData.F; f++) Nemesis.ensureSeeded(d, f, now);
        pick = choose(s, d, p, l);
      }
      if (pick == null) continue;
      var kind = pick.defect != null ? NemesisEncounters.Kind.PARLEY : kindFor(d, pick, p, l, now);
      encounter(p, l, pick, gt, kind);
    }
  }

  /** How this Nemesis comes to this player now (NemesisEncounters). */
  static NemesisEncounters.Kind kindFor(NemesisData d, Rec n, ServerPlayer p, ServerLevel l, long now) {
    var tag = Noctis.data(p);
    var brain = WorldBrain.get(l.getServer());
    int dim = brain.dim(l.dimension().identifier());
    var ctx = new NemesisEncounters.Ctx(Web.level(p), atHome(p, l), Peace.truced(l, p.getUUID(), n.faction, l.getGameTime()), !l.isBrightOutside(), NemesisEncounters.haunted(tag, dim, p.blockPosition()),
        NemesisEncounters.pet(p) != null, Noctis.get(p, "path"), brain.rung(p.getUUID(), n.faction), NemesisEncounters.condemned(d, n), frail(p), NemesisArc.tempts(p));
    // a coward that was beaten comes back for its answer, and a mercy that turned sour comes with a knife
    if (n.ret && NemesisArc.of(n) == NemesisArc.Type.COWARD || NemesisFate.traitor(n, p.getUUID())) return NemesisEncounters.Kind.AMBUSH;
    return NemesisEncounters.pick(n, p.getUUID(), ctx, NemesisEncounters.past(tag), now, new java.util.Random(l.getRandom().nextLong()));
  }

  /**
   * How much a player is caught at a weakness right now, 0 to 3: hurt below 60 percent, hungry, in no armour to speak of. Three is a player
   * who is hurt, starving and bare. The director only uses it when somebody is already coming (docs/NEMESIS.md, "Depth round": fairness).
   */
  static int frail(ServerPlayer p) {
    int n = 0;
    if (p.getHealth() < p.getMaxHealth() * .6f) n++;
    if (p.getFoodData().getFoodLevel() <= 6) n++;
    if (p.getArmorValue() < 4) n++;
    return n;
  }

  static Rec choose(MinecraftServer s, NemesisData d, ServerPlayer p, ServerLevel l) {
    var brain = WorldBrain.get(s);
    int owner = WorldBrain.owner(l, p.blockPosition());
    int level = Web.level(p), pact = Noctis.get(p, "path") - 1;
    boolean home = atHome(p, l), met = met(p);
    boolean spoiled = l.isRainingAt(p.blockPosition().above()) || Quests.count(p, "minecraft:rotten_flesh") > 0;
    var options = new ArrayList<Rec>();
    var weights = new ArrayList<Integer>();
    int total = 0;
    for (int f = 0; f < NemesisData.F; f++) {
      boolean truce = Peace.truced(l, p.getUUID(), f, l.getGameTime());
      int rung = brain.rung(p.getUUID(), f);
      for (var n : d.fac[f]) {
        boolean tracker = n.bloc() == 1 && has(n, 6), spy = n.bloc() == 0 && has(n, 5);
        // a bed is safe from all of them but the two that know how to find it, and from those too while the player is new
        if (home && (!(tracker || spy) || level < SAFE_LEVEL || newest(n, p.getUUID()) == null)) continue;
        if (tracker && spoiled) continue;
        int w = appetite(n, p.getUUID(), level, owner, rung, truce, pact, met);
        if (w > 0 && !truce && n.knowledge(p.getUUID()) >= 1) {
          var type = NemesisArc.of(n);
          if (type == NemesisArc.Type.COLLECTOR && NemesisArc.tempts(p)) w += 6;
          if (type == NemesisArc.Type.ZEALOT && NemesisArc.hunts(n, pact + 1)) w += 6;
        }
        if (w <= 0 || find(s, n) != null) continue;
        options.add(n);
        weights.add(w);
        total += w;
      }
    }
    if (total <= 0) return null;
    int roll = l.getRandom().nextInt(total);
    for (int i = 0; i < options.size(); i++) if ((roll -= weights.get(i)) < 0) return options.get(i);
    return null;
  }

  /** The Nemesis walks into the player's life: a body some twenty blocks away, coming their way. A Veiled one comes as a resident. */
  static Mob encounter(ServerPlayer p, ServerLevel l, Rec n, long gt) {
    return encounter(p, l, n, gt, NemesisEncounters.Kind.PARLEY);
  }

  /** As above, in the manner of a kind: an ambush comes close and from behind, a chase steps out beside the player, a trap carries the player's weakness, a hostage holds an animal. */
  static Mob encounter(ServerPlayer p, ServerLevel l, Rec n, long gt, NemesisEncounters.Kind kind) {
    var rng = l.getRandom();
    BlockPos at = null;
    int far = kind == NemesisEncounters.Kind.AMBUSH ? 9 : kind == NemesisEncounters.Kind.CHASE ? 6 : 18;
    double facing = Math.toRadians(p.getYRot() + 90);
    for (int i = 0; i < 6 && at == null; i++)
      at = RaidForces.spot(l, p.blockPosition(), kind == NemesisEncounters.Kind.AMBUSH ? facing + Math.PI + (rng.nextDouble() - .5) : rng.nextDouble() * Math.PI * 2, far + rng.nextInt(kind == NemesisEncounters.Kind.PARLEY ? 9 : 4), i);
    if (at == null || Math.abs(at.getY() - p.getBlockY()) > 16) return null;
    Mob m;
    if (n.bloc() == 0 && has(n, 10) && !p.getUUID().equals(n.defect) && !NemesisQuirks.sunlit(l, at)) {
      m = NemesisQuirks.veil(p, l, n, at);
      if (m == null) return null;
    } else {
      m = spawn(l, n, at);
      if (m == null) return null;
      live(m).player = p.getUUID();
      m.getPersistentData().putInt(AMBIENT, 1);
    }
    var lv = live(m);
    lv.kind = kind;
    if (kind == NemesisEncounters.Kind.TRAP) lv.trap = true;
    if (kind == NemesisEncounters.Kind.HOSTAGE && !NemesisScenes.seize(p, m, lv)) lv.kind = NemesisEncounters.Kind.PARLEY;
    if (kind == NemesisEncounters.Kind.AMBUSH || kind == NemesisEncounters.Kind.VENGEANCE) {
      // a duellist comes alone: it holds that it is a fight between two people
      var type = NemesisArc.of(n);
      int escort = n.bloc() == 2 ? 0 : type == NemesisArc.Type.DUELIST ? 0 : 2;
      if (n.ret && type == NemesisArc.Type.COWARD) {
        // the coward is back, healed, with friends
        escort = 3;
        n.ret = false;
        lv.back = true;
        Noctis.say(p, T.tr("§7%s has come back, and not alone.", title(n)));
      }
      if (escort > 0) summon(l, m, lv, n.bloc() == 0 ? "ghoul" : n.bloc() == 1 ? "young_werewolf" : "feral_vampire", escort);
      Noctis.buff(m, MobEffects.STRENGTH, 400, 0);
    }
    if (kind == NemesisEncounters.Kind.PARLEY && n.ret && NemesisArc.of(n) == NemesisArc.Type.COWARD) n.ret = false;
    NemesisEncounters.record(Noctis.data(p), lv.kind, Nemesis.clock(Nemesis.data(l.getServer()), gt));
    m.getNavigation().moveTo(p, 1);
    Noctis.data(p).putLong("nemNext", gt + ENCOUNTER_GAP);
    Noctis.data(p).putInt("nemMet", 1);
    p.sendOverlayMessage(T.tr("§7You are being watched."));
    return m;
  }

  /** A Nemesis has just killed this player: the body walks away and the player is left alone for three days. */
  static void slew(ServerPlayer p, Mob m) {
    Noctis.data(p).putLong("nemNext", p.level().getGameTime() + AFTER_DEATH);
    NemesisQuirks.hint(p);
    if (!RaidForces.unit(m)) live(m).leaveAt = p.level().getGameTime() + 100;
  }

  /** Killing the same player again within three days is worth a quarter of the first time. */
  static boolean stale(Rec n, UUID player, long now) {
    if (n == null) return false;
    for (var memory : n.memory) if (memory.kind == Mem.KILLED_YOU && player.equals(memory.player) && now - memory.time < AFTER_DEATH) return true;
    return false;
  }

  // ------------------------------------------------------------------ what it says

  /** The line a Nemesis opens with, from the newest thing it remembers of the player (NemesisLines). */
  static MutableComponent greeting(Rec n, UUID player) {
    return NemesisLines.greeting(null, n, player, "?", Long.MAX_VALUE / 2, new Random(n.seed ^ player.hashCode()));
  }

  static void speak(ServerPlayer p, Rec n) {
    var l = (ServerLevel) p.level();
    var d = Nemesis.data(l.getServer());
    var line = NemesisLines.greeting(d, n, p.getUUID(), p.getPlainTextName(), Nemesis.clock(d, l.getGameTime()), new Random(l.getRandom().nextLong()), new NemesisRecall.Here(Nemesis.dim(l), p.blockPosition().asLong()));
    if (line != null) Noctis.say(p, T.tr("%s: %s", title(n), line));
  }

  // ------------------------------------------------------------------ rank-ups

  /** Records that rose a rank since the last check. Filled by Nemesis.promote, drained by the tick. */
  static final List<UUID> ROSE = new ArrayList<>();

  static void rose(Rec n) {
    if (ROSE.size() < 64) ROSE.add(n.id);
  }

  /** Tells the players who know a Nemesis that it has risen, with its sound. Returns how many messages went out. */
  static int announce(MinecraftServer s, NemesisData d) {
    if (ROSE.isEmpty()) return 0;
    int told = 0;
    for (var id : ROSE) {
      var n = d.get(id);
      if (n == null || !n.state.seated()) continue;
      var body = find(s, n);
      if (body != null) {
        dress(body, n);
        body.setCustomName(title(n));
      }
      for (var p : s.getPlayerList().getPlayers()) {
        if (n.knowledge(p.getUUID()) < 1) continue;
        Sounds.to(p, "nemesis.rank_up", 1, 1);
        Noctis.say(p, T.tr("§6%s has risen to %s.", n.name, Nemesis.rankName(n.bloc(), n.rank)));
        told++;
      }
    }
    ROSE.clear();
    return told;
  }

  // ------------------------------------------------------------------ trophies

  static final String[] TROPHIES = {"nemesis_signet", "nemesis_claws", "nemesis_badge"};

  static ItemStack trophy(Rec n) {
    var item = Foundry.item(TROPHIES[n.bloc()]);
    var out = new ItemStack(item);
    var name =
        switch (n.bloc()) {
          case 0 -> T.tr("Signet of %s", n.name);
          case 1 -> T.tr("Claws of %s", n.name);
          default -> T.tr("Badge of %s", n.name);
        };
    out.set(DataComponents.CUSTOM_NAME, name.withStyle(s -> s.withItalic(false)));
    var lore = new ArrayList<Component>();
    lore.add(T.tr("§7%s of %s", Nemesis.rankName(n.bloc(), n.rank), Denizens.FACTIONS[n.faction].title()));
    if (n.kills > 0) lore.add(T.tr("§8Lives taken: %s", n.kills));
    lore.add(T.tr("§8A rival bloc will accept it as tribute."));
    out.set(DataComponents.LORE, new ItemLore(lore));
    return out;
  }

  /** The trophy slot of the inventory that pays a tribute to faction f: a trophy taken from another bloc. -1 when there is none. */
  static int tributeSlot(ServerPlayer p, int f) {
    int bloc = WorldBrain.bloc(f);
    var inv = p.getInventory();
    for (int i = 0; i < inv.getContainerSize(); i++) {
      var stack = inv.getItem(i);
      if (stack.isEmpty()) continue;
      var path = BuiltInRegistries.ITEM.getKey(stack.getItem()).getPath();
      for (int b = 0; b < 3; b++) if (b != bloc && TROPHIES[b].equals(path)) return i;
    }
    return -1;
  }

  // ------------------------------------------------------------------ the fight

  static void onTick(ServerTickEvent.Post e) {
    if (!Nemesis.enabled()) return;
    var s = e.getServer();
    long gt = s.overworld().getGameTime();
    long pt = Perf.t();
    if (Math.floorMod(gt, 100) == 37) director(s, gt);
    Perf.end(">NemesisBody.director", pt);
    pt = Perf.t();
    if (Math.floorMod(gt, 20) == 3) announce(s, Nemesis.data(s));
    Perf.end(">NemesisBody.announce", pt);
    pt = Perf.t();
    if (Math.floorMod(gt, 1200) == 211) {
      for (var p : s.getPlayerList().getPlayers())
        if (p.isAlive() && !p.isSpectator() && Noctis.get(p, "path") != 0) NemesisEncounters.sample(Noctis.data(p), WorldBrain.get(s).dim(p.level().dimension().identifier()), p.blockPosition());
    }
    Perf.end(">NemesisBody.sample", pt);
    pt = Perf.t();
    if (Math.floorMod(gt, 40) == 9) {
      var dd = Nemesis.data(s);
      for (var p : s.getPlayerList().getPlayers()) if (p.isAlive()) NemesisScenes.chase((ServerLevel) p.level(), p, dd, gt);
    }
    Perf.end(">NemesisBody.chase", pt);
    if (LIVE.isEmpty() || Math.floorMod(gt, 10) != 6) return;
    pt = Perf.t();
    var d = Nemesis.data(s);
    for (var entry : new ArrayList<>(LIVE.entrySet())) {
      var lv = entry.getValue();
      var l = s.getLevel(lv.dim);
      var ent = l == null ? null : l.getEntity(entry.getKey());
      if (!(ent instanceof Mob m) || !m.isAlive()) {
        if (++lv.missing > 6) LIVE.remove(entry.getKey());
        continue;
      }
      lv.missing = 0;
      var n = Nemesis.bodyOf(d, m);
      if (n == null || n.state == State.DEAD) {
        LIVE.remove(entry.getKey());
        continue;
      }
      think(l, m, n, lv, gt);
    }
    Perf.end(">NemesisBody.live", pt);
  }

  /** Twice a second for a loaded body: leaving, speaking first, and the traits that act on their own. */
  static void think(ServerLevel l, Mob m, Rec n, Live lv, long gt) {
    var tag = m.getPersistentData();
    if (NemesisVerbs.downed(m)) {
      NemesisVerbs.tickDowned(l, m, n, gt);
      return;
    }
    if (lv.leaveAt >= 0 && gt >= lv.leaveAt) {
      vanish(l, m);
      return;
    }
    var ally = NemesisData.uuid(tag.getStringOr(NemesisVerbs.ALLY, ""));
    if (ally != null) {
      NemesisVerbs.tickAlly(l, m, ally, gt);
      return;
    }
    if (NemesisTalk.holds(m)) {
      m.setTarget(null);
      m.getNavigation().stop();
      return;
    }
    boolean ambient = tag.getIntOr(AMBIENT, 0) == 1;
    var nearest = l.getNearestPlayer(m, 64);
    if (ambient && gt - lv.lastFight > IDLE_LIFE && (nearest == null || m.distanceToSqr(nearest) > 48 * 48)) {
      vanish(l, m);
      return;
    }
    if (!lv.parleyed && !lv.engaged && !RaidForces.unit(m)) {
      if (nearest instanceof ServerPlayer p && !p.isCreative() && !p.isSpectator() && m.distanceToSqr(p) < 10 * 10 && m.hasLineOfSight(p)) {
        lv.parleyed = true;
        lv.player = p.getUUID();
        if (lv.kind == NemesisEncounters.Kind.PARLEY || lv.kind == NemesisEncounters.Kind.CHASE) speak(p, n);
        NemesisQuirks.hint(p);
        if (lv.kind == NemesisEncounters.Kind.CHASE) {
          lv.parleyed = true;
          lv.graceUntil = 0;
          m.setTarget(p);
        } else if (!NemesisScenes.meet(p, m, n, lv) && NemesisTalk.meet(p, m, n) == null) Noctis.say(p, NemesisQuirks.why(p, n).withStyle(net.minecraft.ChatFormatting.GRAY));
        return;
      }
      if (ambient && lv.player != null && l.getServer().getPlayerList().getPlayer(lv.player) instanceof ServerPlayer p && p.level() == l) m.getNavigation().moveTo(p, 1);
    }
    // the words are over and nobody has struck yet: it does
    if (ambient && lv.parleyed && m.getTarget() == null && gt >= lv.graceUntil && gt >= lv.guardUntil && lv.leaveAt < 0 && lv.player != null
        && l.getServer().getPlayerList().getPlayer(lv.player) instanceof ServerPlayer p && p.level() == l && p.isAlive() && !p.isCreative() && !p.isSpectator() && m.distanceToSqr(p) < 32 * 32)
      m.setTarget(p);
    var target = m.getTarget();
    if (target != null) lv.lastFight = gt;
    if (lv.duel != 0 || lv.hostage != null) NemesisScenes.upkeep(l, m, n, lv, gt);
    if (target instanceof ServerPlayer tp && lv.engaged && !RaidForces.unit(m)) {
      var bark = NemesisLines.bark(n, tp, m, lv, gt, new Random(gt ^ m.getUUID().getLeastSignificantBits()));
      if (bark != null) Noctis.say(tp, T.tr("%s: %s", title(n), bark));
    }
    NemesisArc.think(l, m, n, lv, target, gt);
    traits(l, m, n, lv, target, gt);
  }

  private static boolean once(Live lv, int bit) {
    if ((lv.called & (1 << bit)) != 0) return false;
    lv.called |= 1 << bit;
    return true;
  }

  private static boolean minionAlive(ServerLevel l, Live lv) {
    for (var id : lv.minions) if (l.getEntity(id) instanceof Mob k && k.isAlive()) return true;
    return false;
  }

  /** What the traits of a body do on their own, twice a second. What they do to a blow is in {@link #incoming} and {@link #landed}. */
  static void traits(ServerLevel l, Mob m, Rec n, Live lv, LivingEntity target, long gt) {
    // the champion of a raid gets the perks of its first three traits from RaidForces.champion
    boolean coded = coded(m);
    float hp = m.getHealth() / m.getMaxHealth();
    int bloc = n.bloc();
    var at = m.blockPosition();
    for (int bit : NemesisTraits.of(n.traits)) {
      switch (bloc * 12 + bit) {
        case 1 -> {
          if (!coded && target != null && gt >= lv.stepAt) {
            double dist = m.distanceToSqr(target);
            if (dist > 16 && dist < 16 * 16) {
              lv.stepAt = gt + 160;
              blink(l, m, target);
            }
          }
        }
        case 2 -> {
          if (!coded && target != null && hp < .7f && gt % 200 < 10 && !NemesisQuirks.mistless(l, m)) {
            Noctis.buff(m, MobEffects.REGENERATION, 80, 1);
            l.sendParticles(new DustParticleOptions(0x8a0f1e, 1.6f), m.getX(), m.getY() + .3, m.getZ(), 40, .8, .25, .8, 0);
          }
        }
        case 4 -> m.clearFire();
        case 5 -> {
          if (target instanceof ServerPlayer && !lv.revealed) {
            lv.revealed = true;
            Noctis.buff(target, MobEffects.GLOWING, 200, 0);
          }
        }
        case 6 -> {
          if (lv.engaged && once(lv, bit)) summon(l, m, lv, "ghoul", 1);
          else if (lv.engaged && hp < 1 / 3f) {
            flee(l, m, n);
            return;
          }
        }
        case 8 -> bait(l, m, n, lv, 8, Items.COOKED_BEEF, Items.BEEF, Items.COOKED_PORKCHOP, Items.PORKCHOP);
        case 9 -> {
          if (lv.engaged && once(lv, bit)) summon(l, m, lv, "ghoul", 2);
        }
        case 12 -> {
          if (!coded && hp < .5f) {
            Noctis.buff(m, MobEffects.SPEED, 40, 0);
            Noctis.buff(m, MobEffects.STRENGTH, 40, 0);
          }
          if (hp < .25f && gt % 40 < 10) {
            for (var mate : l.getEntitiesOfClass(Mob.class, m.getBoundingBox().inflate(5), o -> o != m && o.isAlive() && (sameSide(o, n.faction) || lv.minions.contains(o.getUUID())))) {
              m.swing(net.minecraft.world.InteractionHand.MAIN_HAND);
              mate.hurtServer(l, l.damageSources().mobAttack(m), 4);
              NemesisQuirks.caught(l, lv.player, n, bit);
              break;
            }
          }
        }
        case 13 -> {
          if (!coded && lv.engaged && (lv.calls == 0 && hp < .7f || lv.calls == 1 && hp < .4f)) {
            lv.calls++;
            summon(l, m, lv, "young_werewolf", 2);
            l.playSound(null, m.getX(), m.getY(), m.getZ(), Sounds.get("art.howl"), SoundSource.HOSTILE, 1.6f, 1);
          }
          if (!lv.minions.isEmpty() && !minionAlive(l, lv)) {
            Noctis.buff(m, MobEffects.WEAKNESS, 60, 0);
            Noctis.buff(m, MobEffects.SLOWNESS, 60, 0);
            NemesisQuirks.caught(l, lv.player, n, 1);
          }
        }
        case 15 -> {
          if (l.canSeeSky(at.above())) {
            if (!l.isBrightOutside()) Noctis.buff(m, MobEffects.REGENERATION, 40, 0);
            else Noctis.buff(m, MobEffects.WEAKNESS, 40, 0);
          }
        }
        case 16 -> {
          float heat = l.getBiome(at).value().getBaseTemperature();
          var floor = l.getBlockState(at.below());
          boolean cold = heat < .2f || floor.is(net.minecraft.tags.BlockTags.ICE) || floor.is(net.minecraft.tags.BlockTags.SNOW) || l.getBlockState(at).is(net.minecraft.tags.BlockTags.SNOW);
          if (cold) {
            m.removeEffect(MobEffects.SLOWNESS);
            m.setTicksFrozen(0);
            Noctis.buff(m, MobEffects.SPEED, 40, 0);
          } else if (heat > 1.5f) Noctis.buff(m, MobEffects.SLOWNESS, 40, 0);
        }
        case 17 -> {
          if (n.fear != 0) {
            n.fear = 0;
            Nemesis.data(l.getServer()).setDirty();
          }
        }
        case 19 -> {
          var brain = WorldBrain.get(l);
          int dim = brain.dim(l.dimension().identifier());
          double best = Double.MAX_VALUE;
          for (var home : brain.settlementsOf(n.faction)) if (home.dim == dim) best = Math.min(best, Math.hypot(home.x - at.getX(), home.z - at.getZ()));
          if (best > 256) Noctis.buff(m, MobEffects.WEAKNESS, 40, 0);
          else if (best < 96) Noctis.buff(m, MobEffects.STRENGTH, 40, 0);
        }
        case 20 -> bait(l, m, n, lv, 8, Items.ROTTEN_FLESH);
        case 22 -> {
          if (lv.engaged && once(lv, bit)) summon(l, m, lv, "young_werewolf", 1);
          if (gt < lv.guardUntil && lv.cub != null && l.getEntity(lv.cub) instanceof Mob cub && cub.isAlive()) {
            m.setTarget(null);
            m.getNavigation().moveTo(cub, 1.2);
          }
        }
        case 24 -> {
          if (target != null) {
            if (m.hasLineOfSight(target)) {
              if (!coded && gt % 80 < 10) target.igniteForSeconds(3);
            } else {
              Noctis.buff(m, MobEffects.WEAKNESS, 40, 0);
              Noctis.buff(m, MobEffects.SLOWNESS, 40, 0);
              if (target instanceof ServerPlayer p) NemesisQuirks.caught(l, p.getUUID(), n, 0);
            }
          }
        }
        case 25 -> {
          if (!coded && target instanceof ServerPlayer p && RaidForces.shape(p) && m.distanceToSqr(p) < 12 * 12) Noctis.buff(p, MobEffects.WEAKNESS, 60, 0);
        }
        case 27 -> {
          if (gt % 40 < 10 && NemesisQuirks.bellNear(l, at)) Noctis.buff(m, MobEffects.REGENERATION, 60, 0);
          if (NemesisQuirks.vigil(l.getOverworldClockTime())) {
            Noctis.buff(m, MobEffects.WEAKNESS, 30, 1);
            Noctis.buff(m, MobEffects.SLOWNESS, 30, 2);
          }
        }
        case 28 -> {
          if (snare(l, m, lv, target, gt) && target instanceof ServerPlayer p) NemesisQuirks.caught(l, p.getUUID(), n, 4);
        }
        case 31 -> {
          for (var p : l.players()) {
            if (p.isCreative() || p.isSpectator() || m.distanceToSqr(p) > 16 * 16 || !p.isInvisible() && !Noctis.active(p, "batform")) continue;
            p.removeEffect(MobEffects.INVISIBILITY);
            Noctis.buff(p, MobEffects.GLOWING, 100, 0);
          }
          if (target instanceof ServerPlayer p && m.distanceToSqr(p) > 36 && NemesisQuirks.dark(l, p.blockPosition())) {
            m.setTarget(null);
            NemesisQuirks.caught(l, p.getUUID(), n, 7);
          }
          l.sendParticles(ParticleTypes.FLAME, m.getX(), m.getY() + m.getBbHeight() + .3, m.getZ(), 2, .15, .1, .15, .005);
        }
        case 33 -> {
          m.removeEffect(MobEffects.POISON);
          boolean still = m.getDeltaMovement().horizontalDistanceSqr() < .002;
          for (var ally : l.getEntitiesOfClass(Mob.class, m.getBoundingBox().inflate(10), o -> o != m && o.isAlive() && sameSide(o, n.faction))) {
            ally.removeEffect(MobEffects.POISON);
            if (still && gt % 40 < 10) {
              ally.heal(2);
              l.sendParticles(ParticleTypes.HAPPY_VILLAGER, ally.getX(), ally.getY() + 1, ally.getZ(), 4, .3, .5, .3, 0);
            }
          }
        }
        default -> {}
      }
    }
    // the higher ranks are felt before they are seen
    if (n.rank >= 4) {
      int color = bloc == 0 ? 0xb3122b : bloc == 1 ? 0x7fa6c9 : 0xe8c15a;
      l.sendParticles(new DustParticleOptions(color, 1f), m.getX(), m.getY() + .15, m.getZ(), n.rank, .45, .05, .45, 0);
    }
  }

  /** Shadow-stepper: behind the target, then two seconds dazed. */
  static void blink(ServerLevel l, Mob m, LivingEntity target) {
    var look = target.getLookAngle();
    double x = target.getX() - look.x * 1.8, z = target.getZ() - look.z * 1.8;
    var feet = BlockPos.containing(x, target.getY(), z);
    if (!l.getBlockState(feet).getCollisionShape(l, feet).isEmpty() || !l.getBlockState(feet.above()).getCollisionShape(l, feet.above()).isEmpty()) return;
    l.sendParticles(ParticleTypes.LARGE_SMOKE, m.getX(), m.getY() + 1, m.getZ(), 16, .3, .6, .3, .01);
    m.teleportTo(x, target.getY(), z);
    l.playSound(null, x, target.getY(), z, Sounds.get("art.shadowstep"), SoundSource.HOSTILE, 1.2f, 1);
    Noctis.buff(m, MobEffects.SLOWNESS, 40, 3);
    Noctis.buff(m, MobEffects.WEAKNESS, 40, 1);
  }

  /** Trapper: a ring is drawn where the target stands and closes a second and a half later. True when it closed on nobody. */
  static boolean snare(ServerLevel l, Mob m, Live lv, LivingEntity target, long gt) {
    if (target == null) return false;
    if (lv.snareDue > 0) {
      if (gt < lv.snareDue) {
        ring(l, lv.snareX, target.getY(), lv.snareZ);
        return false;
      }
      lv.snareDue = 0;
      double dx = target.getX() - lv.snareX, dz = target.getZ() - lv.snareZ;
      if (dx * dx + dz * dz >= 4) return true;
      Noctis.buff(target, MobEffects.SLOWNESS, 60, 6);
    } else if (gt >= lv.snareAt && m.distanceToSqr(target) < 14 * 14) {
      lv.snareAt = gt + 200;
      lv.snareDue = gt + 30;
      lv.snareX = target.getX();
      lv.snareZ = target.getZ();
    }
    return false;
  }

  private static void ring(ServerLevel l, double x, double y, double z) {
    for (int i = 0; i < 16; i++) {
      double a = i * Math.PI / 8;
      l.sendParticles(ParticleTypes.CRIT, x + Math.cos(a) * 2, y + .15, z + Math.sin(a) * 2, 1, 0, 0, 0, 0);
    }
  }

  /** Food on the ground pulls a glutton or a carrion-eater off its target. */
  private static void bait(ServerLevel l, Mob m, Rec n, Live lv, int bit, net.minecraft.world.item.Item... food) {
    var list = l.getEntitiesOfClass(ItemEntity.class, m.getBoundingBox().inflate(14), e -> {
      for (var f : food) if (e.getItem().is(f)) return true;
      return false;
    });
    if (list.isEmpty()) return;
    var meal = list.getFirst();
    m.setTarget(null);
    lv.guardUntil = l.getGameTime() + 20;
    if (m.distanceToSqr(meal) < 4) {
      meal.getItem().shrink(1);
      if (meal.getItem().isEmpty()) meal.discard();
      m.heal(4);
      Noctis.buff(m, MobEffects.SLOWNESS, 80, 4);
      l.sendParticles(ParticleTypes.HAPPY_VILLAGER, m.getX(), m.getY() + 1.5, m.getZ(), 6, .3, .3, .3, 0);
      feed(m, lv);
      var near = lv.player != null ? lv.player : l.getNearestPlayer(m, 24) instanceof ServerPlayer p ? p.getUUID() : null;
      NemesisQuirks.caught(l, near, n, bit);
    } else m.getNavigation().moveTo(meal, 1.1);
  }

  /** Gluttonous: every feeding, a bite or a feast, puts more weight behind the next blows. */
  static void feed(Mob m, Live lv) {
    var n = recordOf(m);
    if (n == null || n.bloc() != 0 || !has(n, 8)) return;
    lv.fed = Math.min(6, lv.fed + 1);
    Noctis.buff(m, MobEffects.STRENGTH, 200, (lv.fed - 1) / 2);
  }

  private static void summon(ServerLevel l, Mob owner, Live lv, String kind, int count) {
    int i = Fiends.indexOf(kind);
    if (i < 0) return;
    for (int k = 0; k < count && lv.minions.size() < 6; k++) {
      if (!(Fiends.HOLDERS.get(i).get().create(l, EntitySpawnReason.MOB_SUMMONED) instanceof Mob m)) return;
      var at = RaidForces.spot(l, owner.blockPosition(), l.getRandom().nextDouble() * Math.PI * 2, 3, k);
      if (at == null) at = owner.blockPosition();
      m.snapTo(at.getX() + .5, at.getY(), at.getZ() + .5, 0, 0);
      m.finalizeSpawn(l, l.getCurrentDifficultyAt(at), EntitySpawnReason.MOB_SUMMONED, null);
      m.getPersistentData().putString(THRALL, owner.getUUID().toString());
      m.setTarget(owner.getTarget());
      if (l.addFreshEntity(m)) lv.minions.add(m.getUUID());
    }
  }

  /** The coward runs: it is gone for two days, healed, and a little more afraid. Its guard stays behind. */
  static void flee(ServerLevel l, Mob m, Rec n) {
    var d = Nemesis.data(l.getServer());
    long now = Nemesis.clock(d, l.getGameTime());
    n.state = State.HIDING;
    n.until = now + 2 * Nemesis.DAY;
    n.fear = Math.min(Nemesis.HIDE, n.fear + 15);
    for (var p : l.players()) if (p.distanceToSqr(m) < 48 * 48) {
      Nemesis.know(n, p.getUUID(), 2);
      Noctis.say(p, T.tr("§7%s breaks away and runs. It will be back when its wounds have closed.", title(n)));
      NemesisQuirks.caught(l, p.getUUID(), n, 6);
    }
    d.setDirty();
    var lv = LIVE.get(m.getUUID());
    if (lv != null) lv.minions.clear();
    if (RaidForces.unit(m)) Raids.book(l).unitFled(m);
    vanish(l, m);
  }

  private static boolean sameSide(Entity e, int faction) {
    var tag = e.getPersistentData();
    if (Nemesis.factionOf(e) == faction) return true;
    if (tag.getIntOr("noctisClan", 0) != 0) return tag.getIntOr("noctisClan", 0) == Denizens.FACTIONS[faction].clan();
    return false;
  }

  private static Rec recordOf(Entity e) {
    if (!(e instanceof Mob m) || e.level().isClientSide()) return null;
    if (m.getPersistentData().getStringOr(TAG, "").isEmpty()) return null;
    return Nemesis.bodyOf(Nemesis.data(((ServerLevel) e.level()).getServer()), m);
  }

  /** The factor a Nemesis' traits put on the damage it deals. Pure, for the tests. {@code bright}: it stands in daylight. */
  static float outgoing(Rec n, boolean bright, boolean projectile, boolean shape, boolean alone, float ownHealth, float victimHealth) {
    float k = 1;
    switch (n.bloc()) {
      case 0 -> {
        if (has(n, 7) && ownHealth > victimHealth) k *= 1.15f;
        if (has(n, 11)) k *= bright ? .67f : 1.25f;
      }
      case 1 -> {
        if (has(n, 9) && alone) k *= 1.33f;
      }
      default -> {
        if (has(n, 1)) k *= shape ? 1.4f : .85f;
        if (has(n, 5)) k *= projectile ? 1.3f : .67f;
      }
    }
    return k;
  }

  /** The factor its traits put on the damage it takes. Pure, for the tests. {@code coded}: a raid champion, whose resistance is an effect. */
  static float taken(Rec n, boolean coded, boolean fire, boolean freezing, boolean magic, boolean silver) {
    float k = 1;
    switch (n.bloc()) {
      case 0 -> {
        if (has(n, 3) && freezing) k *= 1.5f;
        if (has(n, 4)) k *= fire ? 0 : silver ? 2 : 1;
      }
      case 1 -> {
        if (has(n, 2)) k *= coded ? (fire ? 1.67f : 1) : fire ? 1.25f : magic ? 1 : .6f;
      }
      default -> {
        if (has(n, 2) && !coded) k *= .8f;
      }
    }
    return k;
  }

  /** Three days without a kill. */
  static boolean starving(Rec n, long now) {
    return now - Math.max(n.fed, n.born) > 3 * Nemesis.DAY;
  }

  private static boolean pathHas(ItemStack stack, String... words) {
    if (stack == null || stack.isEmpty()) return false;
    var path = BuiltInRegistries.ITEM.getKey(stack.getItem()).getPath();
    for (var w : words) if (path.contains(w)) return true;
    return false;
  }

  static void incoming(LivingIncomingDamageEvent e) {
    if (!Nemesis.enabled() || !(e.getEntity().level() instanceof ServerLevel l)) return;
    var victim = e.getEntity();
    var source = e.getSource();
    var attacker = source.getEntity();
    long gt = l.getGameTime();
    var n = recordOf(victim);
    if (n != null && victim instanceof Mob m) {
      var lv = live(m);
      boolean fire = source.is(DamageTypeTags.IS_FIRE);
      var weapon = source.getWeaponItem();
      var direct = source.getDirectEntity();
      boolean silver = pathHas(weapon, "silver") || direct != null && BuiltInRegistries.ENTITY_TYPE.getKey(direct.getType()).getPath().contains("silver");
      boolean snowball = direct != null && BuiltInRegistries.ENTITY_TYPE.getKey(direct.getType()).getPath().equals("snowball");
      boolean freezing = source.is(DamageTypeTags.IS_FREEZING) || snowball || pathHas(weapon, "frost", "glacial", "rime");
      if (snowball && n.bloc() == 0 && has(n, 3)) e.setAmount(Math.max(e.getAmount(), 3));
      if (attacker instanceof ServerPlayer p) {
        lv.player = p.getUUID();
        lv.engaged = true;
        lv.parleyed = true;
        lv.graceUntil = 0;
        lv.lastFight = gt;
        Nemesis.know(n, p.getUUID(), 2);
        NemesisTalk.interrupted(p, m);
        probe(l, m, n, p, fire, freezing, silver);
        NemesisScenes.used(l, n, p, fire, silver);
      } else if (fire && n.bloc() == 1 && has(n, 2)) NemesisQuirks.caught(l, lv.player, n, 2);
      float k = taken(n, coded(m), fire, freezing, source.is(DamageTypeTags.BYPASSES_ARMOR), silver);
      if (k <= 0) {
        e.setCanceled(true);
        m.clearFire();
        return;
      }
      // what hurts it teaches it (NemesisArc): the blow is counted, and the counters it has built take their share
      if (attacker instanceof ServerPlayer hitter) {
        int cls = NemesisArc.classify(source, weapon);
        NemesisArc.learn(n, cls);
        k *= NemesisArc.resist(n, cls, Web.level(hitter));
      }
      k *= NemesisArc.taken(n, lv.frenzy);
      if (gt < lv.rashUntil || gt < lv.wildUntil || gt < lv.guardUntil && n.bloc() == 1 && has(n, 10)) k *= 1.35f;
      if (n.bloc() == 2 && has(n, 3) && NemesisQuirks.vigil(l.getOverworldClockTime())) k *= 1.5f;
      if (k != 1) e.setAmount(e.getAmount() * k);
    }
    // cub-guard: hurt the cub and it breaks off to stand over it, then comes back twice as hard
    var owner = NemesisData.uuid(victim.getPersistentData().getStringOr(THRALL, ""));
    if (owner != null && attacker instanceof ServerPlayer p && l.getEntity(owner) instanceof Mob guard && guard.isAlive()) {
      var g = recordOf(guard);
      if (g != null && g.bloc() == 1 && has(g, 10)) {
        var lv = live(guard);
        if (gt >= lv.avengeUntil) {
          lv.cub = victim.getUUID();
          lv.avenge = p.getUUID();
          guard.setTarget(null);
          lv.guardUntil = gt + 80;
          lv.avengeUntil = gt + 300;
          NemesisQuirks.caught(l, p.getUUID(), g, 10);
        }
      }
    }
    var a = recordOf(attacker);
    if (a != null && attacker instanceof Mob m) {
      if (a.bloc() == 1 && has(a, 5) && victim instanceof ServerPlayer p && Peace.truced(l, p.getUUID(), a.faction, gt)) {
        e.setCanceled(true);
        m.setTarget(null);
        NemesisQuirks.caught(l, p.getUUID(), a, 5);
        return;
      }
      var lv = live(m);
      boolean alone = a.bloc() != 1 || !has(a, 9) || l.getEntitiesOfClass(Mob.class, m.getBoundingBox().inflate(16), o -> o != m && o.isAlive() && sameSide(o, a.faction)).isEmpty();
      boolean shape = victim instanceof ServerPlayer p && RaidForces.shape(p);
      boolean bolt = source.getDirectEntity() instanceof Projectile;
      float k = outgoing(a, NemesisQuirks.sunlit(l, m.blockPosition()), bolt, shape, alone, m.getHealth() / m.getMaxHealth(), victim.getHealth() / victim.getMaxHealth());
      if (victim instanceof ServerPlayer vp) k *= NemesisArc.outgoing(a, Noctis.get(vp, "path"), lv.frenzy);
      if (coded(m) && a.bloc() == 2 && has(a, 1) && shape) k /= 1.4f;
      if (a.bloc() == 1 && has(a, 11) && starving(a, Nemesis.clock(Nemesis.data(l.getServer()), gt))) k *= .75f;
      if (a.bloc() == 1 && has(a, 10) && victim.getUUID().equals(lv.avenge) && gt >= lv.guardUntil && gt < lv.avengeUntil) k *= 2;
      if (bolt && a.bloc() == 2 && has(a, 5)) e.addReductionModifier(net.neoforged.neoforge.common.damagesource.DamageContainer.Reduction.ARMOR, (c, r) -> r * .5f);
      if (k != 1) e.setAmount(e.getAmount() * k);
    } else if (attacker instanceof Mob ally && !LIVE.isEmpty()) {
      // a drillmaster nearby puts a tenth more weight behind every arm of its faction
      for (var entry : LIVE.entrySet()) {
        if (!(l.getEntity(entry.getKey()) instanceof Mob lead) || lead.distanceToSqr(ally) > 144) continue;
        var r = recordOf(lead);
        if (r == null || r.bloc() != 2 || !has(r, 10)) continue;
        if (sameSide(ally, r.faction) || entry.getValue().minions.contains(ally.getUUID())) {
          e.setAmount(e.getAmount() * 1.1f);
          break;
        }
      }
    }
  }

  /** A player's blow that lands where a trait is weak teaches the player that weakness. */
  private static void probe(ServerLevel l, Mob m, Rec n, ServerPlayer p, boolean fire, boolean freezing, boolean silver) {
    var id = p.getUUID();
    var at = m.blockPosition();
    float hp = m.getHealth() / m.getMaxHealth();
    for (int bit : NemesisTraits.of(n.traits)) {
      boolean works =
          switch (n.bloc() * 12 + bit) {
            case 0 -> m.hasEffect(MobEffects.POISON) || m.hasEffect(MobEffects.WITHER);
            case 1 -> {
              var slow = m.getEffect(MobEffects.SLOWNESS);
              yield slow != null && slow.getAmplifier() >= 3;
            }
            case 2 -> NemesisQuirks.mistless(l, m);
            case 3 -> freezing;
            case 4 -> silver;
            case 11 -> NemesisQuirks.sunlit(l, at);
            case 14 -> fire || m.isOnFire();
            case 15 -> l.isBrightOutside() && l.canSeeSky(at.above());
            case 16 -> l.getBiome(at).value().getBaseTemperature() > 1.5f;
            case 18 -> l.isRainingAt(at.above()) || Quests.count(p, "minecraft:rotten_flesh") > 0;
            case 19 -> m.hasEffect(MobEffects.WEAKNESS);
            case 21 -> hp < .5f;
            case 26 -> m.distanceToSqr(p) > 64;
            case 27 -> NemesisQuirks.vigil(l.getOverworldClockTime());
            case 33 -> m.getDeltaMovement().horizontalDistanceSqr() > .004;
            default -> false;
          };
      if (works) NemesisQuirks.caught(l, id, n, bit);
    }
  }

  /** While a player is low in level, no single blow of a Nemesis takes more than a little over a third of them. */
  static void cap(LivingDamageEvent.Pre e) {
    if (!(e.getEntity() instanceof ServerPlayer p) || recordOf(e.getSource().getEntity()) == null || Web.level(p) >= SAFE_LEVEL) return;
    float most = p.getMaxHealth() * HIT_CAP;
    if (e.getNewDamage() > most) e.setNewDamage(most);
  }

  static void landed(LivingDamageEvent.Post e) {
    if (!Nemesis.enabled() || !(e.getSource().getEntity() instanceof Mob m) || !(m.level() instanceof ServerLevel l)) return;
    var n = recordOf(m);
    if (n == null || e.getHealthDamage() <= 0) return;
    var victim = e.getEntity();
    var lv = live(m);
    lv.engaged = true;
    lv.lastFight = l.getGameTime();
    var p = victim instanceof ServerPlayer sp ? sp.getUUID() : null;
    if (lv.trap && victim instanceof ServerPlayer sp) NemesisScenes.trapHit(sp, m, lv, l.getGameTime());
    if (victim instanceof ServerPlayer sp) NemesisArc.lift(l, m, n, lv, sp, l.getGameTime(), new Random(l.getGameTime() ^ sp.getId() * 31L));
    switch (n.bloc()) {
      case 0 -> {
        if (has(n, 0) && !coded(m)) m.heal(e.getHealthDamage() * .25f);
        if (has(n, 8)) feed(m, lv);
      }
      case 1 -> {
        if (has(n, 11)) {
          if (!starving(n, Nemesis.clock(Nemesis.data(l.getServer()), l.getGameTime()))) Noctis.buff(victim, MobEffects.WITHER, 60, 0);
          else NemesisQuirks.caught(l, p, n, 11);
        }
      }
      default -> {
        if (has(n, 1) && victim instanceof ServerPlayer sp && !RaidForces.shape(sp)) NemesisQuirks.caught(l, p, n, 1);
        if (has(n, 5) && !(e.getSource().getDirectEntity() instanceof Projectile)) NemesisQuirks.caught(l, p, n, 5);
      }
    }
  }

  /** Venal: three Silver Crowns in the hand make it stand aside for a day. */
  static void bribe(PlayerInteractEvent.EntityInteract e) {
    if (!(e.getEntity() instanceof ServerPlayer p) || !(e.getTarget() instanceof Mob m) || e.getHand() != net.minecraft.world.InteractionHand.MAIN_HAND) return;
    var n = recordOf(m);
    if (n == null || n.bloc() != 2 || !has(n, 11) || RaidForces.unit(m) || NemesisVerbs.downed(m)) return;
    var held = p.getMainHandItem();
    if (!held.is(Foundry.item("silver_crown")) || held.getCount() < 3) return;
    held.shrink(3);
    e.setCanceled(true);
    e.setCancellationResult(net.minecraft.world.InteractionResult.SUCCESS);
    var l = (ServerLevel) m.level();
    var d = Nemesis.data(l.getServer());
    Nemesis.know(n, p.getUUID(), 2);
    Nemesis.remember(n, Mem.FAVOUR, p.getUUID(), Nemesis.clock(d, l.getGameTime()), m.blockPosition().asLong());
    d.setDirty();
    NemesisQuirks.caught(l, p.getUUID(), n, 11);
    Noctis.data(p).putLong("nemNext", l.getGameTime() + ENCOUNTER_GAP);
    Noctis.say(p, T.tr("§e%s weighs the purse, and finds that it never saw you.", title(n)));
    NemesisTalk.end(p);
    vanish(l, m);
  }
}
