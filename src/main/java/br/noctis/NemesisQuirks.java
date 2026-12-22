package br.noctis;

import br.noctis.NemesisData.Rec;
import br.noctis.NemesisData.State;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.Locale;
import java.util.Map;
import java.util.UUID;
import net.minecraft.core.BlockPos;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.network.chat.Component;
import net.minecraft.network.chat.MutableComponent;
import net.minecraft.resources.ResourceKey;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.sounds.SoundSource;
import net.minecraft.tags.DamageTypeTags;
import net.minecraft.world.InteractionResult;
import net.minecraft.world.effect.MobEffects;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.entity.ai.village.poi.PoiManager;
import net.minecraft.world.entity.ai.village.poi.PoiTypes;
import net.minecraft.world.entity.item.ItemEntity;
import net.minecraft.world.entity.projectile.Projectile;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.LightLayer;
import net.minecraft.world.phys.AABB;
import net.neoforged.bus.api.EventPriority;
import net.neoforged.neoforge.common.NeoForge;
import net.neoforged.neoforge.event.ServerChatEvent;
import net.neoforged.neoforge.event.entity.EntityJoinLevelEvent;
import net.neoforged.neoforge.event.entity.living.LivingChangeTargetEvent;
import net.neoforged.neoforge.event.entity.living.LivingDeathEvent;
import net.neoforged.neoforge.event.entity.living.LivingHealEvent;
import net.neoforged.neoforge.event.entity.living.LivingIncomingDamageEvent;
import net.neoforged.neoforge.event.entity.living.LivingShieldBlockEvent;
import net.neoforged.neoforge.event.entity.player.PlayerInteractEvent;
import net.neoforged.neoforge.event.server.ServerStoppedEvent;
import net.neoforged.neoforge.event.tick.ServerTickEvent;

/**
 * The parts of a Nemesis' traits that are not arithmetic: the ones that answer an event (a heal, a word in chat, a raised shield, a
 * death nearby), the Veiled one that walks up as a resident, the Gaoler's keys, and how a player finds a weakness out. Also the two
 * lines that explain the system to a player: the one-time pointer to the Clans screen and the reason a Nemesis has come.
 */
final class NemesisQuirks {
  private NemesisQuirks() {}

  static final String VEIL = "noctisNemVeil", VEIL_FOR = "noctisNemVeilFor";

  static void init() {
    var bus = NeoForge.EVENT_BUS;
    bus.addListener(EventPriority.HIGHEST, NemesisQuirks::veilStruck);
    bus.addListener(EventPriority.HIGHEST, NemesisQuirks::veilUsed);
    bus.addListener(EventPriority.HIGHEST, NemesisQuirks::targeting);
    bus.addListener(EventPriority.HIGH, NemesisQuirks::whileTalking);
    bus.addListener(NemesisQuirks::heal);
    bus.addListener(NemesisQuirks::chat);
    bus.addListener(NemesisQuirks::shield);
    bus.addListener(NemesisQuirks::died);
    bus.addListener(NemesisQuirks::joined);
    bus.addListener(net.neoforged.neoforge.event.tick.ServerTickEvent.Post.class, Perf.w("NemesisQuirks.veilTick", NemesisQuirks::veilTick));
    bus.addListener((ServerStoppedEvent e) -> VEILS.clear());
  }

  private static Rec of(Entity e) {
    if (!(e instanceof Mob m) || !(e.level() instanceof ServerLevel l) || !Nemesis.enabled()) return null;
    if (m.getPersistentData().getStringOr(NemesisBody.TAG, "").isEmpty()) return null;
    return Nemesis.bodyOf(Nemesis.data(l.getServer()), m);
  }

  static boolean is(Rec n, int bloc, int bit) {
    return n != null && n.bloc() == bloc && NemesisBody.has(n, bit);
  }

  // ------------------------------------------------------------------ light and time

