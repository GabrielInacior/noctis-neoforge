package br.noctis;

import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.UUID;
import net.minecraft.core.BlockPos;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.network.protocol.game.ClientboundGameEventPacket;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.InteractionResult;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.effect.MobEffects;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.EntitySpawnReason;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.EquipmentSlot;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.level.Level;
import net.neoforged.neoforge.common.NeoForge;
import net.neoforged.neoforge.event.RegisterCommandsEvent;
import net.neoforged.neoforge.event.entity.EntityJoinLevelEvent;
import net.neoforged.neoforge.event.entity.player.PlayerEvent;
import net.neoforged.neoforge.event.entity.player.PlayerInteractEvent;

/**
 * The first hour (docs/LORE.md, "Story third round"): a bell where there is no bell, a storm only this player sees, Wenna Sallow the
 * lamp-warden, a first hunt and the choice of a pact. Every stage is kept in the player's data, so a restart repeats the stage and never
 * skips it. A player who already has a pact, or who takes one by any other road, is never interrupted.
 */
final class Prologue {
  private Prologue() {}

  static final String STAGE = "prologue", SINCE = "prologueT", MENTOR = "noctis_mentor";
  static final int WAITING = 0, OMEN = 1, MEETING = 2, HUNT = 3, CHOICE = 4, DONE = 5;
  /** Ten-tick steps before the night may call, and after which it calls even by day. */
  static final int EARLIEST = 120, LATEST = 600;
  static final long STAY = 12000;

  static final class State {
    Mob mentor;
    long at;
    boolean stormy;
    int step;
  }

  static final Map<UUID, State> STATES = new HashMap<>();

  static void init() {
    NeoForge.EVENT_BUS.addListener(Prologue::interact);
    NeoForge.EVENT_BUS.addListener(Prologue::joined);
    NeoForge.EVENT_BUS.addListener(Prologue::logout);
    NeoForge.EVENT_BUS.addListener(Prologue::commands);
  }

  static int stage(ServerPlayer p) {
    return Noctis.get(p, STAGE);
  }

  private static void stage(ServerPlayer p, int s) {
    Noctis.put(p, STAGE, s);
    var st = state(p);
    st.at = p.level().getGameTime();
    st.step = 0;
  }

  static State state(ServerPlayer p) {
    return STATES.computeIfAbsent(p.getUUID(), u -> {
      var s = new State();
      s.at = p.level().getGameTime();
      return s;
    });
  }

  static boolean active(ServerPlayer p) {
    int s = stage(p);
    return s > WAITING && s < DONE;
  }

  static boolean chose(ServerPlayer p) {
    var b = Quests.peek(p);
    return b != null && (b.flags.contains("prologue_vampire") || b.flags.contains("prologue_werewolf") || b.flags.contains("prologue_hunter"));
  }

  static void commands(RegisterCommandsEvent e) {
    e.getDispatcher().register(net.minecraft.commands.Commands.literal("noctis").then(net.minecraft.commands.Commands.literal("prologue")
        .then(net.minecraft.commands.Commands.literal("skip").executes(c -> {
          finish(c.getSource().getPlayerOrException(), false);
          return 1;
        }))
        .then(net.minecraft.commands.Commands.literal("start").requires(net.minecraft.commands.Commands.hasPermission(net.minecraft.commands.Commands.LEVEL_GAMEMASTERS)).executes(c -> {
          var p = c.getSource().getPlayerOrException();
          begin(p);
          return 1;
        }))));
  }

  static void begin(ServerPlayer p) {
    end(p);
    var b = Quests.book(Quests.server(p), p);
    for (var id : List.of("pro_1", "pro_2", "pro_3")) b.seen.remove(id);
    b.flags.remove("won_prologue");
    b.resume.keySet().removeIf(k -> k.startsWith("pro_"));
    stage(p, OMEN);
  }

