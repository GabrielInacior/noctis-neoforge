package br.noctis;

import br.noctis.Dread.Boss;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.UUID;
import java.util.WeakHashMap;
import net.minecraft.core.particles.DustParticleOptions;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.tags.DamageTypeTags;
import net.minecraft.world.damagesource.DamageSource;
import net.minecraft.world.damagesource.DamageTypes;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.effect.MobEffects;
import net.minecraft.world.entity.EntitySpawnReason;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.EquipmentSlot;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.level.ClipContext;
import net.minecraft.world.phys.HitResult;
import net.minecraft.world.phys.Vec3;

/**
 * What belongs to the four Elders of the hunters alone (docs/PLAN_NEMESIS_CORE.md, Phase 6), as {@link SeatKit} and {@link WolfKit} hold what
 * is the vampires' and the wolves'. A ward and an attack for each, none a variation on another:
 *
 * <ul>
 *   <li><b>Grandmaster Aldric</b> reads twice. The first blow that reaches him after a pause is <i>read</i>: turned away with a golden tick,
 *       nothing lands. Any blow that follows within four seconds of the last lands, and keeps the window open. Poking at him and stepping
 *       back never hurts him; staying on him does. (His attacks are the Consecration, the volley, the lances and the ring, as in the field.)
 *   <li><b>Magister Quell</b> adapts. The kind of blow that last hurt him (blade, arrow, flame, blast or art) is understood for five seconds
 *       and does a fifth of what it did; any other kind lands half again as hard and is the next to be understood. The rune ring about him
 *       burns in the colour of what he has learned. The fight rewards the one who changes hands. His Orrery sweeps three rings of runes
 *       around him, each with a gap that turns; the gaps are the only place on a ring that is safe.
 *   <li><b>Marshal Dorcas Reed</b> has one shot. While her rifle is loaded only what is shot at her hurts her (arrows, bullets, thrown things);
 *       a blade in her face is a draught. After every shot she works the lever, for two seconds less for every Spotter of her Court who still
 *       stands, and while she reloads she can be hurt by anything. Her Dead Eye locks on one of you and fires along a line: break the line
 *       of sight with a block and it does nothing.
 *   <li><b>Mister Lamb</b> hears everything. A blow struck while sprinting, or in the air, is loud, and a loud blow is turned away: he heard it
 *       coming. While his Lookouts stand a flurry (two blows within eight ticks) is loud as well. Quiet blows land. His Whistle puts a ring
 *       behind one of you, and he is out of it with both knives a breath later.
 * </ul>
 *
 * Dorcas and Lamb have no clan on the Nemesis chart (the Gunwardens and the Nightblades are lodges): their Court is raised on the spot and
 * their betrayal is a lull, a gift that puts the Elder to sleep, as for Oona and Hesper.
 */
final class HunterKit {
  private HunterKit() {}

  /** Aldric: how long a read stays open once a blow has landed, in ticks. */
  static final int READ_WINDOW = 80;
  /** Quell: how long a kind of blow stays understood, and the share of it that still lands. */
  static final int ADAPT_TICKS = 100;
  static final float LEAK = .2f, SURPRISE = 1.5f;
  /** Dorcas: the reload with no Court, and what each Spotter of the Court takes off it. */
  static final int RELOAD = 120, RELOAD_PER_SPOTTER = 20;
  /** Lamb: two blows closer than this, while his Lookouts stand, are a flurry and are loud. */
  static final int FLURRY = 8;

  static final String ADAPTED = "quellKind", ADAPTED_AT = "quellAt", RELOAD_AT = "dorcasReload", LAST_ATTACK = "dorcasLast", LOCK = "dorcasLock", NOTE = "hunterNote";
  static final String[] KINDS = {"", "blade", "arrow", "flame", "blast", "art"};
  static final int MELEE = 1, SHOT = 2, FIRE = 3, BLAST = 4, ART = 5;
  static final int[] HUES = {0, 0xe8e8f0, 0x6fd06f, 0xff7a2a, 0xd04040, 0xa070ff};

