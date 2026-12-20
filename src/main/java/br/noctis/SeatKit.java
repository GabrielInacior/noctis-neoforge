package br.noctis;

import br.noctis.Dread.Boss;
import java.util.List;
import net.minecraft.core.BlockPos;
import net.minecraft.core.particles.BlockParticleOption;
import net.minecraft.core.particles.DustParticleOptions;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.effect.MobEffects;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.phys.Vec3;

/**
 * What belongs to one Elder alone (docs/PLAN_NEMESIS_CORE.md, Phase 4). Maren's House has a Court that halves every blow. The three Elders
 * of Gehena do not borrow her kit; each is a different fight and each Court does a different thing:
 *
 * <ul>
 *   <li><b>Baba Rada</b> sleeps under the floor of her own cellar. While she is buried she cannot be touched and she moves under the
 *       boards; she rises, shatters the floor under whoever stands near, and stays up for a time that grows with every member of her Court
 *       who has fallen. Her attack is the cellar's roots, marked on the floor a breath before they split. To rob her you must lift the tile
 *       from her chest in silence; to befriend her you hold the hatch against what comes down it.
 *   <li><b>Mother Naamah</b> writes. Her sentence is a ring of glyphs on the floor, and she cannot be hurt while she reads it; the verb is
 *       the glyph that changes colour, and standing on it when she closes the sentence ends the reading and opens her. Every reader of her
 *       Court adds two glyphs to the ring. To rob her you must answer her sleeping sentence with the right word; to befriend her you read
 *       three sentences with her.
 *   <li><b>Steinar Unpaid</b> holds court. His bench turns away every blow of fewer than six points while any of his Court stands, so the
 *       small coin of a fast weapon is not accepted. His writ chains each foe to him and pulls whoever is within its length into the gavel.
 *       To rob him you leave a forged receipt in the tile's place; to befriend him you bring the saddle for a horse he must never find.
 * </ul>
 */
final class SeatKit {
  private SeatKit() {}

  static final String BURIED = "radaBuried", UNTIL = "radaUntil", SPOT = "radaSpot";
  static final String READING = "noctisReading", VERB = "naamahVerb", DECOY = "naamahDecoy", TEACH = "naamahTeach", TEACH_T = "naamahTeachT";
  static final String LIFT = "radaLift", LIFT_T = "radaLiftT", LIFT_CREAK = "radaCreak";
  static final String VIGIL = "radaVigil", VIGIL_AT = "radaVigilAt", VIGIL_END = "radaVigilEnd";
  /** The smallest blow that Steinar's bench lets through while his Court stands. */
  static final float COIN = 6f;
  /** The ticks of a bury: thirteen seconds. A Rada who has her whole Court up stays out for five; each Court member who is gone adds four and a half. */
  static final int BURY_TICKS = 260, SURFACE_BASE = 100, SURFACE_PER_GONE = 90;
  static final int LIFT_TICKS = 160;
  /** How far, in blocks, Steinar's chain reaches. */
  static final double CHAIN = 14;

  // ------------------------------------------------------------------ the wards

  /** The damage an Elder takes. Maren: half while her Court stands. Rada: none while buried. Naamah: none while she reads. Steinar: none under six while his Court stands. */
  static float ward(Boss b, float damage) {
    var s = Seat.of(b);
    if (s == null) return damage;
    var tag = b.getPersistentData();
    switch (s.slug()) {
      case "maren" -> {
        if (!Seat.warded(b)) return damage;
        if (b.level() instanceof ServerLevel l) l.sendParticles(new DustParticleOptions(0xd0283c, 1.2f), b.getX(), b.getY() + 1.6, b.getZ(), 6, .5, .8, .5, 0);
        return damage * .5f;
      }
      case "rada" -> {
        if (tag.getIntOr(BURIED, 0) == 1) return 0;
      }
      case "naamah" -> {
        if (tag.getIntOr(READING, 0) == 1) {
          if (b.level() instanceof ServerLevel l) l.sendParticles(ParticleTypes.ENCHANT, b.getX(), b.getY() + 2, b.getZ(), 10, .6, .9, .6, .3);
          return 0;
        }
      }
      case "steinar" -> {
        if (Seat.warded(b) && damage < COIN) {
          if (b.level() instanceof ServerLevel l) {
            l.sendParticles(ParticleTypes.CRIT, b.getX(), b.getY() + 1.6, b.getZ(), 6, .4, .7, .4, .15);
            l.playSound(null, b.blockPosition(), SoundEvents.CHAIN_HIT, SoundSource.HOSTILE, 1.2f, .7f);
          }
          return 0;
        }
      }
      default -> {}
    }
    return damage;
  }