  /** Every ten ticks for each player. */
  static void tick(ServerPlayer p, long now) {
    int stage = stage(p);
    if (stage >= DONE || !Quests.enabled() || p.isSpectator() || !p.isAlive()) return;
    if (Noctis.get(p, "path") != 0) {
      finish(p, false);
      return;
    }
    var st = state(p);
    boolean home = p.level().dimension() == Level.OVERWORLD;
    switch (stage) {
      case WAITING -> {
        if (!home || p.isCreative() || !SceneTalk.reachable(p)) return;
        int t = Noctis.get(p, SINCE) + 1;
        Noctis.put(p, SINCE, t);
        boolean night = NpcBrain.night((ServerLevel) p.level());
        if (t >= EARLIEST && (night || t >= LATEST) && !SceneTalk.busy(p) && SceneTalk.calm(p) && !p.isInWater()) stage(p, OMEN);
      }
      case OMEN -> {
        if (!home) return;
        long age = now - st.at;
        if (st.step == 0) {
          st.step = 1;
          storm(p, true);
          p.addEffect(new MobEffectInstance(MobEffects.DARKNESS, 120, 0, false, false));
          toll(p, .5f);
          Noctis.say(p, T.tr("§7§oA bell is ringing where there is no bell."));
        } else if (st.step == 1 && age >= 70) {
          st.step = 2;
          toll(p, .45f);
          Trials.title(p, T.tr("§7The lamp is going out"), T.tr("§8Something remembers you"));
        } else if (st.step == 2 && age >= 160) {
          st.step = 3;
          toll(p, .4f);
          arrive(p);
          stage(p, MEETING);
        }
        if (age % 20 < 10) drift(p);
      }
      case MEETING -> {
        if (!keep(p, st, home)) return;
        if (seen(p, "pro_1")) {
          stage(p, HUNT);
          Trials.start(p, Trials.all().get("prologue"), st.mentor.blockPosition());
        } else if (now - st.at >= 30 && st.step == 0 && st.mentor.distanceToSqr(p) < 100) {
          if (talk(p, st, "pro_1")) st.step = 1;
        }
      }
      case HUNT -> {
        if (!keep(p, st, home)) return;
        if (Trials.won(p, "prologue")) {
          stage(p, CHOICE);
          storm(p, false);
          toll(p, .8f);
        } else if (!Trials.running(p) && now - st.at > 100 && SceneTalk.calm(p)) {
          Trials.start(p, Trials.all().get("prologue"), st.mentor.blockPosition());
          st.at = now;
        } else if (Trials.running(p)) {
          p.level().sendParticles(ParticleTypes.END_ROD, st.mentor.getX(), st.mentor.getY() + 1.6, st.mentor.getZ(), 2, .15, .15, .15, .01);
        }
      }
      case CHOICE -> {
        if (!keep(p, st, home)) return;
        if (chose(p)) {
          if (!SceneTalk.busy(p)) finish(p, true);
        } else if (seen(p, "pro_3")) {
          // "none yet": she has said her last word and goes
          if (!SceneTalk.busy(p)) finish(p, true);
        } else if (st.step == 0 && now - st.at >= 80 && !seen(p, "pro_2")) {
          if (talk(p, st, "pro_2")) st.step = 1;
        } else if (st.step < 2 && seen(p, "pro_2") && !SceneTalk.busy(p)) {
          if (talk(p, st, "pro_3")) st.step = 2;
        } else if (now - st.at > STAY && !SceneTalk.busy(p)) finish(p, true);
      }
      default -> {}
    }
  }

  /** Brings the warden back when she is gone (restart, the player went far). False when there is nobody to talk to yet. */
  private static boolean keep(ServerPlayer p, State st, boolean home) {
    if (!home) return false;
    if (st.mentor != null && st.mentor.isAlive() && st.mentor.level() == p.level() && st.mentor.distanceToSqr(p) < 48 * 48) return true;
    if (SceneTalk.busy(p)) return false;
    Trials.stop(p);
    arrive(p);
    st.step = 0;
    st.at = p.level().getGameTime();
    return false;
  }

  static boolean seen(ServerPlayer p, String scene) {
    var b = Quests.peek(p);
    return b != null && b.seen.contains(scene);
  }

  private static boolean talk(ServerPlayer p, State st, String scene) {
    if (SceneTalk.busy(p) || !SceneTalk.reachable(p)) return false;
    var sc = DialogueScripts.get(scene);
    if (sc == null || !SceneTalk.open(p, sc, null, Dialogue.characterName("wenna"), -1, (who, node) -> {})) return false;
    return true;
  }

  private static void arrive(ServerPlayer p) {
    var st = state(p);
    if (st.mentor != null) st.mentor.discard();
    var l = (ServerLevel) p.level();
    var look = p.getLookAngle();
    double len = Math.max(.1, Math.hypot(look.x, look.z));
    var want = p.blockPosition().offset((int) Math.round(look.x / len * 5), 0, (int) Math.round(look.z / len * 5));
    var at = Trials.ground(l, want, p.blockPosition());
    var m = EntityType.WANDERING_TRADER.create(l, EntitySpawnReason.EVENT);
    if (m == null) return;
    float yaw = (float) Math.toDegrees(Math.atan2(at.getX() + .5 - p.getX(), p.getZ() - at.getZ() - .5));
    m.snapTo(at.getX() + .5, at.getY(), at.getZ() + .5, yaw, 0);
    m.setYHeadRot(yaw);
    m.setNoAi(true);
    m.setInvulnerable(true);
    m.setSilent(true);
    m.setPersistenceRequired();
    m.addTag(MENTOR);
    m.setCustomName(T.tr("§eWenna Sallow, Lamp-Warden").copy().withStyle(s -> s.withInsertion(CastLook.INSERT + "wenna")));
    m.setCustomNameVisible(true);
    m.setItemSlot(EquipmentSlot.MAINHAND, new ItemStack(Items.SOUL_LANTERN));
    m.setDropChance(EquipmentSlot.MAINHAND, 0);
    l.addFreshEntity(m);
    st.mentor = m;
    bolt(l, at);
    l.sendParticles(ParticleTypes.SOUL_FIRE_FLAME, m.getX(), m.getY() + .2, m.getZ(), 40, .6, .1, .6, .03);
  }

