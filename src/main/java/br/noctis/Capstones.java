package br.noctis;

import static br.noctis.Noctis.*;

import java.util.ArrayList;
import java.util.List;
import java.util.UUID;
import net.minecraft.core.BlockPos;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.network.chat.ClickEvent;
import net.minecraft.network.chat.Component;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.world.Difficulty;
import net.minecraft.world.entity.EntitySpawnReason;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.phys.Vec3;
import net.neoforged.neoforge.common.NeoForge;
import net.neoforged.neoforge.event.entity.living.LivingDeathEvent;
import net.neoforged.neoforge.event.entity.living.LivingIncomingDamageEvent;
import net.neoforged.neoforge.event.tick.ServerTickEvent;

/**
 * The Capstone Capstones (docs/PROGRESSION.md "Capstone trials"): at Blood Level 90, 95 and 100 a character may face a champion of their own
 * pact in a ring of light, each pact with its own mechanic, and the first victory grants the pact's Ultimate Art (see {@link Ultimate}). The
 * second and third make it stronger. Started from the line of chat offered at those levels or with {@code /noctis trial start}; no screen.
 *
 * <ul>
 * <li>Vampire, <b>the Mirror of Thirst</b>: your blood drains away, only biting back holds it; bats ward the champion until they die.</li>
 * <li>Werewolf, <b>the Moon Hunt</b>: the fight is only won inside a moonbeam that moves; outside it you bleed and the alpha mends.</li>
 * <li>Hunter, <b>the Vigil of Ash</b>: the champion is shielded until all four braziers burn; you light one by standing on it.</li>
 * </ul>
 * Every champion also marks the ground under you and strikes it a moment later: move. The champion's health is taken from your own damage
 * ({@link Might#dps}) so the fight is of the same length whatever the build. State is in memory: leaving, dying or quitting fails it.
 */
final class Capstones {
  private Capstones() {}

  static final int[] LEVELS = {90, 95, 100};
  static final double[] SECONDS = {70, 90, 110};
  static final double RING = 16, LEAVE = 24;
  static final int MAX_RUNS = 4, SLAM_EVERY = 120, SLAM_WARN = 30, FAIL_WAIT = 2400, TIME_LIMIT = 6000;
  static final String TAG = "noctisTrial", BROOD = "noctisTrialBrood";

  static final String[] TITLES = {"", T.n("The Mirror of Thirst"), T.n("The Moon Alpha"), T.n("The Warden of Ash")};
  static final String[] CHAMPIONS = {"", "vampire_matriarch", "packlord_werewolf", "grave_champion"};
  static final String[] ADDS = {"", "vampire_bat", "young_werewolf", "wailing_spirit"};

  static final class Run {
    UUID owner;
    ServerLevel level;
    int rank, pact;
    Vec3 center;
    Mob boss;
    final List<Mob> adds = new ArrayList<>();
    long start, nextAdds, nextSlam, slamDue, nextMoon;
    Vec3 slam, moon;
    final Vec3[] braziers = new Vec3[4];
    final int[] hold = new int[4];
    final long[] lit = new long[4];
    int phase = 1, away;
  }

  static final List<Run> RUNS = new ArrayList<>();

  static void init() {
    var bus = NeoForge.EVENT_BUS;
    bus.addListener(ServerTickEvent.Post.class, Perf.w("Capstones.tick", Capstones::tick));
    bus.addListener(Capstones::incoming);
    bus.addListener(Capstones::died);
    // a champion or its brood left on disk by a crash belongs to no trial: it does not come back
    bus.addListener((net.neoforged.neoforge.event.entity.EntityJoinLevelEvent e) -> {
      if (e.loadedFromDisk() && (e.getEntity().getPersistentData().getIntOr(TAG, 0) > 0 || e.getEntity().getPersistentData().getBooleanOr(BROOD, false))) e.setCanceled(true);
    });
    bus.addListener(net.neoforged.neoforge.event.RegisterCommandsEvent.class, Capstones::commands);
    bus.addListener((net.neoforged.neoforge.event.entity.player.PlayerEvent.PlayerLoggedOutEvent e) -> {
      var r = run(e.getEntity().getUUID());
      if (r != null) end(r, false, null);
    });
    bus.addListener((net.neoforged.neoforge.event.server.ServerStoppingEvent e) -> {
      for (var r : new ArrayList<>(RUNS)) end(r, false, null);
    });
    Ultimate.init();
  }