  /** Out in the daylight, or by a window that lets it in. */
  static boolean sunlit(ServerLevel l, BlockPos at) {
    return l.isBrightOutside() && l.getBrightness(LightLayer.SKY, at.above()) >= 10;
  }

  static boolean dark(ServerLevel l, BlockPos at) {
    return l.getMaxLocalRawBrightness(at.above()) < 5;
  }

  /** What takes a Mist-born's mist away. */
  static boolean mistless(ServerLevel l, Mob m) {
    return l.isRainingAt(m.blockPosition().above()) || l.isBrightOutside() && !l.isRaining() && l.canSeeSky(m.blockPosition().above());
  }

  /** About a minute around midnight. */
  static boolean vigil(long clock) {
    long t = Math.floorMod(clock, 24000L);
    return t >= 17500 && t < 18700;
  }

  static boolean bellNear(ServerLevel l, BlockPos at) {
    return l.getPoiManager().findClosest(h -> h.is(PoiTypes.MEETING), at, 16, PoiManager.Occupancy.ANY).isPresent();
  }

  // ------------------------------------------------------------------ finding a weakness out

  static boolean found(Rec n, UUID player, int bit) {
    return (n.found.getOrDefault(player, 0) & (1 << bit)) != 0;
  }

  /** Writes the weakness of one trait into what a player knows. False when there was nothing new. */
  static boolean learn(NemesisData d, Rec n, UUID player, int bit) {
    if (player == null || !NemesisBody.has(n, bit)) return false;
    int have = n.found.getOrDefault(player, 0);
    if ((have & (1 << bit)) != 0 || !n.found.containsKey(player) && n.found.size() >= NemesisData.KNOWN) return false;
    n.found.put(player, have | (1 << bit));
    Nemesis.know(n, player, 2);
    d.setDirty();
    return true;
  }

  /** A player has just seen a weakness work: it goes into the file, and they are told once. */
  static void caught(ServerLevel l, UUID player, Rec n, int bit) {
    if (player == null || !NemesisBody.has(n, bit) || found(n, player, bit)) return;
    var p = l.getServer().getPlayerList().getPlayer(player);
    if (p == null || !learn(Nemesis.data(l.getServer()), n, player, bit)) return;
    var t = NemesisTraits.POOL[n.bloc()][bit];
    Noctis.say(p, T.tr("§6You have found a weakness of %s. %s: %s", NemesisBody.title(n), T.tr(t.name()), T.tr(t.flaw())));
    hint(p);
  }

  // ------------------------------------------------------------------ the two explanations

  /** Said once in a player's life, the first time a Nemesis matters to them. */
  static void hint(ServerPlayer p) {
    var tag = Noctis.data(p);
    if (tag.getIntOr("nemHint", 0) == 1) return;
    tag.putInt("nemHint", 1);
    Noctis.say(p, T.tr("§7Some of them have names, and remember you. Open the map (%s) and choose Factions.", net.minecraft.network.chat.Component.keybind("key.noctis.map")));
  }