  /** Aldric's reads: the last tick at which each attacker's blow was read or landed. Kept off the entity, as it is only the fight's memory. */
  private static final Map<Boss, Map<UUID, Integer>> READS = new WeakHashMap<>();
  /** Lamb's flurry: the last tick of each attacker's last blow. */
  private static final Map<Boss, Map<UUID, Integer>> BLOWS = new WeakHashMap<>();

  // ------------------------------------------------------------------ the wards

  /** The damage a hunter Elder takes. Others are left to the other kits. */
  static float ward(Boss b, DamageSource source, float damage) {
    var s = Seat.of(b);
    if (s == null || s.pact() != 3 || !Seat.is(b) || !(b.level() instanceof ServerLevel l)) return damage;
    var from = source.getEntity();
    switch (s.slug()) {
      case "aldric" -> {
        if (from instanceof LivingEntity who && !source.is(DamageTypes.GENERIC_KILL)) {
          var reads = READS.computeIfAbsent(b, k -> new HashMap<>());
          int now = b.tickCount;
          Integer last = reads.get(who.getUUID());
          reads.put(who.getUUID(), now);
          if (last == null || now - last > READ_WINDOW) {
            l.sendParticles(new DustParticleOptions(0xffd84a, 1.2f), b.getX(), b.getY() + 1.7, b.getZ(), 10, .45, .6, .45, 0);
            l.sendParticles(ParticleTypes.ENCHANT, b.getX(), b.getY() + 1.9, b.getZ(), 12, .5, .5, .5, .3);
            l.playSound(null, b.blockPosition(), SoundEvents.BOOK_PAGE_TURN, SoundSource.HOSTILE, 1.4f, .8f);
            note(b, who, T.tr("§6He reads it once. The second blow is the one that counts: stay on him."));
            return 0;
          }
        }
      }
      case "quell" -> {
        int kind = kindOf(source);
        var tag = b.getPersistentData();
        int now = b.tickCount;
        boolean known = tag.getIntOr(ADAPTED, 0) == kind && now - tag.getIntOr(ADAPTED_AT, -9999) < ADAPT_TICKS;
        tag.putInt(ADAPTED, kind);
        if (known) {
          tag.putInt(ADAPTED_AT, now);
          l.sendParticles(new DustParticleOptions(HUES[kind], 1.2f), b.getX(), b.getY() + 1.6, b.getZ(), 10, .5, .7, .5, 0);
          l.playSound(null, b.blockPosition(), SoundEvents.AMETHYST_BLOCK_RESONATE, SoundSource.HOSTILE, 1.1f, 1.6f);
          note(b, from, known(kind));
          return damage * LEAK;
        }
        tag.putInt(ADAPTED_AT, now);
        l.sendParticles(new DustParticleOptions(HUES[kind], 1.4f), b.getX(), b.getY() + 1.6, b.getZ(), 14, .5, .7, .5, 0);
        return damage * SURPRISE;
      }
      case "dorcas" -> {
        if (reloading(b)) return damage;
        if (source.is(DamageTypeTags.IS_PROJECTILE)) {
          l.sendParticles(ParticleTypes.CRIT, b.getX(), b.getY() + 1.5, b.getZ(), 8, .4, .6, .4, .1);
          return damage;
        }
        l.sendParticles(ParticleTypes.CLOUD, b.getX(), b.getY() + 1.4, b.getZ(), 6, .4, .5, .4, .02);
        l.playSound(null, b.blockPosition(), SoundEvents.ARMOR_EQUIP_LEATHER.value(), SoundSource.HOSTILE, 1.2f, .6f);
        note(b, from, T.tr("§6A blade in her face is a draught. Shoot her, or wait for the lever."));
        return damage * .1f;
      }
      case "lamb" -> {
        if (from instanceof LivingEntity who && !source.is(DamageTypes.GENERIC_KILL)) {
          int now = b.tickCount;
          var blows = BLOWS.computeIfAbsent(b, k -> new HashMap<>());
          Integer last = blows.put(who.getUUID(), now);
          boolean flurry = last != null && now - last < FLURRY && Seat.courtLeft(b) > 0;
          if (loud(who) || flurry) {
            l.sendParticles(ParticleTypes.SMOKE, b.getX(), b.getY() + 1.4, b.getZ(), 10, .4, .6, .4, .03);
            l.playSound(null, b.blockPosition(), SoundEvents.NOTE_BLOCK_SNARE.value(), SoundSource.HOSTILE, 1.2f, 1.8f);
            note(b, who, flurry && !loud(who) ? T.tr("§7His Lookouts count your blows. Not so fast.") : T.tr("§7Too loud. He heard it coming. Walk, do not run, and keep your feet on the ground."));
            return 0;
          }
        }
      }
      default -> {}
    }
    return damage;
  }