  static Run run(UUID owner) {
    for (var r : RUNS) if (r.owner.equals(owner)) return r;
    return null;
  }

  /** The trial ranks a character has won: 0 to 3, which is also the rank of the Ultimate Art. */
  static int won(ServerPlayer p) {
    return Progress.geti(p, "ult");
  }

  /** The rank the character may attempt now, or 0. */
  static int open(ServerPlayer p) {
    int next = won(p) + 1;
    return get(p, "path") != 0 && next <= 3 && Web.level(p) >= LEVELS[next - 1] ? next : 0;
  }

  /** A line of chat with a button when a trial waits (at its level and at login). */
  static void offer(ServerPlayer p) {
    int r = open(p);
    if (r == 0) return;
    say(p, T.tr("§6✦ A Capstone Trial waits: §f%s§6. Find open ground.", T.tr(TITLES[get(p, "path")])));
    say(p, T.tr("§6This trial pays %s.", Coins.words(Rewards.CAPSTONE[Math.clamp(open(p), 1, 3)])));
    say(p, Component.empty().append(T.tr("§d[Accept the trial]")).withStyle(s -> s.withClickEvent(new ClickEvent.RunCommand("/noctis trial start"))));
  }

  static boolean start(ServerPlayer p) {
    int rank = open(p);
    var l = p.level();
    if (rank == 0) {
      int next = Math.min(3, won(p) + 1);
      say(p, won(p) >= 3 ? T.tr("§7You have won every Capstone Trial.") : T.tr("§7The next trial asks for Blood Level %s.", LEVELS[next - 1]));
      return false;
    }
    if (l.getDifficulty() == Difficulty.PEACEFUL || run(p.getUUID()) != null || RUNS.size() >= MAX_RUNS || active(p, "trialwait")) {
      say(p, T.tr("§7No trial can begin here and now."));
      return false;
    }
    int pact = get(p, "path");
    var r = new Run();
    r.owner = p.getUUID();
    r.level = l;
    r.rank = rank;
    r.pact = pact;
    r.center = p.position();
    r.start = l.getGameTime();
    r.nextAdds = r.start + 160;
    r.nextSlam = r.start + 80;
    r.boss = champion(p, r, CHAMPIONS[pact], 7);
    if (r.boss == null) return false;
    var name = T.tr(TITLES[pact]).withStyle(net.minecraft.ChatFormatting.GOLD);
    r.boss.setCustomName(name);
    r.boss.setCustomNameVisible(true);
    r.boss.getAttribute(Attributes.SCALE).setBaseValue(1.7);
    r.boss.getAttribute(Attributes.KNOCKBACK_RESISTANCE).setBaseValue(.8);
    r.boss.getAttribute(Attributes.ATTACK_DAMAGE).setBaseValue(p.getMaxHealth() * (.07 + .01 * rank));
    Might.setHealth(r.boss, health(p, rank));
    r.boss.getPersistentData().putInt(TAG, rank);
    r.boss.getPersistentData().putInt("xpHp", 200);
    r.boss.setGlowingTag(true);
    for (int i = 0; i < 4; i++) {
      double a = Math.PI / 4 + i * Math.PI / 2;
      r.braziers[i] = r.center.add(Math.cos(a) * 9, 0, Math.sin(a) * 9);
    }
    r.moon = r.center;
    r.nextMoon = r.start + 160;
    RUNS.add(r);
    Progress.play(p, T.tr(TITLES[pact]).withStyle(net.minecraft.ChatFormatting.GOLD), rule(pact), .7f);
    say(p, rule(pact));
    return true;
  }

  static Component rule(int pact) {
    return switch (pact) {
      case 1 -> T.tr("§7Your blood drains: bite back. Kill the bats that ward the champion. Step off marked ground.");
      case 2 -> T.tr("§7Fight inside the moonbeam. Outside it you bleed and the alpha mends. Step off marked ground.");
      default -> T.tr("§7Stand on the four braziers to light them, then strike while the ash is bright. Step off marked ground.");
    };
  }

  /** Enough health for about {@link #SECONDS} of the character's own sustained damage. */
  static double health(ServerPlayer p, int rank) {
    return Math.max(200, Might.dps(Might.stats(p)) * SECONDS[rank - 1]);
  }