  /** Why this one has come for this player, from the newest thing between them. */
  static MutableComponent why(Rec n, UUID player, int owner, int rung) {
    if (player.equals(n.defect)) return T.tr("They have left their clan, and yours is the only door they have left.");
    if (NemesisFate.traitor(n, player)) return T.tr("They are here because you spared them, and they have decided that it was a mistake.");
    if (n.avenges != null && n.avenges.equals(player)) {
      var lost = NemesisFate.lost(n);
      return lost.isEmpty() ? T.tr("They are here because they swore to find you.") : T.tr("They are here because you killed %s, and they swore to find you.", lost);
    }
    var last = NemesisBody.newest(n, player);
    if (last != null) {
      long day = last.time / Nemesis.DAY;
      return switch (last.kind) {
        case TOOK_FROM_YOU -> T.tr("They are here because they took something of yours on day %s, and want to see what else you carry.", day);
        case KILLED_YOU -> T.tr("They are here because they killed you on day %s, and want to do it again.", day);
        case YOU_FLED -> T.tr("They are here because you ran from them on day %s.", day);
        case SPARED -> T.tr("They are here because you let them live on day %s.", day);
        case HUMILIATED -> T.tr("They are here because you took their rank from them on day %s.", day);
        case YOU_KILLED_KIN -> T.tr("They are here because you killed one of their own on day %s.", day);
        case BETRAYED -> T.tr("They are here because you betrayed them on day %s.", day);
        case FAVOUR -> T.tr("They are here because of the favour you did them on day %s.", day);
        case STOLE_FROM -> T.tr("They are here because you stole from their clan on day %s.", day);
        case KILLED_FRIEND -> T.tr("They are here because they killed your companion on day %s, and want the rest.", day);
        case BROKE_PROMISE -> T.tr("They are here because you broke your word to them on day %s.", day);
        case USED_SILVER -> T.tr("They are here because you cut them with silver on day %s.", day);
        case USED_FIRE -> T.tr("They are here because you set them alight on day %s.", day);
        case USED_GARLIC -> T.tr("They are here because you turned garlic against them on day %s.", day);
        case DECLINED -> T.tr("They are here because you refused their challenge on day %s.", day);
        case HONOURED -> T.tr("They are here because you beat them fairly on day %s, and they want a second bout.", day);
        case BRIBED -> T.tr("They are here because you bought them off on day %s, and the price has gone up.", day);
        case BLACKMAILED -> T.tr("They are here because you held their secret over them on day %s.", day);
      };
    }
    if (owner == n.faction) return T.tr("They are here because you are walking on their ground.");
    if (rung >= 3) return T.tr("They are here because their clan holds a grudge against you.");
    return T.tr("They are here because they have heard of you, and want to see for themselves.");
  }

  static MutableComponent why(ServerPlayer p, Rec n) {
    var l = (ServerLevel) p.level();
    return why(n, p.getUUID(), WorldBrain.owner(l, p.blockPosition()), WorldBrain.get(l).rung(p.getUUID(), n.faction));
  }

  // ------------------------------------------------------------------ who it may look at

  static void targeting(LivingChangeTargetEvent e) {
    if (!(e.getEntity() instanceof Mob m) || !(m.level() instanceof ServerLevel l)) return;
    var target = e.getNewAboutToBeSetTarget();
    if (target == null) return;
    var tag = m.getPersistentData();
    var owner = tag.getStringOr(NemesisVerbs.ALLY, "");
    if (!owner.isEmpty()) {
      if (target.getStringUUID().equals(owner)) e.setCanceled(true);
      return;
    }
    var n = of(m);
    if (n == null) return;
    if (is(n, 2, 6) && tag.contains("noctisPuppet")) {
      tag.remove("noctisPuppet");
      tag.remove("noctisPuppetOwner");
    }
    if (NemesisVerbs.downed(m) || NemesisTalk.holds(m)) {
      e.setCanceled(true);
      return;
    }
    var lv = NemesisBody.LIVE.get(m.getUUID());
    long gt = l.getGameTime();
    if (lv != null && gt < lv.guardUntil) {
      e.setCanceled(true);
      return;
    }
    if (!(target instanceof ServerPlayer p)) return;
    // one that came looking says its piece before it draws
    if (lv != null && tag.getIntOr(NemesisBody.AMBIENT, 0) == 1 && !RaidForces.unit(m) && (!lv.parleyed || gt < lv.graceUntil)) {
      e.setCanceled(true);
      return;
    }
    if (is(n, 2, 7) && m.distanceToSqr(p) > 36 && dark(l, p.blockPosition())) {
      e.setCanceled(true);
      if (p.getUUID().equals(lv == null ? null : lv.player)) caught(l, p.getUUID(), n, 7);
    }
  }