  /** How many members of the Court have fallen or never came (up to three). */
  static int gone(Boss b) {
    return Math.clamp(Seat.COURT_MAX - Seat.courtLeft(b), 0, Seat.COURT_MAX);
  }

  static int alarmTicks(Seat.Spec s) {
    return s == Seat.STEINAR ? 2400 : Seat.ALARM_TICKS;
  }

  /** The fight is on (the siege began, or the sleeper woke). */
  static void began(Boss b, ServerLevel l) {
    var s = Seat.of(b);
    WolfKit.began(b);
    HunterKit.began(b);
    if (s == Seat.RADA) {
      b.getPersistentData().putInt(BURIED, 0);
      b.getPersistentData().putInt(UNTIL, b.tickCount + 90);
    }
  }

  /** Called every tick of a fight: Rada's cycle. */
  static void tick(Boss b, ServerLevel l, List<ServerPlayer> foes) {
    var s = Seat.of(b);
    if (s == Seat.RADA) rada(b, l, foes);
  }

  /** The attacks Rada may begin: from under the floor she has only the roots. */
  static int[] pool(Boss b, int[] pool) {
    if (Seat.of(b) == Seat.RADA && b.getPersistentData().getIntOr(BURIED, 0) == 1) return new int[] {Dread.ROOTS};
    return pool;
  }

  // ------------------------------------------------------------------ Baba Rada: the floor

  private static void rada(Boss b, ServerLevel l, List<ServerPlayer> foes) {
    var tag = b.getPersistentData();
    boolean buried = tag.getIntOr(BURIED, 0) == 1;
    int now = b.tickCount, until = tag.getIntOr(UNTIL, 0);
    if (until == 0) {
      tag.putInt(UNTIL, now + 90);
      return;
    }
    if (buried) {
      b.getNavigation().stop();
      if (now % 3 == 0) l.sendParticles(new BlockParticleOption(ParticleTypes.BLOCK, Blocks.COARSE_DIRT.defaultBlockState()), b.getX(), b.getY() + .2, b.getZ(), 6, .5, .1, .5, .05);
      // thirty ticks before she rises the floor cracks where she will stand
      if (now == until - 30) {
        var at = riseSpot(b, l, foes);
        tag.putLong(SPOT, at.asLong());
        var v = Vec3.atBottomCenterOf(at);
        b.prop(l, v, Fx.Shape.SIGIL, 36, 1.6f);
        l.playSound(null, at, SoundEvents.ROOTED_DIRT_BREAK, SoundSource.HOSTILE, 2, .5f);
      }
      if (now > until - 30 && now < until && now % 3 == 0) {
        var at = BlockPos.of(tag.getLongOr(SPOT, b.blockPosition().asLong()));
        l.sendParticles(new BlockParticleOption(ParticleTypes.BLOCK, Blocks.COARSE_DIRT.defaultBlockState()), at.getX() + .5, at.getY() + .3, at.getZ() + .5, 12, 1, .1, 1, .1);
      }
      if (now >= until) surface(b, l, foes);
    } else if (now >= until && b.attack == 0) {
      bury(b, l);
    }
  }

  private static BlockPos riseSpot(Boss b, ServerLevel l, List<ServerPlayer> foes) {
    var target = b.getTarget();
    var near = target != null ? target.position() : b.position();
    for (int i = 0; i < 12; i++) {
      double a = b.getRandom().nextDouble() * Math.PI * 2, r = 3 + b.getRandom().nextDouble() * 2.5;
      var v = b.ground(l, near.x + Math.cos(a) * r, near.z + Math.sin(a) * r, near.y + 1);
      var at = BlockPos.containing(v);
      if (l.getBlockState(at.below()).blocksMotion() && l.getBlockState(at).isAir()) return at;
    }
    return b.blockPosition();
  }