  /** A blow from a living thing that is not quiet: sprinting, or in the air. */
  static boolean loud(LivingEntity who) {
    return who.isSprinting() || !who.onGround() && !who.isInWater() && !who.onClimbable();
  }

  /** What kind of blow Quell learns it as. */
  static int kindOf(DamageSource source) {
    if (source.is(DamageTypeTags.IS_FIRE)) return FIRE;
    if (source.is(DamageTypeTags.IS_EXPLOSION)) return BLAST;
    if (source.is(DamageTypeTags.IS_PROJECTILE)) return SHOT;
    if (source.getDirectEntity() != null && source.getDirectEntity() == source.getEntity()) return MELEE;
    return ART;
  }

  private static net.minecraft.network.chat.Component known(int kind) {
    return switch (kind) {
      case MELEE -> T.tr("§3He knows the blade. Try another name.");
      case SHOT -> T.tr("§3He knows the arrow. Try another name.");
      case FIRE -> T.tr("§3He knows the flame. Try another name.");
      case BLAST -> T.tr("§3He knows the blast. Try another name.");
      default -> T.tr("§3He knows the art. Try another name.");
    };
  }

  /** A line to whoever struck, at most once in two seconds so that a flurry does not bury the screen. */
  private static void note(Boss b, net.minecraft.world.entity.Entity to, net.minecraft.network.chat.Component line) {
    var tag = b.getPersistentData();
    if (b.tickCount - tag.getIntOr(NOTE, -999) < 40 || !(to instanceof ServerPlayer p)) return;
    tag.putInt(NOTE, b.tickCount);
    p.sendOverlayMessage(line);
  }

  static boolean reloading(Boss b) {
    return b.tickCount < b.getPersistentData().getIntOr(RELOAD_AT, 0);
  }

  /** Quell: what he has learned right now (0 when nothing). */
  static int adapted(Boss b) {
    var tag = b.getPersistentData();
    return b.tickCount - tag.getIntOr(ADAPTED_AT, -9999) < ADAPT_TICKS ? tag.getIntOr(ADAPTED, 0) : 0;
  }

  // ------------------------------------------------------------------ upkeep

  /** The fight is on: the memories are empty, and the rifle is loaded. */
  static void began(Boss b) {
    READS.remove(b);
    BLOWS.remove(b);
    var tag = b.getPersistentData();
    tag.putInt(ADAPTED, 0);
    tag.putInt(ADAPTED_AT, -9999);
    tag.putInt(RELOAD_AT, 0);
    tag.putInt(LAST_ATTACK, 0);
  }