  private static Mob champion(ServerPlayer p, Run r, String id, double distance) {
    int i = 0;
    while (i < Fiends.KINDS.length && !Fiends.KINDS[i].id().equals(id)) i++;
    if (i >= Fiends.KINDS.length) return null;
    var m = Fiends.HOLDERS.get(i).get().create(r.level, EntitySpawnReason.EVENT);
    if (m == null) return null;
    var look = p.getLookAngle();
    var flat = new Vec3(look.x, 0, look.z);
    flat = flat.lengthSqr() < 1e-4 ? new Vec3(0, 0, 1) : flat.normalize();
    var at = r.center.add(flat.scale(distance));
    if (!r.level.noCollision(m.getDimensions(m.getPose()).makeBoundingBox(at))) at = r.center;
    m.snapTo(at.x, at.y, at.z, p.getYRot() + 180, 0);
    m.setPersistenceRequired();
    m.getPersistentData().putInt("mightZone", -1);
    r.level.addFreshEntity(m);
    m.setTarget(p);
    r.level.sendParticles(ParticleTypes.SOUL_FIRE_FLAME, at.x, at.y + 1, at.z, 60, .5, 1, .5, .05);
    r.level.playSound(null, BlockPos.containing(at), SoundEvents.BEACON_ACTIVATE, SoundSource.HOSTILE, 1.5f, .5f);
    return m;
  }

  static void end(Run r, boolean victory, ServerPlayer p) {
    RUNS.remove(r);
    for (var m : r.adds) if (m.isAlive()) m.discard();
    if (!victory && r.boss != null && r.boss.isAlive()) r.boss.discard();
    if (p == null) return;
    if (!victory) {
      data(p).putLong("trialwait", now(p) + FAIL_WAIT);
      say(p, T.tr("§cThe trial is lost. The ring will wait a little before it opens again."));
      return;
    }
    Progress.seti(p, "ult", r.rank);
    Progress.addRenown(p, 60 * r.rank);
    Rewards.once(p, "capstone:" + r.rank, Rewards.CAPSTONE[Math.clamp(r.rank, 1, 3)], T.tr("Capstone Trial"));
    Progress.play(p, T.tr("§6Trial won"), r.rank == 1 ? T.tr("§dUltimate Art: %s", Ultimate.name(r.pact)) : T.tr("§dUltimate Art rank %s", ProgData.roman(r.rank)), 1.3f);
    if (r.rank == 1) {
      say(p, T.tr("§d✦ Ultimate Art learned: §f%s", Ultimate.name(r.pact)));
      say(p, T.tr("§7Blows charge it. Sneak and swap hands to unleash it."));
    } else say(p, T.tr("§d✦ %s rises to rank %s", Ultimate.name(r.pact), ProgData.roman(r.rank)));
    Progress.changed(p);
  }

  static void died(LivingDeathEvent e) {
    if (e.getEntity() instanceof ServerPlayer p) {
      var r = run(p.getUUID());
      if (r != null) end(r, false, p);
      return;
    }
    if (RUNS.isEmpty() || !(e.getEntity() instanceof Mob m) || m.getPersistentData().getIntOr(TAG, 0) == 0) return;
    for (var r : new ArrayList<>(RUNS))
      if (r.boss == m) end(r, true, m.level().getServer().getPlayerList().getPlayer(r.owner));
  }

  /** The wards of the three champions. */
  static void incoming(LivingIncomingDamageEvent e) {
    if (RUNS.isEmpty() || e.getEntity().getPersistentData().getIntOr(TAG, 0) == 0) return;
    for (var r : RUNS) {
      if (r.boss != e.getEntity()) continue;
      float k = ward(r, e.getSource().getEntity());
      if (k < 1) {
        e.setAmount(e.getAmount() * k);
        r.level.sendParticles(ParticleTypes.ENCHANTED_HIT, r.boss.getX(), r.boss.getY() + 2, r.boss.getZ(), 6, .5, .8, .5, .1);
      }
    }
  }

  /** The share of a blow that reaches the champion, given who strikes it: only the owner counts in full. */
  static float ward(Run r, net.minecraft.world.entity.Entity by) {
    if (r.pact == 1) return r.adds.stream().anyMatch(LivingEntity::isAlive) ? .2f : 1;
    if (r.pact == 2) return by != null && by.position().distanceToSqr(r.moon) <= 25 ? 1 : .25f;
    for (long until : r.lit) if (until <= r.level.getGameTime()) return .05f;
    return 1;
  }