  private static void bury(Boss b, ServerLevel l) {
    var tag = b.getPersistentData();
    tag.putInt(BURIED, 1);
    int ticks = b.phase() == 3 ? BURY_TICKS - 60 : BURY_TICKS;
    tag.putInt(UNTIL, b.tickCount + ticks);
    b.setInvulnerable(true);
    b.setInvisible(true);
    b.getNavigation().stop();
    l.sendParticles(new BlockParticleOption(ParticleTypes.BLOCK, Blocks.COARSE_DIRT.defaultBlockState()), b.getX(), b.getY() + .4, b.getZ(), 60, .8, .3, .8, .12);
    l.playSound(null, b.blockPosition(), SoundEvents.ROOTED_DIRT_BREAK, SoundSource.HOSTILE, 2.5f, .6f);
    // she goes under where she stands and moves out of reach: she is a rumour of roots until she rises
    var target = b.getTarget();
    if (target != null) {
      double a = b.getRandom().nextDouble() * Math.PI * 2;
      var v = b.ground(l, target.getX() + Math.cos(a) * 10, target.getZ() + Math.sin(a) * 10, target.getY());
      b.teleportTo(v.x, v.y, v.z);
    }
  }

  private static void surface(Boss b, ServerLevel l, List<ServerPlayer> foes) {
    var tag = b.getPersistentData();
    var at = BlockPos.of(tag.getLongOr(SPOT, b.blockPosition().asLong()));
    b.teleportTo(at.getX() + .5, at.getY(), at.getZ() + .5);
    tag.putInt(BURIED, 0);
    int up = SURFACE_BASE + SURFACE_PER_GONE * gone(b);
    tag.putInt(UNTIL, b.tickCount + up);
    b.setInvisible(false);
    if (!Seat.waiting(b)) b.setInvulnerable(false);
    var c = b.position();
    b.prop(l, c, Fx.Shape.RING, 14, 4f);
    for (int i = 0; i < 5; i++) {
      double a = i * Math.PI * 2 / 5;
      b.prop(l, b.ground(l, c.x + Math.cos(a) * 2.2, c.z + Math.sin(a) * 2.2, c.y), Fx.Shape.TENDRIL, 22, 1.1f);
    }
    l.sendParticles(new BlockParticleOption(ParticleTypes.BLOCK, Blocks.COARSE_DIRT.defaultBlockState()), c.x, c.y + .3, c.z, 80, 1.2, .5, 1.2, .2);
    l.playSound(null, at, SoundEvents.ROOTED_DIRT_BREAK, SoundSource.HOSTILE, 3, .5f);
    for (var p : foes) if (Boss.near(p, c, 3.2) && b.strike(l, p, 9)) {
      p.push(0, .7, 0);
      p.hurtMarked = true;
    }
  }

  // ------------------------------------------------------------------ the signature attacks

  /** Fixes the cells of an attack. Roots: a cell under each foe and a few more. Sentence: the ring of glyphs. Writ: the boss's own spot. */
  static void plan(Boss b, ServerLevel l, List<ServerPlayer> foes, Vec3 focus) {
    var rng = b.getRandom();
    switch (b.attack) {
      case Dread.ROOTS -> {
        for (var p : foes) {
          var lead = p.getDeltaMovement().scale(12);
          b.marks.add(b.ground(l, p.getX() + lead.x, p.getZ() + lead.z, p.getY()));
        }
        for (int i = 0; i < 2 + b.phase() * 2; i++) {
          double a = rng.nextDouble() * Math.PI * 2, r = 1.5 + rng.nextDouble() * 5;
          b.marks.add(b.ground(l, focus.x + Math.cos(a) * r, focus.z + Math.sin(a) * r, focus.y));
        }
      }
      case Dread.SENTENCE -> glyphs(b, l, Math.min(10, 4 + 2 * Seat.courtLeft(b)));
      case Dread.WRIT -> b.marks.add(b.position());
      default -> {}
    }
  }