  /** Called every tick of a fight. */
  static void tick(Boss b, ServerLevel l, List<ServerPlayer> foes) {
    var s = Seat.of(b);
    if (s == null || s.pact() != 3 || !Seat.is(b) || Seat.waiting(b)) return;
    var tag = b.getPersistentData();
    switch (s.slug()) {
      case "quell" -> {
        int kind = adapted(b);
        if (b.tickCount % 4 == 0 && kind != 0) {
          var dust = new DustParticleOptions(HUES[kind], 1.1f);
          for (int i = 0; i < 14; i++) {
            double a = i * Math.PI / 7 + b.tickCount * .09;
            l.sendParticles(dust, b.getX() + Math.cos(a) * 1.9, b.getY() + .9 + .5 * Math.sin(b.tickCount * .1 + i), b.getZ() + Math.sin(a) * 1.9, 1, 0, 0, 0, 0);
          }
        }
      }
      case "dorcas" -> {
        // a shot has just been fired when an attack of hers ends: the lever is worked
        if (b.attack == Dread.DEAD_EYE || b.attack == Dread.VOLLEY) tag.putInt(LAST_ATTACK, b.attack);
        else if (b.attack == 0 && tag.getIntOr(LAST_ATTACK, 0) != 0) {
          tag.putInt(LAST_ATTACK, 0);
          int ticks = Math.max(40, RELOAD - RELOAD_PER_SPOTTER * Seat.courtLeft(b));
          tag.putInt(RELOAD_AT, b.tickCount + ticks);
          for (var p : foes) p.sendOverlayMessage(T.tr("§6Dorcas is working the lever. Now is the time to hurt her."));
          l.playSound(null, b.blockPosition(), SoundEvents.CROSSBOW_LOADING_START.value(), SoundSource.HOSTILE, 1.6f, .7f);
        }
        if (b.tickCount % 5 == 0) {
          if (reloading(b)) l.sendParticles(ParticleTypes.SMOKE, b.getX(), b.getY() + 1.2, b.getZ(), 3, .3, .4, .3, .01);
          else l.sendParticles(new DustParticleOptions(0xffd84a, .8f), b.getX() + .3, b.getY() + 1.3, b.getZ(), 1, .15, .15, .15, 0);
        }
      }
      case "lamb" -> {
        if (b.isInvisible() && b.attack != Dread.WHISTLE) b.setInvisible(false);
      }
      default -> {}
    }
  }

  // ------------------------------------------------------------------ the Court of a lodge

  /** Raises the Court of a lodge: three of her own, tagged so that the ward counts them. Returns their names. */
  static List<String> raise(ServerLevel l, Boss b, Seat.Spec s) {
    var names = new ArrayList<String>();
    for (int i = 0; i < Seat.COURT_MAX; i++) {
      var at = Seat.spot(l, b.blockPosition(), i);
      boolean dorcas = s == Seat.DORCAS;
      Mob m = dorcas ? EntityType.PILLAGER.create(l, EntitySpawnReason.EVENT) : EntityType.VINDICATOR.create(l, EntitySpawnReason.EVENT);
      if (m == null) continue;
      String name = dorcas ? "Spotter" : "Lookout";
      var shown = dorcas ? T.tr("Spotter") : T.tr("Lookout");
      m.snapTo(at.getX() + .5, at.getY(), at.getZ() + .5, b.getRandom().nextFloat() * 360, 0);
      m.setCustomName(shown);
      m.setPersistenceRequired();
      m.setItemSlot(EquipmentSlot.MAINHAND, new ItemStack(dorcas ? Items.CROSSBOW : Items.IRON_AXE));
      var hp = m.getAttribute(Attributes.MAX_HEALTH);
      if (hp != null) hp.setBaseValue(dorcas ? 40 : 50);
      m.setHealth(m.getMaxHealth());
      m.addEffect(new MobEffectInstance(MobEffects.GLOWING, 20 * 60 * 5, 0, true, false));
      m.getPersistentData().putString(Seat.COURT, b.getUUID().toString());
      l.addFreshEntity(m);
      names.add(name);
    }
    return names;
  }

  // ------------------------------------------------------------------ the attacks

  static void plan(Boss b, ServerLevel l, List<ServerPlayer> foes, Vec3 focus) {
    var rng = b.getRandom();
    var tag = b.getPersistentData();
    switch (b.attack) {
      case Dread.DEAD_EYE -> {
        if (!foes.isEmpty()) {
          var pick = foes.get(rng.nextInt(foes.size()));
          b.setTarget(pick);
          tag.putString(LOCK, pick.getUUID().toString());
          b.marks.add(pick.getEyePosition());
        }
      }
      case Dread.ORRERY -> {
        for (int i = 0; i < 3; i++) tag.putDouble("orrery" + i, rng.nextDouble() * Math.PI * 2);
      }
      case Dread.WHISTLE -> {
        if (!foes.isEmpty()) {
          var pick = foes.get(rng.nextInt(foes.size()));
          b.setTarget(pick);
          var back = pick.getLookAngle().multiply(1, 0, 1);
          back = back.lengthSqr() < 1e-3 ? new Vec3(0, 0, 1) : back.normalize().scale(-2.6);
          b.marks.add(b.ground(l, pick.getX() + back.x, pick.getZ() + back.z, pick.getY()));
        }
      }
      default -> {}
    }
  }

