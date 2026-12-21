package br.noctis;

import net.minecraft.core.particles.DustParticleOptions;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.sounds.SoundSource;
import net.minecraft.world.damagesource.DamageTypes;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.effect.MobEffects;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ItemStack;
import net.neoforged.neoforge.common.NeoForge;
import net.neoforged.neoforge.event.entity.living.LivingIncomingDamageEvent;
import net.neoforged.neoforge.event.tick.PlayerTickEvent;

/**
 * What an Elder gives a friend (docs/LORE.md section 8.3): the Tessera given freely makes its holder the Elder's kin, and each Elder's
 * kin carries a passive that nobody else has, and an heirloom, the one thing the Elder kept of their life. The passive is read from the
 * Compact record ({@link Compact#GIVEN}), not from the item: the item is the keepsake that says so and survives death like the Tessera.
 * One passive per Elder, each a different thing:
 *
 * <ul>
 *   <li><b>Maren, the Held Mirror</b>: a quarter of every blow from a living thing is struck back at it.
 *   <li><b>Rada, the Hatch</b>: crouch still and the floor takes your weight; you mend and the blows are softer while you are not seen to move.
 *   <li><b>Naamah, the Last Word</b>: the blow that would have killed you is not finished; once in ten minutes.
 *   <li><b>Steinar, the Debt</b>: whoever strikes you owes you for it: for ten seconds you hit them a quarter harder and they glow.
 *   <li><b>Hrodulf, the Coat</b>: below half health, every blow lands a quarter softer.
 *   <li><b>Oona, the Answer</b>: when something strikes you, your next blow within three seconds is an answer and hits a third harder.
 *   <li><b>Dagan, the Lean Year</b>: you do not starve: hunger never takes you below six drumsticks, and you never eat for nothing.
 *   <li><b>Hesper, the Rootfast</b>: you are not thrown, and nothing slows you.
 *   <li><b>Bjarnulf, the Bear's Hour</b>: when a blow leaves you under a third of your health, the bear takes the hall for ten seconds:
 *       Strength II and four hearts of absorption. Once in ten minutes.
 *   <li><b>Aldric, the Twice-Read Sentence</b>: the first blow any enemy lands on you after ten quiet seconds is read once and lands a third softer.
 *   <li><b>Dorcas, the Patient Shot</b>: an arrow or bolt of yours that lands at least three seconds after your last one hits half again as hard.
 *   <li><b>Quell, the Named Harm</b>: a kind of blow (blade, arrow, flame, blast, art) that has hurt you in the last twenty seconds lands a third softer the next time.
 *   <li><b>Lamb, the Quiet Hand</b>: a blow struck at a creature that is not looking at you hits three-quarters harder again.
 * </ul>
 */
final class Kin {
  private Kin() {}

  static final float MIRROR = .25f, DEBT = .25f;
  static final long WORD_COOLDOWN = 12000, DEBT_TICKS = 200;
  static final String WORD = "kinWord", OWES = "noctisOwes", OWER = "noctisOwer", ANSWER = "kinAnswer", HOUR = "kinHour";
  static final float COAT = .25f, ANSWERED = .33f;
  static final long ANSWER_TICKS = 60, HOUR_COOLDOWN = 12000;
  static final String READ = "kinRead", NAMED = "kinNamed", NAMED_UNTIL = "kinNamedUntil", SHOT = "kinShot";
  static final float READ_SOFT = .33f, NAMED_SOFT = .33f, PATIENT = .5f, QUIET = .75f;
  static final long READ_QUIET = 200, NAMED_TICKS = 400, PATIENT_TICKS = 60;
  /** Heirlooms by line: the item id of what each Elder kept. */
  static final String[] HEIRLOOM = new String[Bloodline.LINES.length];