  /** Baba Rada, ROOTS: the boards split where the sigils are. */
  static void roots(Boss b, ServerLevel l, List<ServerPlayer> foes) {
    int c = b.clock;
    if (c == 1) for (var m : b.marks) b.prop(l, m, Fx.Shape.SIGIL, 44, 1.1f);
    if (c < 40 && c % 4 == 0)
      for (var m : b.marks) {
        b.ring(l, m, 1.6, 0x6b8a3a, 12);
        l.sendParticles(new BlockParticleOption(ParticleTypes.BLOCK, Blocks.COARSE_DIRT.defaultBlockState()), m.x, m.y + .2, m.z, 2, .6, .05, .6, .02);
      }
    if (c == 40) {
      for (var m : b.marks) {
        b.prop(l, m, Fx.Shape.TENDRIL, 26, 1.4f);
        l.sendParticles(new BlockParticleOption(ParticleTypes.BLOCK, Blocks.COARSE_DIRT.defaultBlockState()), m.x, m.y + .5, m.z, 30, .6, .6, .6, .15);
      }
      l.playSound(null, b.blockPosition(), SoundEvents.ROOTED_DIRT_BREAK, SoundSource.HOSTILE, 3, .4f);
      for (var p : foes)
        for (var m : b.marks)
          if (Boss.near(p, m, 1.7) && b.strike(l, p, 8)) {
            p.addEffect(new MobEffectInstance(MobEffects.SLOWNESS, 60, 2));
            p.push(0, .45, 0);
            p.hurtMarked = true;
            break;
          }
    }
  }

  // ------------------------------------------------------------------ Mother Naamah: the sentence

  /** The ring of glyph cells (marks 1 to n; mark 0 is the centre) and the two cells that matter: the decoy that shows first and the verb. */
  private static void glyphs(Boss b, ServerLevel l, int n) {
    var centre = b.position();
    b.marks.add(b.ground(l, centre.x, centre.z, centre.y));
    double base = b.getRandom().nextDouble() * Math.PI * 2;
    for (int i = 0; i < n; i++) {
      double a = base + i * Math.PI * 2 / n;
      b.marks.add(b.ground(l, centre.x + Math.cos(a) * 8, centre.z + Math.sin(a) * 8, centre.y));
    }
    int verb = 1 + b.getRandom().nextInt(n), decoy = 1 + (verb - 1 + 1 + b.getRandom().nextInt(n - 1)) % n;
    b.getPersistentData().putInt(VERB, verb);
    b.getPersistentData().putInt(DECOY, decoy);
  }

  /**
   * Naamah, SENTENCE (150 ticks, 90 for the lesson): the glyphs are written one after another; one glows gold at first and then another
   * takes the gold, and that is the verb. At tick 100 every glyph but the verb burns, and anyone who is within the ring and not standing
   * on the verb is struck. While she reads she cannot be hurt; the sentence ends in a window: wider when somebody answered it.
   */
  static void sentence(Boss b, ServerLevel l, List<ServerPlayer> foes) {
    var tag = b.getPersistentData();
    int c = b.clock, n = b.marks.size() - 1;
    if (n < 2) return;
    int verb = tag.getIntOr(VERB, 1), decoy = tag.getIntOr(DECOY, 1);
    if (c == 1) {
      tag.putInt(READING, 1);
      for (int i = 1; i <= n; i++) b.prop(l, b.marks.get(i), Fx.Shape.SIGIL, 110, 1.15f);
    }
    glyphTell(b, l, n, verb, decoy, c, true);
    if (c == 100) {
      for (int i = 1; i <= n; i++)
        if (i != verb) {
          b.prop(l, b.marks.get(i), Fx.Shape.PILLAR, 14, 1.3f);
          l.sendParticles(ParticleTypes.ENCHANT, b.marks.get(i).x, b.marks.get(i).y + .6, b.marks.get(i).z, 40, 1, .8, 1, .6);
        }
      l.playSound(null, b.blockPosition(), SoundEvents.AMETHYST_BLOCK_RESONATE, SoundSource.HOSTILE, 3, .5f);
      boolean answered = false, any = false;
      var mid = b.marks.getFirst();
      for (var p : foes) {
        if (p.distanceToSqr(mid.x, p.getY(), mid.z) > 13 * 13) continue;
        any = true;
        if (Boss.near(p, b.marks.get(verb), 2.3)) {
          answered = true;
          continue;
        }
        b.strike(l, p, 13);
        p.push(0, .5, 0);
        p.hurtMarked = true;
      }
      tag.putInt(READING, 0);
      // she is open for the rest of the sentence, and for longer when somebody read it right
      b.rest = answered ? -40 : 0;
      if (answered) {
        l.playSound(null, b.blockPosition(), SoundEvents.AMETHYST_BLOCK_CHIME, SoundSource.HOSTILE, 3, 1.4f);
        for (var p : foes) p.sendOverlayMessage(T.tr("§dThe verb is answered. She is open."));
      } else if (any) b.rest = 0;
    }
  }