  /** Nobody is hit by the one they are in the middle of a sentence with. */
  static void whileTalking(LivingIncomingDamageEvent e) {
    if (e.getEntity() instanceof ServerPlayer p && e.getSource().getEntity() instanceof Mob m) {
      var s = NemesisTalk.SESSIONS.get(p.getUUID());
      if (s != null && m.getUUID().equals(s.body)) e.setCanceled(true);
    }
  }

  // ------------------------------------------------------------------ traits that answer something

  /** Blood-drinker: nothing heals it while it is poisoned or withering. */
  static void heal(LivingHealEvent e) {
    var n = of(e.getEntity());
    if (!is(n, 0, 0)) return;
    var m = (Mob) e.getEntity();
    if (!m.hasEffect(MobEffects.POISON) && !m.hasEffect(MobEffects.WITHER)) return;
    e.setCanceled(true);
    var lv = NemesisBody.LIVE.get(m.getUUID());
    if (lv != null) caught((ServerLevel) m.level(), lv.player, n, 0);
  }

  /** Does a line of chat address this name? The whole name, or its first word when that is long enough to be meant. */
  static boolean addresses(String text, String name) {
    var said = text.toLowerCase(Locale.ROOT);
    var full = name.toLowerCase(Locale.ROOT);
    if (said.contains(full)) return true;
    var first = full.split(" ")[0];
    if (first.length() < 4) return false;
    for (var word : said.split("[^\\p{L}]+")) if (word.equals(first)) return true;
    return false;
  }

  /** Proud: call it by its name and it comes at you with its guard down. */
  static void chat(ServerChatEvent e) {
    if (!Nemesis.enabled() || NemesisBody.LIVE.isEmpty()) return;
    var p = e.getPlayer();
    var l = (ServerLevel) p.level();
    for (var id : new ArrayList<>(NemesisBody.LIVE.keySet())) {
      if (!(l.getEntity(id) instanceof Mob m) || !m.isAlive() || m.distanceToSqr(p) > 32 * 32 || NemesisVerbs.downed(m)) continue;
      var n = of(m);
      if (!is(n, 0, 7) || !addresses(e.getRawText(), n.name)) continue;
      var lv = NemesisBody.live(m);
      lv.player = p.getUUID();
      lv.parleyed = true;
      lv.graceUntil = 0;
      lv.rashUntil = l.getGameTime() + 200;
      Noctis.buff(m, MobEffects.SPEED, 200, 1);
      if (!p.isCreative() && !p.isSpectator()) m.setTarget(p);
      caught(l, p.getUUID(), n, 7);
    }
  }

  /** Marksman: a shield does not stop its bolts. */
  static void shield(LivingShieldBlockEvent e) {
    if (!e.getBlocked()) return;
    var src = e.getDamageSource();
    if (src.getDirectEntity() instanceof Projectile && is(of(src.getEntity()), 2, 5)) e.setBlocked(false);
  }

  static void died(LivingDeathEvent e) {
    var dead = e.getEntity();
    if (!(dead.level() instanceof ServerLevel l) || !Nemesis.enabled()) return;
    var killer = e.getSource().getEntity();
    // long-fanged: a kill is a meal
    var by = of(killer);
    if (by != null) {
      var d = Nemesis.data(l.getServer());
      by.fed = Nemesis.clock(d, l.getGameTime());
      d.setDirty();
    }
    // carrion-eater: anything that dies close by feeds it
    for (var id : NemesisBody.LIVE.keySet()) {
      if (id.equals(dead.getUUID()) || !(l.getEntity(id) instanceof Mob m) || !m.isAlive() || m.distanceToSqr(dead) > 144 || !is(of(m), 1, 8)) continue;
      m.heal(6);
      l.sendParticles(ParticleTypes.SOUL, dead.getX(), dead.getY() + .5, dead.getZ(), 8, .3, .4, .3, .02);
    }
    // thrall-master: a freed thrall unmoors it
    var owner = NemesisData.uuid(dead.getPersistentData().getStringOr(NemesisBody.THRALL, ""));
    if (owner != null && l.getEntity(owner) instanceof Mob master && master.isAlive()) {
      var n = of(master);
      if (is(n, 0, 9)) {
        var lv = NemesisBody.live(master);
        lv.wildUntil = l.getGameTime() + 200;
        Noctis.buff(master, MobEffects.SPEED, 200, 1);
        Noctis.buff(master, MobEffects.STRENGTH, 200, 0);
        if (killer instanceof ServerPlayer p) caught(l, p.getUUID(), n, 9);
      }
    }
    var n = of(dead);
    if (n != null && killer instanceof ServerPlayer p) fellTo(l, p, n, dead.blockPosition());
  }