  static {
    HEIRLOOM[Bloodline.VESPER] = "heirloom_vesper";
    HEIRLOOM[Bloodline.STRIGOI] = "heirloom_strigoi";
    HEIRLOOM[Bloodline.LILIN] = "heirloom_lilin";
    HEIRLOOM[Bloodline.DRAUGR] = "heirloom_draugr";
    HEIRLOOM[Bloodline.FROST] = "heirloom_frost";
    HEIRLOOM[Bloodline.MOONHOWL] = "heirloom_moonhowl";
    HEIRLOOM[Bloodline.BLOODMAW] = "heirloom_bloodmaw";
    HEIRLOOM[Bloodline.THORNHIDE] = "heirloom_thornhide";
    HEIRLOOM[Bloodline.BJORN] = "heirloom_bjorn";
    HEIRLOOM[Bloodline.DAWN] = "heirloom_dawn";
    HEIRLOOM[Bloodline.GUNWARDEN] = "heirloom_gunwarden";
    HEIRLOOM[Bloodline.ARCANUM] = "heirloom_arcanum";
    HEIRLOOM[Bloodline.NIGHTBLADE] = "heirloom_nightblade";
  }

  static void init() {
    var bus = NeoForge.EVENT_BUS;
    bus.addListener(Kin::incoming);
    bus.addListener(Kin::outgoing);
    bus.addListener(net.neoforged.neoforge.event.tick.PlayerTickEvent.Post.class, Perf.w("Kin.tick", Kin::tick));
  }

  /** Is this player the kin of the Elder of this line: was the Tessera given? */
  static boolean kin(Player p, int line) {
    return Compact.how(p, line) == Compact.GIVEN;
  }

  /** The Tessera of a line was just given: the heirloom goes into the hand. Called once, from {@link Compact#award}. */
  static void inherit(ServerPlayer p, int line) {
    if (line < 0 || line >= HEIRLOOM.length || HEIRLOOM[line] == null) return;
    var item = Foundry.item(HEIRLOOM[line]);
    if (item == null) return;
    Quests.give(p, new ItemStack(item));
    Noctis.say(p, passive(line));
  }

  /** What the kin of a line is told they carry. */
  static net.minecraft.network.chat.Component passive(int line) {
    return switch (line) {
      case Bloodline.VESPER -> T.tr("§6The Held Mirror • A quarter of every blow from a living thing is struck back at it.");
      case Bloodline.STRIGOI -> T.tr("§6The Hatch • Crouch still and the floor takes your weight: you mend, and the blows land softer.");
      case Bloodline.LILIN -> T.tr("§6The Last Word • The blow that would kill you is not finished. Once in ten minutes.");
      case Bloodline.DRAUGR -> T.tr("§6The Debt • Whoever strikes you owes you for it: ten seconds in which you hit them harder.");
      case Bloodline.FROST -> T.tr("§6The Coat • Below half health every blow lands a quarter softer.");
      case Bloodline.MOONHOWL -> T.tr("§6The Answer • When something strikes you, your next blow within three seconds hits a third harder.");
      case Bloodline.BLOODMAW -> T.tr("§6The Lean Year • You do not starve: hunger never takes you below six drumsticks.");
      case Bloodline.THORNHIDE -> T.tr("§6The Rootfast • You are not thrown, and nothing slows you.");
      case Bloodline.BJORN -> T.tr("§6The Bear's Hour • A blow that leaves you under a third of your health lets the bear take the hall: Strength II and four hearts of absorption, once in ten minutes.");
      case Bloodline.DAWN -> T.tr("§6The Twice-Read Sentence • The first blow an enemy lands on you after ten quiet seconds is read once, and lands a third softer.");
      case Bloodline.GUNWARDEN -> T.tr("§6The Patient Shot • An arrow or bolt of yours that lands three seconds after your last one hits half again as hard.");
      case Bloodline.ARCANUM -> T.tr("§6The Named Harm • A kind of blow that has hurt you in the last twenty seconds lands a third softer the next time.");
      case Bloodline.NIGHTBLADE -> T.tr("§6The Quiet Hand • A blow struck at a creature that is not looking at you hits three-quarters harder again.");
      default -> net.minecraft.network.chat.Component.empty();
    };
  }

  // ------------------------------------------------------------------ the passives

