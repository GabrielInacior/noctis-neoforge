package br.noctis;

import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.UUID;
import net.minecraft.core.BlockPos;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.network.protocol.game.ClientboundSetSubtitleTextPacket;
import net.minecraft.network.protocol.game.ClientboundSetTitleTextPacket;
import net.minecraft.network.protocol.game.ClientboundSetTitlesAnimationPacket;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.world.Difficulty;
import net.minecraft.world.entity.EntitySpawnReason;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.neoforged.neoforge.common.NeoForge;
import net.neoforged.neoforge.event.entity.EntityJoinLevelEvent;

/**
 * The staged fights of the story (docs/LORE.md, "Story third round"): a few waves that rise around the player. A scene asks for one with the
 * effect {@code trial:<id>}; winning it sets the flag {@code won_<id>}, which the next scene and the thread step read. A lost or abandoned trial
 * stays pending and comes back when the player is calm in the right place, so no story can be locked by a defeat.
 */
final class Trials {
  private Trials() {}

  static final String TAG = "noctis_trial", PENDING = "trialPending", NEXT = "trialAt";
  static final int RANGE = 56;
  static final long LIMIT = 6000, AGAIN = 1200, SOON = 600;
  static final String FROM = "trialFrom";
  /** The road trials meet the player on the way: this far from where they were asked for. */
  static final int ROAD = 48;

  record Foe(EntityType<? extends Mob> type, String name, int count, double health) {}

  record Trial(String id, String where, List<List<Foe>> waves) {}

  static final class Run {
    Trial trial;
    ServerLevel level;
    BlockPos center;
    int wave = -1;
    long until;
    final List<UUID> foes = new ArrayList<>();
  }

  static final Map<UUID, Run> RUNS = new HashMap<>();
  private static Map<String, Trial> all;

  static Map<String, Trial> all() {
    if (all != null) return all;
    var m = new HashMap<String, Trial>();
    var lost = T.n("Unremembered");
    var drowned = T.n("Nameless Drowned");
    var collector = T.n("Collector of the Cradle");
    add(m, new Trial("prologue", "any", List.of(List.of(new Foe(EntityType.HUSK, lost, 2, 12)), List.of(new Foe(EntityType.HUSK, lost, 3, 14)))));
    add(m, new Trial("lim_vigil", "realm:limiar", List.of(
        List.of(new Foe(EntityType.HUSK, drowned, 3, 24)), List.of(new Foe(EntityType.HUSK, drowned, 4, 28)),
        List.of(new Foe(EntityType.HUSK, drowned, 4, 32), new Foe(EntityType.STRAY, lost, 2, 30)))));
    add(m, new Trial("crd_collectors", "realm:gehena", List.of(
        List.of(new Foe(EntityType.VINDICATOR, collector, 2, 40)), List.of(new Foe(EntityType.VINDICATOR, collector, 3, 44), new Foe(EntityType.WITHER_SKELETON, lost, 2, 34)))));
    return all = m;
  }

  private static void add(Map<String, Trial> m, Trial t) {
    m.put(t.id(), t);
  }

  static void init() {
    NeoForge.EVENT_BUS.addListener(Trials::joined);
  }

  /** A foe saved with the world whose run is gone (a restart, a logout) does not come back. */
  static void joined(EntityJoinLevelEvent e) {
    if (e.getLevel().isClientSide() || !e.getEntity().entityTags().contains(TAG) || !e.loadedFromDisk()) return;
    e.setCanceled(true);
  }

  static boolean running(ServerPlayer p) {
    return RUNS.containsKey(p.getUUID());
  }

  static boolean inPlace(ServerPlayer p, Trial t) {
    return !t.where().startsWith("realm:") || Denizens.realm(p.level()).equals(t.where().substring(6));
  }

  /** Asks for a trial: it starts now when the player stands where it happens, else it waits. */
  static void request(ServerPlayer p, String id) {
    var t = all().get(id);
    if (t == null || won(p, id)) return;
    Noctis.data(p).putString(PENDING, id);
    // the first night is staged around its mentor; the others come later, when the player has gone on
    if (id.equals("prologue")) {
      if (inPlace(p, t)) start(p, t, p.blockPosition());
    } else {
      p.getPersistentData().putLong(NEXT, p.level().getGameTime() + SOON);
      p.getPersistentData().putLong(FROM, p.blockPosition().asLong());
    }
  }

  static boolean won(ServerPlayer p, String id) {
    var b = Quests.peek(p);
    return b != null && b.flags.contains("won_" + id);
  }

  static void start(ServerPlayer p, Trial t, BlockPos center) {
    stop(p);
    var r = new Run();
    r.trial = t;
    r.level = (ServerLevel) p.level();
    r.center = center.immutable();
    r.until = p.level().getGameTime() + LIMIT;
    RUNS.put(p.getUUID(), r);
    Noctis.data(p).putString(PENDING, t.id());
    if (!t.id().equals("prologue") && !Rewards.paid(p, "trial:" + t.id())) Noctis.say(p, T.tr("§6This trial pays %s.", Coins.words(Rewards.TRIAL)));
  }

  static void stop(ServerPlayer p) {
    var r = RUNS.remove(p.getUUID());
    if (r == null) return;
    for (var id : r.foes) {
      var e = r.level.getEntity(id);
      if (e != null && e.isAlive()) {
        r.level.sendParticles(ParticleTypes.SOUL, e.getX(), e.getY() + 1, e.getZ(), 8, .3, .5, .3, .02);
        e.discard();
      }
    }
  }