  /** What a Nemesis leaves behind besides its trophy, when a player ends it by the sword or by sentence. */
  static void fellTo(ServerLevel l, ServerPlayer p, Rec n, BlockPos at) {
    if (is(n, 2, 8)) {
      int freed = release(l.getServer(), n.faction);
      caught(l, p.getUUID(), n, 8);
      if (freed > 0) Noctis.say(p, T.tr("§aThe keys of %s open every cell. %s of the taken walk free.", NemesisBody.title(n), freed));
    }
    if (is(n, 2, 10)) caught(l, p.getUUID(), n, 10);
    if (is(n, 2, 11)) {
      var hoard = new ItemEntity(l, at.getX() + .5, at.getY() + .5, at.getZ() + .5, new ItemStack(Foundry.item("silver_ingot"), 6 + 3 * n.rank));
      l.addFreshEntity(hoard);
    }
  }

  /** Every captive a faction holds goes free. Returns how many. */
  static int release(MinecraftServer s, int faction) {
    var book = Raids.book(s.overworld());
    var brain = WorldBrain.get(s);
    int freed = 0;
    for (var it = book.captives.iterator(); it.hasNext();) {
      var k = it.next();
      if (k.faction() != faction) continue;
      it.remove();
      freed++;
      for (var l : s.getAllLevels()) {
        if (brain.dim(l.dimension().identifier()) != k.dim()) continue;
        var box = new AABB(k.x() - 48, k.y() - 32, k.z() - 48, k.x() + 48, k.y() + 32, k.z() + 48);
        for (var v : l.getEntitiesOfClass(Mob.class, box, x -> x.getPersistentData().getIntOr("noctisCaptive", 0) == 1)) {
          v.setNoAi(false);
          v.setGlowingTag(false);
          v.getPersistentData().putInt("noctisCaptive", 0);
          v.setCustomName(null);
        }
      }
    }
    if (freed > 0) book.setDirty();
    return freed;
  }

  // ------------------------------------------------------------------ raids

  private static Rec leader(MinecraftServer s, UUID id) {
    return id == null || !Nemesis.enabled() ? null : Nemesis.data(s).get(id);
  }

  /** Is the commander or the champion of this raid a Nemesis with this trait? */
  static boolean leads(MinecraftServer s, Raids.Raid r, int bloc, int bit) {
    for (var c : new Raids.Champion[] {r.commander, r.champion}) if (c != null && c.alive && is(leader(s, c.nemesis), bloc, bit)) return true;
    return false;
  }

  static boolean drills(MinecraftServer s, UUID id) {
    return is(leader(s, id), 2, 10);
  }

  static void spyCaught(MinecraftServer s, Raids.Raid r) {
    for (var c : new Raids.Champion[] {r.commander, r.champion}) {
      var n = c == null ? null : leader(s, c.nemesis);
      if (is(n, 0, 5)) caught(s.overworld(), r.player, n, 5);
    }
  }

  // ------------------------------------------------------------------ the Veiled

  static final class Veil {
    final ResourceKey<Level> dim;
    long closeSince = -1, seenAt, missing;

    Veil(ResourceKey<Level> dim, long now) {
      this.dim = dim;
      seenAt = now;
    }
  }