  private static void bolt(ServerLevel l, BlockPos at) {
    var b = EntityType.LIGHTNING_BOLT.create(l, EntitySpawnReason.TRIGGERED);
    if (b == null) return;
    b.snapTo(at.getX() + .5, at.getY(), at.getZ() + .5);
    b.setVisualOnly(true);
    l.addFreshEntity(b);
  }

  private static void toll(ServerPlayer p, float pitch) {
    p.level().playSound(null, p.blockPosition(), SoundEvents.BELL_BLOCK, SoundSource.AMBIENT, 3f, pitch);
    p.level().playSound(null, p.blockPosition(), SoundEvents.BELL_RESONATE, SoundSource.AMBIENT, 1f, pitch);
  }

  /** Souls drifting in toward the player: the direction of the thing that remembers. */
  private static void drift(ServerPlayer p) {
    var rng = p.getRandom();
    for (int i = 0; i < 10; i++) {
      double a = rng.nextDouble() * Math.PI * 2, d = 5 + rng.nextDouble() * 6;
      p.level().sendParticles(ParticleTypes.SCULK_SOUL, p.getX() + Math.cos(a) * d, p.getY() + rng.nextDouble() * 2, p.getZ() + Math.sin(a) * d, 1, 0, .1, 0, .01);
    }
  }

  /** A storm only this player sees: the world's weather is not touched. */
  static void storm(ServerPlayer p, boolean on) {
    var st = state(p);
    st.stormy = on;
    if (p.connection == null) return;
    var l = p.level();
    float rain = on ? 1f : l.getRainLevel(1f), thunder = on ? 1f : l.getThunderLevel(1f);
    p.connection.send(new ClientboundGameEventPacket(ClientboundGameEventPacket.RAIN_LEVEL_CHANGE, rain));
    p.connection.send(new ClientboundGameEventPacket(ClientboundGameEventPacket.THUNDER_LEVEL_CHANGE, thunder));
  }

  private static void end(ServerPlayer p) {
    var st = STATES.remove(p.getUUID());
    Trials.stop(p);
    if (Noctis.data(p).getStringOr(Trials.PENDING, "").equals("prologue")) Noctis.data(p).remove(Trials.PENDING);
    if (st == null) return;
    if (st.mentor != null && st.mentor.isAlive() && st.mentor.level() instanceof ServerLevel l) {
      l.sendParticles(ParticleTypes.SOUL, st.mentor.getX(), st.mentor.getY() + 1, st.mentor.getZ(), 30, .3, .8, .3, .03);
      st.mentor.discard();
    }
    if (st.stormy) storm(p, false);
    STATES.remove(p.getUUID());
  }

  static void finish(ServerPlayer p, boolean told) {
    boolean was = active(p);
    end(p);
    Noctis.put(p, STAGE, DONE);
    if (was && told) {
      Rewards.once(p, "prologue", Rewards.PROLOGUE, T.tr("The first night"));
      if (chose(p)) Noctis.say(p, T.tr("§eWenna Sallow§7: Use what I gave you when you are ready. The Hall will open."));
      else Noctis.say(p, T.tr("§eWenna Sallow§7: When you are ready, a chalice, a fang or a medal will open the Hall. Your Atlas knows how they are made."));
    }
  }

  static void interact(PlayerInteractEvent.EntityInteract e) {
    Entity t = e.getTarget();
    if (!t.entityTags().contains(MENTOR)) return;
    e.setCanceled(true);
    e.setCancellationResult(InteractionResult.SUCCESS);
    if (e.getHand() != InteractionHand.MAIN_HAND || !(e.getEntity() instanceof ServerPlayer p) || SceneTalk.busy(p)) return;
    var st = state(p);
    if (st.mentor != t) return;
    if (stage(p) == MEETING) talk(p, st, "pro_1");
    else if (stage(p) == CHOICE && !chose(p)) {
      var b = Quests.book(Quests.server(p), p);
      var scene = b.seen.contains("pro_2") ? "pro_3" : "pro_2";
      b.seen.remove(scene);
      b.resume.remove(scene);
      talk(p, st, scene);
    }
  }

  static void joined(EntityJoinLevelEvent e) {
    if (e.getLevel().isClientSide() || !e.loadedFromDisk() || !e.getEntity().entityTags().contains(MENTOR)) return;
    e.setCanceled(true);
  }

  static void logout(PlayerEvent.PlayerLoggedOutEvent e) {
    if (e.getEntity() instanceof ServerPlayer p) {
      var st = STATES.remove(p.getUUID());
      Trials.stop(p);
      if (st != null && st.mentor != null) st.mentor.discard();
    }
  }
}