  private static ServerPlayer lockOf(Boss b, List<ServerPlayer> foes) {
    var id = b.getPersistentData().getStringOr(LOCK, "");
    for (var p : foes) if (p.getUUID().toString().equals(id)) return p;
    return b.getTarget() instanceof ServerPlayer p ? p : null;
  }

  private static boolean clear(ServerLevel l, Vec3 from, Vec3 to, Boss b) {
    return l.clip(new ClipContext(from, to, ClipContext.Block.COLLIDER, ClipContext.Fluid.NONE, b)).getType() == HitResult.Type.MISS;
  }

  /** Dorcas, DEAD_EYE (90 ticks): the line follows one of you for fifty ticks, holds for ten, and fires. A block in the line stops it. */
  static void deadEye(Boss b, ServerLevel l, List<ServerPlayer> foes) {
    int c = b.clock;
    if (c == 1) b.prop(l, b.position(), Fx.Shape.SIGIL, 60, 2.4f); // the rifle's sigil at her feet, whether or not anybody is in the line
    if (b.marks.isEmpty()) return;
    var pick = lockOf(b, foes);
    var eye = b.getEyePosition();
    if (c == 1) l.playSound(null, b.blockPosition(), SoundEvents.CROSSBOW_LOADING_END.value(), SoundSource.HOSTILE, 1.6f, .8f);
    if (c < 50 && pick != null) {
      b.marks.set(0, pick.getEyePosition().subtract(0, .4, 0));
      b.face(b.heading(pick.position()));
      if (c % 2 == 0) b.line(l, eye, b.marks.getFirst(), 0xff4040, 22);
    } else if (c >= 50 && c < 60) {
      if (c == 50) l.playSound(null, b.blockPosition(), SoundEvents.TRIPWIRE_CLICK_ON, SoundSource.HOSTILE, 1.6f, 1.4f);
      b.line(l, eye, eye.add(b.marks.getFirst().subtract(eye).normalize().scale(30)), 0xffd84a, 40);
    }
    if (c == 60) {
      var dir = b.marks.getFirst().subtract(eye).normalize();
      var end = eye.add(dir.scale(40));
      l.playSound(null, b.blockPosition(), SoundEvents.FIREWORK_ROCKET_BLAST, SoundSource.HOSTILE, 2.4f, .7f);
      l.sendParticles(ParticleTypes.EXPLOSION, eye.x + dir.x, eye.y + dir.y, eye.z + dir.z, 1, 0, 0, 0, 0);
      for (int i = 1; i <= 30; i++) l.sendParticles(ParticleTypes.CRIT, eye.x + dir.x * i * 1.3, eye.y + dir.y * i * 1.3, eye.z + dir.z * i * 1.3, 1, 0, 0, 0, 0);
      for (var p : foes) {
        var centre = p.position().add(0, p.getBbHeight() * .5, 0);
        double t = Math.clamp(centre.subtract(eye).dot(dir), 0, 40);
        if (centre.distanceTo(eye.add(dir.scale(t))) < 1.1 && clear(l, eye, centre, b)) b.strike(l, p, 14);
      }
    }
  }