  /** The tell of a sentence: the decoy glows gold from tick 20 to 60, the verb from 60 to 100. Particle columns, so that it can be read from the ring. */
  private static void glyphTell(Boss b, ServerLevel l, int n, int verb, int decoy, int clock, boolean live) {
    if (clock % 4 != 0 || clock > 100) return;
    for (int i = 1; i <= n; i++) {
      var m = b.marks.get(i);
      boolean gold = clock >= 20 && clock < 60 ? i == decoy : clock >= 60 && i == verb;
      var dust = new DustParticleOptions(gold ? 0xffe27a : 0x8e5cff, gold ? 1.5f : 1f);
      for (int k = 0; k < 8; k++) {
        double a = k * Math.PI / 4 + clock * .05;
        l.sendParticles(dust, m.x + Math.cos(a) * 1.3, m.y + .15 + (gold ? .6 * (k % 3) : 0), m.z + Math.sin(a) * 1.3, 1, 0, 0, 0, 0);
      }
      if (gold) l.sendParticles(ParticleTypes.END_ROD, m.x, m.y + 1.2, m.z, 1, .2, .6, .2, 0);
    }
  }

  // ------------------------------------------------------------------ Steinar Unpaid: the writ

  /**
   * Steinar, WRIT (90 ticks): a chain of the court is run from him to each foe and held taut for a second. At tick 40 anyone inside its
   * length is hauled to his feet and the gavel falls; anyone beyond it feels it go slack. If nobody was in reach he is staggered.
   */
  static void writ(Boss b, ServerLevel l, List<ServerPlayer> foes) {
    int c = b.clock;
    var from = b.position().add(0, b.getBbHeight() * .6, 0);
    if (c == 1) b.prop(l, b.position(), Fx.Shape.SIGIL, 50, 2.2f);
    if (c < 40) {
      b.getNavigation().stop();
      if (c % 2 == 0) {
        b.ring(l, b.position(), CHAIN, 0x8a96a8, 40);
        for (var p : foes) b.line(l, from, p.position().add(0, 1, 0), p.distanceToSqr(b) <= CHAIN * CHAIN ? 0xd8dde8 : 0x555a66, 14);
      }
    }
    if (c == 40) {
      int hauled = 0;
      for (var p : foes) {
        if (p.distanceToSqr(b) > CHAIN * CHAIN) {
          l.sendParticles(ParticleTypes.CRIT, p.getX(), p.getY() + 1, p.getZ(), 12, .4, .5, .4, .2);
          continue;
        }
        hauled++;
        var pull = b.position().subtract(p.position());
        p.push(pull.x * .16, .45, pull.z * .16);
        p.hurtMarked = true;
        b.line(l, from, p.position().add(0, 1, 0), 0xffffff, 20);
      }
      l.playSound(null, b.blockPosition(), SoundEvents.CHAIN_PLACE, SoundSource.HOSTILE, 3, .5f);
      b.getPersistentData().putInt("steinarHauled", hauled);
    }
    if (c == 56) {
      b.prop(l, b.position(), Fx.Shape.RING, 14, 4.5f);
      b.prop(l, b.position(), Fx.Shape.CLAW, 12, 1.4f);
      l.playSound(null, b.blockPosition(), SoundEvents.ANVIL_LAND, SoundSource.HOSTILE, 3, .6f);
      for (var p : foes) if (Boss.near(p, b.position(), 4) && b.strike(l, p, 12)) {
        var away = p.position().subtract(b.position()).normalize();
        p.push(away.x * 1.1, .5, away.z * 1.1);
        p.hurtMarked = true;
      }
      if (b.getPersistentData().getIntOr("steinarHauled", 0) == 0 && !foes.isEmpty()) {
        b.rest = -60;
        for (var p : foes) p.sendOverlayMessage(T.tr("§6The chain goes slack. He has to be unwound."));
      }
    }
  }

  // ------------------------------------------------------------------ the quiet lift (Rada's heist)

  /** Rada's Tessera cannot be taken with a word: the player must crouch over her and lift it in silence. Returns whether this Elder handles the heist herself. */
  static boolean lifting(Boss b, ServerPlayer p) {
    if (Seat.of(b) != Seat.RADA) return false;
    var tag = b.getPersistentData();
    tag.putString(LIFT, p.getUUID().toString());
    tag.putInt(LIFT_T, 0);
    tag.putInt(LIFT_CREAK, 0);
    Noctis.say(p, T.tr("§7Crouch over her and hold still. Every board you wake is a breath she takes."));
    return true;
  }