  static void tick(ServerTickEvent.Post e) {
    if (RUNS.isEmpty()) return;
    var server = e.getServer();
    for (var r : new ArrayList<>(RUNS)) {
      var p = server.getPlayerList().getPlayer(r.owner);
      if (p == null) {
        end(r, false, null);
        continue;
      }
      if (!p.isAlive() || p.level() != r.level || !r.boss.isAlive() && !r.boss.isRemoved()) continue;
      if (r.boss.isRemoved() || r.level.getGameTime() - r.start > TIME_LIMIT) {
        end(r, false, p);
        continue;
      }
      step(r, p, r.level.getGameTime());
    }
  }

  /** One tick of a running trial. */
  static void step(Run r, ServerPlayer p, long t) {
    var l = r.level;
    double far = p.position().distanceTo(r.center);
    r.away = far > LEAVE ? r.away + 1 : 0;
    if (r.away > 100) {
      end(r, false, p);
      return;
    }
    if (t % 10 == 0) {
      for (int i = 0; i < 40; i++) {
        double a = i * Math.PI / 20;
        l.sendParticles(ParticleTypes.END_ROD, r.center.x + Math.cos(a) * RING, r.center.y + .2, r.center.z + Math.sin(a) * RING, 1, 0, 0, 0, 0);
      }
      if (far > RING) p.sendOverlayMessage(T.tr("§cReturn to the ring"));
      if (r.boss.getTarget() == null) r.boss.setTarget(p);
      if (r.boss.position().distanceTo(r.center) > RING) r.boss.teleportTo(r.center.x, r.center.y, r.center.z);
    }
    float hp = r.boss.getHealth() / r.boss.getMaxHealth();
    int phase = hp > .66f ? 1 : hp > .33f ? 2 : 3;
    if (phase > r.phase) {
      r.phase = phase;
      r.nextAdds = t + 20;
      l.playSound(null, r.boss.blockPosition(), SoundEvents.BEACON_POWER_SELECT, SoundSource.HOSTILE, 2, .5f);
    }
    // marked ground: warned, then struck
    if (r.slam == null && t >= r.nextSlam) {
      r.slam = p.position();
      r.slamDue = t + SLAM_WARN;
      l.playSound(null, BlockPos.containing(r.slam), SoundEvents.AMETHYST_BLOCK_RESONATE, SoundSource.HOSTILE, 1.5f, .6f);
    }
    if (r.slam != null) {
      if (t % 5 == 0) SpellKit.ring(l, SpellKit.tint(0xff3020, 1.6f), r.slam, 3, 20, .1);
      if (t >= r.slamDue) {
        l.sendParticles(ParticleTypes.EXPLOSION, r.slam.x, r.slam.y + .5, r.slam.z, 6, 1.2, .2, 1.2, 0);
        l.playSound(null, BlockPos.containing(r.slam), SoundEvents.GENERIC_EXPLODE.value(), SoundSource.HOSTILE, 1, 1);
        if (p.position().distanceToSqr(r.slam) < 9) hurt(r, p, .2 + .04 * r.rank);
        r.slam = null;
        r.nextSlam = t + SLAM_EVERY - 20 * (r.phase - 1);
      }
    }
    r.adds.removeIf(m -> !m.isAlive());
    if (r.pact == 1) thirst(r, p, t);
    else if (r.pact == 2) moon(r, p, t);
    else vigil(r, p, t);
    if (r.pact != 3 && t >= r.nextAdds && r.adds.size() < 3 && (r.pact == 1 || r.phase > 1)) {
      int n = r.pact == 1 ? 3 - r.adds.size() : 2;
      for (int i = 0; i < n; i++) add(r, p);
      r.nextAdds = t + 300;
    } else if (r.pact == 3 && r.phase == 3 && t >= r.nextAdds && r.adds.size() < 2) {
      add(r, p);
      r.nextAdds = t + 200;
    }
  }