  static void incoming(LivingIncomingDamageEvent e) {
    if (!(e.getEntity() instanceof ServerPlayer p) || !(p.level() instanceof ServerLevel l) || e.isCanceled()) return;
    var src = e.getSource();
    if (kin(p, Bloodline.VESPER) && src.getEntity() instanceof LivingEntity who && who != p && !src.is(DamageTypes.THORNS)) {
      float back = Math.max(1f, e.getAmount() * MIRROR);
      who.hurtServer(l, p.damageSources().thorns(p), back);
      l.sendParticles(new DustParticleOptions(0xe0354f, 1.1f), who.getX(), who.getY() + 1, who.getZ(), 8, .3, .4, .3, 0);
    }
    if (kin(p, Bloodline.STRIGOI) && still(p)) e.setAmount(e.getAmount() * .7f);
    if (kin(p, Bloodline.DAWN) && src.getEntity() instanceof LivingEntity who && who != p) {
      long now = l.getGameTime();
      if (now - who.getPersistentData().getLongOr(READ, -9999) > READ_QUIET) {
        e.setAmount(e.getAmount() * (1 - READ_SOFT));
        l.sendParticles(new DustParticleOptions(0xffd84a, 1f), p.getX(), p.getY() + 1.4, p.getZ(), 6, .3, .5, .3, 0);
      }
      who.getPersistentData().putLong(READ, now);
    }
    if (kin(p, Bloodline.ARCANUM)) {
      int kind = HunterKit.kindOf(src);
      long now = l.getGameTime();
      var data = Noctis.data(p);
      if (data.getIntOr(NAMED, 0) == kind && data.getLongOr(NAMED_UNTIL, 0) > now) {
        e.setAmount(e.getAmount() * (1 - NAMED_SOFT));
        l.sendParticles(new DustParticleOptions(HunterKit.HUES[kind], 1f), p.getX(), p.getY() + 1.4, p.getZ(), 6, .3, .5, .3, 0);
      }
      data.putInt(NAMED, kind);
      data.putLong(NAMED_UNTIL, now + NAMED_TICKS);
    }
    if (kin(p, Bloodline.FROST) && p.getHealth() < p.getMaxHealth() * .5f) e.setAmount(e.getAmount() * (1 - COAT));
    if (kin(p, Bloodline.MOONHOWL) && src.getEntity() instanceof LivingEntity && src.getEntity() != p) Noctis.data(p).putLong(ANSWER, l.getGameTime() + ANSWER_TICKS);
    if (kin(p, Bloodline.BJORN) && p.getHealth() - e.getAmount() < p.getMaxHealth() / 3f && p.getHealth() - e.getAmount() > 0 && l.getGameTime() >= Noctis.data(p).getLongOr(HOUR, 0)) {
      Noctis.data(p).putLong(HOUR, l.getGameTime() + HOUR_COOLDOWN);
      p.addEffect(new MobEffectInstance(MobEffects.STRENGTH, 200, 1));
      p.addEffect(new MobEffectInstance(MobEffects.ABSORPTION, 200, 1));
      l.sendParticles(ParticleTypes.ANGRY_VILLAGER, p.getX(), p.getY() + 1.6, p.getZ(), 12, .5, .5, .5, 0);
      l.playSound(null, p.blockPosition(), net.minecraft.sounds.SoundEvents.RAVAGER_ROAR, SoundSource.PLAYERS, 1.6f, .7f);
      Noctis.say(p, T.tr("§6The bear takes the hall. Hold the door."));
    }
    if (kin(p, Bloodline.DRAUGR) && src.getEntity() instanceof LivingEntity who && who != p && !src.is(DamageTypes.THORNS)) {
      who.getPersistentData().putLong(OWES, l.getGameTime() + DEBT_TICKS);
      who.getPersistentData().putString(OWER, p.getUUID().toString());
      who.addEffect(new MobEffectInstance(MobEffects.GLOWING, (int) DEBT_TICKS, 0, true, false));
    }
    if (kin(p, Bloodline.LILIN) && e.getAmount() >= p.getHealth() + p.getAbsorptionAmount() && !e.getSource().is(DamageTypes.GENERIC_KILL)) {
      long now = l.getGameTime();
      if (now >= Noctis.data(p).getLongOr(WORD, 0)) {
        Noctis.data(p).putLong(WORD, now + WORD_COOLDOWN);
        e.setCanceled(true);
        p.setHealth(Math.min(p.getMaxHealth(), 6f));
        p.addEffect(new MobEffectInstance(MobEffects.RESISTANCE, 100, 3));
        l.sendParticles(ParticleTypes.ENCHANT, p.getX(), p.getY() + 1.2, p.getZ(), 60, .6, 1, .6, .8);
        l.playSound(null, p.blockPosition(), net.minecraft.sounds.SoundEvents.AMETHYST_BLOCK_RESONATE, SoundSource.PLAYERS, 2, .6f);
        Noctis.say(p, T.tr("§dThe blow stops at the edge of a sentence you have not finished. You are still here."));
      }
    }
  }