  /** The lift, tick by tick: crouched and still inside four blocks fills it; standing, running or jumping makes a board creak, and the fifth wakes her. */
  static void liftTick(Boss b, ServerLevel l) {
    var tag = b.getPersistentData();
    var id = tag.getStringOr(LIFT, "");
    if (id.isEmpty() || !Seat.asleep(b) || tag.getIntOr(Seat.ALARM, 0) != 0) return;
    ServerPlayer p = null;
    for (var q : l.players()) if (q.getUUID().toString().equals(id)) p = q;
    if (p == null || !p.isAlive() || p.distanceToSqr(b) > 36) {
      tag.remove(LIFT);
      return;
    }
    if (p.distanceToSqr(b) > 16) return;
    var v = p.getDeltaMovement();
    boolean quiet = p.isShiftKeyDown() && v.horizontalDistanceSqr() < .0016 && p.onGround();
    int t = tag.getIntOr(LIFT_T, 0);
    if (quiet) {
      t++;
      tag.putInt(LIFT_T, t);
      if (t % 10 == 0) p.sendOverlayMessage(T.tr("§7Lifting the Tessera • %s%%", Math.min(100, t * 100 / LIFT_TICKS)));
    } else if (p.tickCount % 5 == 0) {
      int creak = tag.getIntOr(LIFT_CREAK, 0) + 1;
      tag.putInt(LIFT_CREAK, creak);
      l.playSound(null, p.blockPosition(), SoundEvents.WOODEN_TRAPDOOR_OPEN, SoundSource.HOSTILE, 1.4f, .5f + creak * .1f);
      p.sendOverlayMessage(T.tr("§cA board creaks (%s of 5). Crouch and keep still.", creak));
      if (creak >= 5) {
        tag.remove(LIFT);
        Seat.rouse(b, p);
        return;
      }
    }
    if (t >= LIFT_TICKS) {
      tag.remove(LIFT);
      Seat.steal(p, b);
    }
  }

  // ------------------------------------------------------------------ the deeds of the second bond

  /** Rada's bond: hold the hatch. Three waves come down it, and the Elder watches from the hearthstone. */
  static void startVigil(ServerPlayer p, Boss b) {
    var tag = b.getPersistentData();
    tag.putInt(VIGIL, 1);
    tag.putInt(VIGIL_AT, b.tickCount + 40);
    tag.putInt(VIGIL_END, b.tickCount + 20 * 60 * 5);
    tag.putString("radaVigilBy", p.getUUID().toString());
    Noctis.say(p, T.tr("§6The hatch above begins to rattle. Hold it. Baba Rada does not rise from her seat."));
  }

  /** Naamah's bond: read three sentences with her. Each is the same ring she fights with, drawn without a blow in it. */
  static void startReading(ServerPlayer p, Boss b) {
    var tag = b.getPersistentData();
    tag.putInt(TEACH, 3);
    tag.putInt(TEACH_T, 0);
    tag.putString("naamahTeachBy", p.getUUID().toString());
    Noctis.say(p, T.tr("§dMother Naamah draws the first ring on the floor. Find the glyph that changes, and stand on it when she says."));
  }

  /** What a waiting Elder does while nobody is speaking to her: the vigil or the lesson. */
  static void waitingTick(Boss b, ServerLevel l) {
    var tag = b.getPersistentData();
    if (tag.getIntOr(VIGIL, 0) == 1) vigil(b, l);
    if (tag.getIntOr(TEACH, 0) > 0) lesson(b, l);
  }

  private static ServerPlayer by(ServerLevel l, String key, Boss b) {
    var id = b.getPersistentData().getStringOr(key, "");
    for (var q : l.players()) if (q.getUUID().toString().equals(id)) return q;
    return null;
  }