  /** How a veil came off. */
  enum Off {
    STRUCK,
    LIGHT,
    CLOSE
  }

  static final Map<UUID, Veil> VEILS = new HashMap<>();

  static boolean veiledFor(UUID player) {
    if (VEILS.isEmpty()) return false;
    var server = net.neoforged.neoforge.server.ServerLifecycleHooks.getCurrentServer();
    if (server == null) return false;
    for (var e : VEILS.entrySet()) {
      var l = server.getLevel(e.getValue().dim);
      var ent = l == null ? null : l.getEntity(e.getKey());
      if (ent != null && player.toString().equals(ent.getPersistentData().getStringOr(VEIL_FOR, ""))) return true;
    }
    return false;
  }

  /** The Nemesis comes as a resident of its own faction. Null when no resident could be made. */
  static Mob veil(ServerPlayer p, ServerLevel l, Rec n, BlockPos at) {
    var den = Denizens.spawn(l, at, n.faction, 0, Math.clamp(n.rank, 1, 5));
    if (den == null) return null;
    den.getPersistentData().putString(VEIL, n.id.toString());
    den.getPersistentData().putString(VEIL_FOR, p.getStringUUID());
    n.entity = den.getUUID();
    Nemesis.data(l.getServer()).setDirty();
    VEILS.put(den.getUUID(), new Veil(l.dimension(), l.getGameTime()));
    return den;
  }

  static void joined(EntityJoinLevelEvent e) {
    if (!(e.getLevel() instanceof ServerLevel l) || e.getEntity().getPersistentData().getStringOr(VEIL, "").isEmpty()) return;
    VEILS.computeIfAbsent(e.getEntity().getUUID(), k -> new Veil(l.dimension(), l.getGameTime()));
  }

  private static boolean lantern(ItemStack stack) {
    return !stack.isEmpty() && BuiltInRegistries.ITEM.getKey(stack.getItem()).getPath().contains("lantern");
  }

  static boolean holdsLantern(ServerPlayer p) {
    return lantern(p.getMainHandItem()) || lantern(p.getOffhandItem());
  }

  private static boolean lanternNear(ServerLevel l, BlockPos at) {
    for (var b : BlockPos.betweenClosed(at.offset(-4, -2, -4), at.offset(4, 3, 4)))
      if (BuiltInRegistries.BLOCK.getKey(l.getBlockState(b).getBlock()).getPath().contains("lantern")) return true;
    return false;
  }

  /** The face comes off: the resident is gone and the Nemesis stands where it stood. */
  static Mob reveal(ServerLevel l, Mob den, ServerPlayer p, Off how) {
    var d = Nemesis.data(l.getServer());
    var n = d.get(NemesisData.uuid(den.getPersistentData().getStringOr(VEIL, "")));
    var at = den.blockPosition();
    VEILS.remove(den.getUUID());
    den.discard();
    if (n == null || n.state != State.ALIVE) return null;
    n.entity = null;
    var m = NemesisBody.spawn(l, n, at);
    if (m == null) return null;
    l.sendParticles(ParticleTypes.LARGE_SMOKE, m.getX(), m.getY() + 1, m.getZ(), 30, .35, .8, .35, .02);
    l.playSound(null, at, Sounds.get("art.shadowstep"), SoundSource.HOSTILE, 1.4f, .8f);
    var lv = NemesisBody.live(m);
    m.getPersistentData().putInt(NemesisBody.AMBIENT, 1);
    if (p == null) return m;
    lv.player = p.getUUID();
    Nemesis.know(n, p.getUUID(), 1);
    boolean may = !p.isCreative() && !p.isSpectator();
    switch (how) {
      case STRUCK -> {
        lv.parleyed = lv.engaged = true;
        Noctis.say(p, T.tr("§cThe face comes off. It was %s all along.", NemesisBody.title(n)));
        if (may) m.setTarget(p);
      }
      case LIGHT -> {
        Noctis.buff(m, MobEffects.WEAKNESS, 200, 1);
        Noctis.buff(m, MobEffects.SLOWNESS, 200, 1);
        Noctis.say(p, T.tr("§6The light shows you who has been walking toward you: %s.", NemesisBody.title(n)));
        caught(l, p.getUUID(), n, 10);
      }
      case CLOSE -> {
        lv.parleyed = true;
        Noctis.buff(m, MobEffects.STRENGTH, 100, 0);
        Noctis.say(p, T.tr("§cThe one walking beside you was %s.", NemesisBody.title(n)));
        if (may) m.setTarget(p);
      }
    }
    hint(p);
    return m;
  }