  private static void add(Run r, ServerPlayer p) {
    var m = champion(p, r, ADDS[r.pact], 4 + r.adds.size() * 2);
    if (m == null) return;
    Might.setHealth(m, Math.max(20, Might.dps(Might.stats(p)) * 2));
    m.getPersistentData().putInt("xpHp", 4);
    m.getPersistentData().putBoolean(BROOD, true);
    m.getAttribute(Attributes.ATTACK_DAMAGE).setBaseValue(p.getMaxHealth() * .03);
    r.adds.add(m);
  }

  private static void hurt(Run r, ServerPlayer p, double share) {
    p.invulnerableTime = 0;
    p.hurtServer(r.level, r.level.damageSources().indirectMagic(r.boss, r.boss), (float) (p.getMaxHealth() * share));
  }

  /** The Mirror of Thirst: a slow drain that only biting back repays. */
  private static void thirst(Run r, ServerPlayer p, long t) {
    if (t % 40 != 0) return;
    float drain = p.getMaxHealth() * (.02f + .005f * r.rank);
    if (p.getHealth() > drain + 1) p.setHealth(p.getHealth() - drain);
    r.level.sendParticles(SpellKit.tint(0x8a0018, 1.4f), p.getX(), p.getY() + 1, p.getZ(), 10, .3, .5, .3, 0);
    if (p.distanceToSqr(r.boss) < 25) p.heal(drain * 1.5f);
  }

  /** The Moon Hunt: the beam moves; away from it you bleed and the alpha mends. */
  private static void moon(Run r, ServerPlayer p, long t) {
    if (t >= r.nextMoon) {
      double a = (t / 7 % 12) * Math.PI / 6;
      r.moon = r.center.add(Math.cos(a) * 7, 0, Math.sin(a) * 7);
      r.nextMoon = t + 160;
      r.level.playSound(null, BlockPos.containing(r.moon), SoundEvents.AMETHYST_BLOCK_RESONATE, SoundSource.HOSTILE, 1.5f, 1.4f);
    }
    if (t % 5 == 0) {
      SpellKit.begin();
      SpellKit.ring(r.level, SpellKit.tint(0x9ab8ff, 1.5f), r.moon, 5, 24, .15);
      SpellKit.dust(r.level, ParticleTypes.END_ROD, r.moon.x, r.moon.y + 3, r.moon.z, 6, .3, 2, .3, .01);
    }
    if (t % 20 == 0 && p.position().distanceToSqr(r.moon) > 25) {
      hurt(r, p, .02 + .005 * r.rank);
      r.boss.heal(r.boss.getMaxHealth() * .004f);
    }
  }

  /** The Vigil of Ash: two seconds on a brazier lights it for a while; all four at once break the shield. */
  private static void vigil(Run r, ServerPlayer p, long t) {
    int burning = 0;
    for (int i = 0; i < 4; i++) {
      var at = r.braziers[i];
      if (p.position().distanceToSqr(at) < 4) {
        if (++r.hold[i] == 30) {
          r.lit[i] = t + 500 - 60 * (r.rank - 1);
          r.level.playSound(null, BlockPos.containing(at), SoundEvents.BEACON_POWER_SELECT, SoundSource.HOSTILE, 1.5f, 1.2f);
        }
      } else r.hold[i] = 0;
      boolean on = r.lit[i] > t;
      if (on) burning++;
      if (t % 8 == i * 2) r.level.sendParticles(on ? ParticleTypes.FLAME : ParticleTypes.SMOKE, at.x, at.y + .4, at.z, on ? 12 : 4, .4, .3, .4, .01);
    }
    if (t % 20 == 0) p.sendOverlayMessage(burning == 4 ? T.tr("§eThe ash is bright: strike") : T.tr("§7Braziers %s of 4", burning));
  }

  static void commands(net.neoforged.neoforge.event.RegisterCommandsEvent e) {
    e.getDispatcher().register(net.minecraft.commands.Commands.literal("noctis").then(net.minecraft.commands.Commands.literal("trial")
        .executes(c -> {
          var p = c.getSource().getPlayerOrException();
          say(p, T.tr("§7Trials won: %s of 3", won(p)));
          offer(p);
          return 1;
        })
        .then(net.minecraft.commands.Commands.literal("start").executes(c -> start(c.getSource().getPlayerOrException()) ? 1 : 0))
        .then(net.minecraft.commands.Commands.literal("abandon").executes(c -> {
          var p = c.getSource().getPlayerOrException();
          var r = run(p.getUUID());
          if (r != null) end(r, false, p);
          return 1;
        }))));
  }
}