  /** Quell, ORRERY (100 ticks): three rings of runes, each with a gap that turns. At the end of the sweep the rings burn wherever there is no gap. */
  static void orrery(Boss b, ServerLevel l, List<ServerPlayer> foes) {
    int c = b.clock;
    var tag = b.getPersistentData();
    double[] radius = {4, 7, 10};
    double[] turn = {1, -1.4, 1.8};
    if (c < 80 && c % 3 == 0) {
      for (int i = 0; i < 3; i++) {
        double gap = tag.getDoubleOr("orrery" + i, 0) + turn[i] * c * .026;
        var dust = new DustParticleOptions(i == 1 ? 0xa070ff : 0x3fc7c0, 1.3f);
        int n = (int) (radius[i] * 8);
        for (int k = 0; k < n; k++) {
          double a = k * Math.PI * 2 / n;
          if (Math.abs(Math.atan2(Math.sin(a - gap), Math.cos(a - gap))) < .55) {
            if (k % 3 == 0) l.sendParticles(ParticleTypes.END_ROD, b.getX() + Math.cos(a) * radius[i], b.getY() + .3, b.getZ() + Math.sin(a) * radius[i], 1, 0, .04, 0, 0);
            continue;
          }
          l.sendParticles(dust, b.getX() + Math.cos(a) * radius[i], b.getY() + .2, b.getZ() + Math.sin(a) * radius[i], 1, 0, 0, 0, 0);
        }
      }
    }
    if (c == 1) {
      l.playSound(null, b.blockPosition(), SoundEvents.AMETHYST_BLOCK_CHIME, SoundSource.HOSTILE, 2f, .5f);
      b.prop(l, b.position(), Fx.Shape.SIGIL, 90, 7f); // the plate of the orrery under him; the rings are the particles, so that their gaps stay readable
    }
    if (c == 80) {
      l.playSound(null, b.blockPosition(), SoundEvents.WARDEN_SONIC_BOOM, SoundSource.HOSTILE, 1.6f, 1.3f);
      for (var p : foes) {
        double d = Math.hypot(p.getX() - b.getX(), p.getZ() - b.getZ());
        double ang = Math.atan2(p.getZ() - b.getZ(), p.getX() - b.getX());
        for (int i = 0; i < 3; i++) {
          if (Math.abs(d - radius[i]) > 1.25 || Math.abs(p.getY() - b.getY()) > 3) continue;
          double gap = tag.getDoubleOr("orrery" + i, 0) + turn[i] * c * .026;
          if (Math.abs(Math.atan2(Math.sin(ang - gap), Math.cos(ang - gap))) >= .55) {
            b.strike(l, p, 12);
            break;
          }
        }
      }
      for (int i = 0; i < 3; i++)
        for (int k = 0; k < 24; k++) {
          double a = k * Math.PI / 12;
          l.sendParticles(ParticleTypes.ENCHANT, b.getX() + Math.cos(a) * radius[i], b.getY() + .5, b.getZ() + Math.sin(a) * radius[i], 2, .1, .3, .1, .4);
        }
    }
  }

  /** Lamb, WHISTLE (80 ticks): a ring behind one of you, a whistle, and he is gone; at fifty he is out of the ring with both knives, twice. */
  static void whistle(Boss b, ServerLevel l, List<ServerPlayer> foes) {
    int c = b.clock;
    if (b.marks.isEmpty()) {
      if (c == 1) b.prop(l, b.position(), Fx.Shape.SIGIL, 40, 2.4f); // nobody to follow: the whistle is blown at an empty room
      return;
    }
    var at = b.marks.getFirst();
    if (c == 1) {
      b.getNavigation().stop();
      l.playSound(null, b.blockPosition(), SoundEvents.NOTE_BLOCK_FLUTE.value(), SoundSource.HOSTILE, 2f, 1.7f);
      b.prop(l, at, Fx.Shape.RING, 60, 1.2f);
    }
    if (c < 50 && c % 4 == 0) b.ring(l, at, 2.2, 0x9a9aaa, 16);
    if (c == 30) {
      l.sendParticles(ParticleTypes.LARGE_SMOKE, b.getX(), b.getY() + 1, b.getZ(), 30, .4, .8, .4, .03);
      b.setInvisible(true);
    }
    if (c == 50) {
      b.teleportTo(at.x, at.y, at.z);
      b.setInvisible(false);
      l.sendParticles(ParticleTypes.LARGE_SMOKE, at.x, at.y + 1, at.z, 24, .4, .8, .4, .03);
      l.playSound(null, b.blockPosition(), SoundEvents.PLAYER_ATTACK_SWEEP, SoundSource.HOSTILE, 1.8f, 1.3f);
    }
    if (c == 50 || c == 57) {
      if (c == 57) l.playSound(null, b.blockPosition(), SoundEvents.PLAYER_ATTACK_SWEEP, SoundSource.HOSTILE, 1.8f, 1.0f);
      for (var p : foes) if (Boss.near(p, at, 2.4)) b.strike(l, p, 9);
    }
  }
}