  static void veilStruck(LivingIncomingDamageEvent e) {
    if (!(e.getEntity() instanceof Mob m) || !(m.level() instanceof ServerLevel l) || m.getPersistentData().getStringOr(VEIL, "").isEmpty()) return;
    if (e.getSource().is(DamageTypeTags.BYPASSES_INVULNERABILITY)) return;
    // whatever hits it, nobody has assaulted a resident
    e.setCanceled(true);
    if (e.getSource().getEntity() instanceof ServerPlayer p) reveal(l, m, p, Off.STRUCK);
  }

  static void veilUsed(PlayerInteractEvent.EntityInteract e) {
    if (!(e.getEntity() instanceof ServerPlayer p) || !(e.getTarget() instanceof Mob m) || m.getPersistentData().getStringOr(VEIL, "").isEmpty()) return;
    e.setCanceled(true);
    e.setCancellationResult(InteractionResult.SUCCESS);
    reveal((ServerLevel) p.level(), m, p, holdsLantern(p) ? Off.LIGHT : Off.CLOSE);
  }

  static void veilTick(ServerTickEvent.Post e) {
    if (VEILS.isEmpty() || !Nemesis.enabled()) return;
    var s = e.getServer();
    long gt = s.overworld().getGameTime();
    if (Math.floorMod(gt, 10) != 8) return;
    for (var entry : new ArrayList<>(VEILS.entrySet())) {
      var v = entry.getValue();
      var l = s.getLevel(v.dim);
      if (l == null || !(l.getEntity(entry.getKey()) instanceof Mob m) || !m.isAlive()) {
        if (++v.missing > 6) VEILS.remove(entry.getKey());
        continue;
      }
      v.missing = 0;
      think(l, m, v, l.getGameTime());
    }
  }

  static void think(ServerLevel l, Mob m, Veil v, long gt) {
    var p = l.getServer().getPlayerList().getPlayer(NemesisData.uuid(m.getPersistentData().getStringOr(VEIL_FOR, "")));
    boolean here = p != null && p.level() == l && p.isAlive() && !p.isSpectator() && m.distanceToSqr(p) < 48 * 48;
    if (!here) {
      if (gt - v.seenAt > NemesisBody.IDLE_LIFE) {
        var d = Nemesis.data(l.getServer());
        var n = d.get(NemesisData.uuid(m.getPersistentData().getStringOr(VEIL, "")));
        if (n != null && m.getUUID().equals(n.entity)) {
          n.entity = null;
          d.setDirty();
        }
        VEILS.remove(m.getUUID());
        m.discard();
      }
      return;
    }
    v.seenAt = gt;
    double dist = m.distanceToSqr(p);
    var at = m.blockPosition();
    if (holdsLantern(p) && dist < 64 && m.hasLineOfSight(p) || sunlit(l, at) || lanternNear(l, at)) {
      reveal(l, m, p, Off.LIGHT);
      return;
    }
    if (dist < 16) {
      if (v.closeSince < 0) v.closeSince = gt;
      else if (gt - v.closeSince >= 100) reveal(l, m, p, Off.CLOSE);
    } else v.closeSince = -1;
    if (dist > 9) m.getNavigation().moveTo(p, .6);
  }
}