  static void outgoing(LivingIncomingDamageEvent e) {
    if (e.getSource().getEntity() instanceof ServerPlayer a && kin(a, Bloodline.MOONHOWL) && a.level() instanceof ServerLevel al && Noctis.data(a).getLongOr(ANSWER, 0) > al.getGameTime()) {
      Noctis.data(a).putLong(ANSWER, 0);
      e.setAmount(e.getAmount() * (1 + ANSWERED));
      al.sendParticles(ParticleTypes.END_ROD, e.getEntity().getX(), e.getEntity().getY() + 1.2, e.getEntity().getZ(), 8, .3, .4, .3, .05);
    }
    if (e.getSource().getEntity() instanceof ServerPlayer h && h.level() instanceof ServerLevel hl) {
      long now = hl.getGameTime();
      if (kin(h, Bloodline.GUNWARDEN) && e.getSource().is(net.minecraft.tags.DamageTypeTags.IS_PROJECTILE)) {
        if (now - Noctis.data(h).getLongOr(SHOT, -9999) >= PATIENT_TICKS) {
          e.setAmount(e.getAmount() * (1 + PATIENT));
          hl.sendParticles(ParticleTypes.CRIT, e.getEntity().getX(), e.getEntity().getY() + 1.2, e.getEntity().getZ(), 8, .3, .4, .3, .1);
        }
        Noctis.data(h).putLong(SHOT, now);
      }
      if (kin(h, Bloodline.NIGHTBLADE) && e.getSource().getDirectEntity() == h && e.getEntity() instanceof net.minecraft.world.entity.Mob m && m.getTarget() != h) {
        e.setAmount(e.getAmount() * (1 + QUIET));
        hl.sendParticles(ParticleTypes.SMOKE, m.getX(), m.getY() + 1.2, m.getZ(), 6, .2, .4, .2, .02);
      }
    }
    if (!(e.getSource().getEntity() instanceof ServerPlayer p) || !kin(p, Bloodline.DRAUGR) || !(p.level() instanceof ServerLevel l)) return;
    var t = e.getEntity();
    if (t.getPersistentData().getLongOr(OWES, 0) > l.getGameTime() && p.getUUID().toString().equals(t.getPersistentData().getStringOr(OWER, ""))) {
      e.setAmount(e.getAmount() * (1 + DEBT));
      l.sendParticles(ParticleTypes.CRIT, t.getX(), t.getY() + 1, t.getZ(), 6, .3, .4, .3, .1);
    }
  }

  /** The player has not moved in a second and is crouching on something that holds. */
  static boolean still(Player p) {
    return p.isShiftKeyDown() && p.onGround() && p.getDeltaMovement().horizontalDistanceSqr() < .0012;
  }

  static void tick(PlayerTickEvent.Post e) {
    if (!(e.getEntity() instanceof ServerPlayer p) || p.tickCount % 20 != 9 || !(p.level() instanceof ServerLevel l)) return;
    if (kin(p, Bloodline.BLOODMAW) && p.getFoodData().getFoodLevel() < 12) {
      p.getFoodData().setFoodLevel(12);
      p.removeEffect(MobEffects.HUNGER);
    }
    if (kin(p, Bloodline.THORNHIDE)) {
      p.removeEffect(MobEffects.SLOWNESS);
      Bloodline.modifier(p, net.minecraft.world.entity.ai.attributes.Attributes.KNOCKBACK_RESISTANCE, "kin_rootfast", 1.0, net.minecraft.world.entity.ai.attributes.AttributeModifier.Operation.ADD_VALUE);
    }
    if (kin(p, Bloodline.STRIGOI) && still(p)) {
      p.addEffect(new MobEffectInstance(MobEffects.REGENERATION, 60, 1, true, false));
      l.sendParticles(new net.minecraft.core.particles.BlockParticleOption(ParticleTypes.BLOCK, net.minecraft.world.level.block.Blocks.COARSE_DIRT.defaultBlockState()), p.getX(), p.getY() + .1, p.getZ(), 4, .4, .05, .4, .01);
    }
  }
}