  /** Every ten ticks for each player. */
  static void tick(ServerPlayer p, long now) {
    var r = RUNS.get(p.getUUID());
    if (r == null) {
      var id = Noctis.data(p).getStringOr(PENDING, "");
      if (id.isEmpty() || id.equals("prologue") || now < p.getPersistentData().getLongOr(NEXT, 0L)) return;
      var t = all().get(id);
      if (t == null || won(p, id)) {
        Noctis.data(p).remove(PENDING);
        return;
      }
      if (id.equals("crd_collectors") && BlockPos.of(p.getPersistentData().getLongOr(FROM, 0L)).distSqr(p.blockPosition()) < ROAD * ROAD) return;
      if (inPlace(p, t) && p.isAlive() && !p.isSpectator() && !SceneTalk.busy(p) && SceneTalk.calm(p)) start(p, t, p.blockPosition());
      return;
    }
    if (!p.isAlive() || p.level() != r.level || p.distanceToSqr(r.center.getCenter()) > RANGE * RANGE || now > r.until) {
      stop(p);
      p.getPersistentData().putLong(NEXT, now + AGAIN);
      Noctis.say(p, T.tr("§8The moment passes. It will come again."));
      return;
    }
    for (var id : r.foes) {
      var e = r.level.getEntity(id);
      if (e instanceof Mob m && m.isAlive()) {
        if (m.getTarget() == null && !p.isCreative()) m.setTarget(p);
        return;
      }
    }
    if (++r.wave < r.trial.waves().size()) spawn(p, r, r.trial.waves().get(r.wave));
    else win(p, r);
  }

  private static void spawn(ServerPlayer p, Run r, List<Foe> wave) {
    r.foes.clear();
    var rng = p.getRandom();
    var l = r.level;
    l.playSound(null, r.center, SoundEvents.BELL_BLOCK, SoundSource.HOSTILE, 2f, .6f);
    if (l.getDifficulty() == Difficulty.PEACEFUL) return;
    double turn = rng.nextDouble() * Math.PI * 2;
    int total = 0;
    for (var f : wave) total += f.count();
    int i = 0;
    for (var f : wave)
      for (int k = 0; k < f.count(); k++, i++) {
        var m = f.type().create(l, EntitySpawnReason.EVENT);
        if (m == null) continue;
        double a = turn + Math.PI * 2 * i / total, d = 14 + rng.nextInt(5);
        var at = ground(l, r.center.offset((int) Math.round(Math.cos(a) * d), 0, (int) Math.round(Math.sin(a) * d)), r.center);
        m.snapTo(at.getX() + .5, at.getY(), at.getZ() + .5, rng.nextFloat() * 360, 0);
        m.addTag(TAG);
        // readable at night and in the storm
        m.addEffect(new net.minecraft.world.effect.MobEffectInstance(net.minecraft.world.effect.MobEffects.GLOWING, -1, 0, false, false));
        m.setPersistenceRequired();
        m.setCustomName(T.tr(f.name()));
        double hp = f.health() * (1 + Math.min(100, Web.level(p)) / 80.0);
        var attr = m.getAttribute(Attributes.MAX_HEALTH);
        if (attr != null) attr.setBaseValue(hp);
        m.setHealth((float) hp);
        for (var slot : net.minecraft.world.entity.EquipmentSlot.values()) m.setDropChance(slot, 0);
        l.addFreshEntity(m);
        if (!p.isCreative()) m.setTarget(p);
        r.foes.add(m.getUUID());
        l.sendParticles(ParticleTypes.SOUL_FIRE_FLAME, m.getX(), m.getY() + .2, m.getZ(), 18, .3, .1, .3, .02);
        l.sendParticles(ParticleTypes.LARGE_SMOKE, m.getX(), m.getY() + 1, m.getZ(), 10, .2, .5, .2, .01);
      }
  }

  /** The highest floor with two blocks of room near the centre's height (works under a roof too). */
  static BlockPos ground(ServerLevel l, BlockPos at, BlockPos fallback) {
    for (int dy = 6; dy >= -8; dy--) {
      var b = at.above(dy);
      if (l.getBlockState(b.below()).isSolidRender() && l.getBlockState(b).getCollisionShape(l, b).isEmpty() && l.getBlockState(b.above()).getCollisionShape(l, b.above()).isEmpty()) return b;
    }
    return fallback;
  }

  static void win(ServerPlayer p, Run r) {
    RUNS.remove(p.getUUID());
    Noctis.data(p).remove(PENDING);
    var s = Quests.server(p);
    Quests.setFlag(Quests.book(s, p), "won_" + r.trial.id());
    Quests.dirty(s);
    Journals.changed(p);
    Rewards.once(p, "trial:" + r.trial.id(), Rewards.TRIAL, T.tr("Trial won"));
    title(p, T.tr("§6The night gives ground"), T.tr("§7You are still standing"));
    r.level.playSound(null, p.blockPosition(), SoundEvents.BELL_RESONATE, SoundSource.PLAYERS, 1.5f, 1f);
    r.level.sendParticles(ParticleTypes.END_ROD, p.getX(), p.getY() + 1, p.getZ(), 40, 1.5, 1, 1.5, .05);
  }

  static void title(ServerPlayer p, net.minecraft.network.chat.Component title, net.minecraft.network.chat.Component sub) {
    if (p.connection == null) return;
    p.connection.send(new ClientboundSetTitlesAnimationPacket(10, 60, 30));
    p.connection.send(new ClientboundSetSubtitleTextPacket(sub));
    p.connection.send(new ClientboundSetTitleTextPacket(title));
  }
}