  private static void vigil(Boss b, ServerLevel l) {
    var tag = b.getPersistentData();
    var p = by(l, "radaVigilBy", b);
    int now = b.tickCount;
    if (p == null || !p.isAlive() || p.distanceToSqr(b) > 40 * 40 || now > tag.getIntOr(VIGIL_END, 0)) {
      tag.putInt(VIGIL, 0);
      sweep(b, l);
      if (p != null) Noctis.say(p, T.tr("§7The hatch falls silent. The vigil is over, unfinished. Ask her again."));
      return;
    }
    int wave = tag.getIntOr("radaWave", 0);
    long alive = l.getEntitiesOfClass(Mob.class, b.getBoundingBox().inflate(48), m -> m.isAlive() && m.getPersistentData().getIntOr("noctisVigil", 0) == 1).size();
    if (alive > 0 || now < tag.getIntOr(VIGIL_AT, 0)) return;
    if (wave >= 3) {
      tag.putInt(VIGIL, 0);
      tag.putInt("radaWave", 0);
      Seat.bond(p, "bond:strigoi:2");
      Noctis.say(p, T.tr("§6The hatch is quiet. Baba Rada sets down her cup. \"You may speak to me now. I kept count.\""));
      return;
    }
    tag.putInt("radaWave", wave + 1);
    tag.putInt(VIGIL_AT, now + 60);
    int n = 4 + 2 * wave;
    for (int i = 0; i < n; i++) {
      double a = i * Math.PI * 2 / n;
      var at = Seat.spot(l, BlockPos.containing(b.getX() + Math.cos(a) * 9, b.getY(), b.getZ() + Math.sin(a) * 9), 0);
      var z = (wave == 2 && i % 3 == 0 ? EntityType.STRAY : EntityType.HUSK).spawn(l, at, net.minecraft.world.entity.EntitySpawnReason.EVENT);
      if (z == null) continue;
      z.getPersistentData().putInt("noctisVigil", 1);
      z.setCustomName(T.tr("§2What Comes For Them"));
      z.setPersistenceRequired();
      var hp = z.getAttribute(Attributes.MAX_HEALTH);
      if (hp != null) hp.setBaseValue(36 + 10 * wave);
      z.setHealth(z.getMaxHealth());
      z.setTarget(p);
      l.sendParticles(ParticleTypes.SOUL, z.getX(), z.getY() + 1, z.getZ(), 8, .3, .5, .3, .02);
    }
    Noctis.say(p, T.tr("§6Wave %s of 3. Keep what is behind you alive.", wave + 1));
  }

  private static void sweep(Boss b, ServerLevel l) {
    for (var m : l.getEntitiesOfClass(Mob.class, b.getBoundingBox().inflate(64), m -> m.getPersistentData().getIntOr("noctisVigil", 0) == 1)) m.discard();
  }

  /** One lesson tick: the ring is drawn for three seconds, the gold moves once, and at five seconds she closes the sentence. */
  private static void lesson(Boss b, ServerLevel l) {
    var tag = b.getPersistentData();
    var p = by(l, "naamahTeachBy", b);
    if (p == null || !p.isAlive() || p.distanceToSqr(b) > 24 * 24) {
      tag.putInt(TEACH, 0);
      b.marks.clear();
      return;
    }
    int t = tag.getIntOr(TEACH_T, 0);
    if (t == 0) {
      b.marks.clear();
      glyphs(b, l, 5);
      for (int i = 1; i < b.marks.size(); i++) b.prop(l, b.marks.get(i), Fx.Shape.SIGIL, 110, 1.15f);
    }
    tag.putInt(TEACH_T, t + 1);
    int verb = tag.getIntOr(VERB, 1), decoy = tag.getIntOr(DECOY, 1);
    glyphTell(b, l, b.marks.size() - 1, verb, decoy, t, false);
    if (t == 100) {
      boolean right = Boss.near(p, b.marks.get(verb), 2.3);
      int left = tag.getIntOr(TEACH, 0) - (right ? 1 : 0);
      tag.putInt(TEACH, left);
      tag.putInt(TEACH_T, 0);
      b.marks.clear();
      l.playSound(null, b.blockPosition(), right ? SoundEvents.AMETHYST_BLOCK_CHIME : SoundEvents.AMETHYST_BLOCK_RESONATE, SoundSource.HOSTILE, 2, right ? 1.4f : .5f);
      if (left <= 0) {
        Seat.bond(p, "bond:lilin:2");
        Noctis.say(p, T.tr("§dThree sentences read. \"You read slowly,\" says Mother Naamah. \"Slowly is how it is done.\""));
      } else
        Noctis.say(p, right ? T.tr("§dRight. %s more to read.", left) : T.tr("§7The wrong glyph. She draws the ring again. %s more to read.", left));
    }
  }
}
