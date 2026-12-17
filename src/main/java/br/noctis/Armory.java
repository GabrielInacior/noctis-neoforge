package br.noctis;

import static br.noctis.Noctis.*;

import java.util.*;
import net.minecraft.core.component.DataComponents;
import net.minecraft.core.particles.DustParticleOptions;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.resources.Identifier;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.tags.DamageTypeTags;
import net.minecraft.tags.ItemTags;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.InteractionResult;
import net.minecraft.world.effect.MobEffects;
import net.minecraft.world.entity.EquipmentSlot;
import net.minecraft.world.entity.EquipmentSlotGroup;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.ai.attributes.AttributeModifier;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.entity.projectile.arrow.AbstractArrow;
import net.minecraft.world.item.*;
import net.minecraft.world.item.component.BlocksAttacks;
import net.minecraft.world.item.component.ChargedProjectiles;
import net.minecraft.world.level.Level;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.Vec3;
import net.neoforged.neoforge.common.NeoForge;
import net.neoforged.neoforge.event.ItemAttributeModifierEvent;
import net.neoforged.neoforge.event.entity.EntityJoinLevelEvent;
import net.neoforged.neoforge.event.entity.player.ItemTooltipEvent;

/**
 * The Armory: weapon families any pact may use. Scythes sweep wide, bows and crossbows scale
 * their arrows, firearms fire Silver Shot, pistols pair across both hands, shields have their
 * own block numbers. Every entry has a recipe written by tools/armory.py.
 */
final class Armory {
  enum Family { SCYTHE, BOW, CROSSBOW, SHOTGUN, PISTOL, SHIELD }

  /**
   * One weapon. power: melee bonus, arrow multiplier or shot damage. rate: cooldown ticks. extra:
   * pellets, magazine or shield reduction depending on the family.
   */
  record Arm(String id, String name, Family family, float power, int rate, int extra, int tier, String info) {}

  static final List<Arm> ALL =
      List.of(
          new Arm("reaper_scythe", "Reaper's Scythe", Family.SCYTHE, 6, 0, 0, 1, T.n("Sweeps every foe in a wide arc.")),
          new Arm("sanguine_scythe", "Sanguine Scythe", Family.SCYTHE, 8, 0, 0, 2, T.n("Sweeps wide. Sweeping hits drink 2 health.")),
          new Arm("gehenite_reaper", "Gehenite Reaper", Family.SCYTHE, 11, 0, 0, 3, T.n("Sweeps wide and withers.")),
          new Arm("last_night", "Scythe of the Last Night", Family.SCYTHE, 15, 0, 0, 4, T.n("Sweeps wide, withers and reaps souls for energy.")),
          new Arm("yew_longbow", "Yew Longbow", Family.BOW, 1.4f, 0, 0, 1, T.n("Arrows strike 40% harder.")),
          new Arm("bone_recurve", "Bone Recurve", Family.BOW, 1.25f, 0, 1, 2, T.n("Arrows strike 25% harder and fly faster.")),
          new Arm("gehenite_warbow", "Gehenite Warbow", Family.BOW, 1.8f, 0, 2, 3, T.n("Arrows strike 80% harder.")),
          new Arm("starfall_bow", "Starfall Bow", Family.BOW, 2.2f, 0, 3, 4, T.n("Arrows burst into starlight where they land.")),
          new Arm("hunters_crossbow", "Hunter's Crossbow", Family.CROSSBOW, 1.5f, 0, 0, 1, T.n("Bolts strike 50% harder.")),
          new Arm("gehenite_arbalest", "Gehenite Arbalest", Family.CROSSBOW, 2.6f, 0, 3, 3, T.n("Bolts strike 160% harder.")),
          new Arm("repeating_crossbow", "Repeating Crossbow", Family.SHOTGUN, 7, 26, 1, 2, T.n("Fires a fast bolt from a five-bolt drum. Uses arrows.")),
          new Arm("double_barrel", "Double-Barrel Scattergun", Family.SHOTGUN, 4, 44, 8, 2, T.n("Eight pellets at close range. Uses Silver Shot.")),
          new Arm("dragonmouth", "Dragonmouth", Family.SHOTGUN, 5, 40, 9, 3, T.n("Nine burning pellets. Uses Silver Shot.")),
          new Arm("flintlock_pistol", "Flintlock Pistol", Family.PISTOL, 9, 30, 1, 1, T.n("One heavy ball. Hold one in each hand to alternate.")),
          new Arm("pepperbox_revolver", "Pepperbox Revolver", Family.PISTOL, 7, 10, 6, 2, T.n("Six quick shots, then a long reload. Pairs in both hands.")),
          new Arm("ember_pistol", "Ember Pistol", Family.PISTOL, 12, 22, 1, 3, T.n("Burning shot that ignites. Pairs in both hands.")),
          new Arm("eclipse_handcannon", "Eclipse Handcannon", Family.PISTOL, 20, 40, 1, 4, T.n("A shot that tears through every foe in a line.")),
          new Arm("vesper_aegis", "Vesper Aegis", Family.SHIELD, 0, 0, 100, 2, T.n("Blocking drains 1 health from the attacker.")),
          new Arm("wolfhide_buckler", "Wolfhide Buckler", Family.SHIELD, 0, 0, 80, 1, T.n("Light. Raises instantly.")),
          new Arm("dawn_pavise", "Dawn Pavise", Family.SHIELD, 0, 0, 100, 2, T.n("Blocked arrows burn their archer.")),
          new Arm("gehenite_bulwark", "Gehenite Bulwark", Family.SHIELD, 0, 0, 100, 3, T.n("Blocking returns 30% of the hit.")),
          new Arm("eclipse_ward", "Eclipse Ward", Family.SHIELD, 0, 0, 100, 4, T.n("Blocking restores 2 energy.")),
          new Arm("skald_roundshield", "Hearthguard Roundshield", Family.SHIELD, 0, 0, 100, 2, T.n("Oak planks bound in bronze. A wall of the hearth.")));

  static final Map<String, Arm> BY_ID = new HashMap<>();

  static void init() {
    for (var a : ALL) {
      BY_ID.put(a.id, a);
      int durability = switch (a.tier) {
        case 1 -> 500;
        case 2 -> 1100;
        case 3 -> 2200;
        default -> 4000;
      };
      var holder =
          ITEMS.registerItem(
              a.id,
              p -> {
                p = p.rarity(a.tier >= 4 ? Rarity.EPIC : a.tier == 3 ? Rarity.RARE : a.tier == 2 ? Rarity.UNCOMMON : Rarity.COMMON);
                if (a.tier >= 3) p = p.fireResistant();
                return switch (a.family) {
                  case SCYTHE -> new Item(p.sword(a.tier >= 3 ? ToolMaterial.NETHERITE : ToolMaterial.DIAMOND, a.power - 4, -3f).durability(durability));
                  case BOW -> new BowItem(p.durability(durability).enchantable(1));
                  case CROSSBOW -> new CrossbowItem(p.stacksTo(1).durability(durability).component(DataComponents.CHARGED_PROJECTILES, ChargedProjectiles.EMPTY).enchantable(1));
                  case SHOTGUN, PISTOL -> new Gun(p.stacksTo(1).durability(durability).enchantable(1), a);
                  case SHIELD ->
                      new ShieldItem(
                          p.durability(durability)
                              .repairable(ItemTags.WOODEN_TOOL_MATERIALS)
                              .equippableUnswappable(EquipmentSlot.OFFHAND)
                              .delayedComponent(
                                  DataComponents.BLOCKS_ATTACKS,
                                  ctx ->
                                      new BlocksAttacks(
                                          a.id.equals("wolfhide_buckler") ? 0 : .25f,
                                          a.tier >= 3 ? .6f : 1,
                                          List.of(new BlocksAttacks.DamageReduction(a.tier >= 3 ? 120 : 90, Optional.empty(), 0, 1)),
                                          new BlocksAttacks.ItemDamageFunction(3, 1, a.tier >= 3 ? .5f : 1),
                                          Optional.of(ctx.getOrThrow(DamageTypeTags.BYPASSES_SHIELD)),
                                          Optional.of(SoundEvents.SHIELD_BLOCK),
                                          Optional.of(SoundEvents.SHIELD_BREAK)))
                              .component(DataComponents.BREAK_SOUND, SoundEvents.SHIELD_BREAK));
                };
              });
      Foundry.items.put(a.id, holder);
      Runes.SOCKETS.put(a.id, a.tier >= 4 ? 3 : a.tier >= 2 ? 2 : 1);
    }
    var bus = NeoForge.EVENT_BUS;
    bus.addListener(Armory::arrows);
    bus.addListener(Armory::reach);
    bus.addListener(Armory::tooltip);
    bus.addListener(Armory::sweep);
    bus.addListener(Armory::blocked);
    bus.addListener(Armory::starfall);
    bus.addListener(Armory::arrowHit);
  }

  static Arm of(ItemStack stack) {
    return stack.isEmpty() ? null : BY_ID.get(Runes.key(stack));
  }

  /** Bows and crossbows scale the arrows they fire. */
  static void arrows(EntityJoinLevelEvent e) {
    if (!(e.getEntity() instanceof AbstractArrow arrow) || e.getLevel().isClientSide()) return;
    var weapon = arrow.getWeaponItem();
    var a = weapon == null ? null : of(weapon);
    if (a == null || a.family != Family.BOW && a.family != Family.CROSSBOW) return;
    arrow.getPersistentData().putFloat("noctisPower", a.power);
    if (a.extra == 1) arrow.setDeltaMovement(arrow.getDeltaMovement().scale(1.3));
    if (a.id.equals("starfall_bow")) arrow.getPersistentData().putInt("noctisStarfall", 1);
  }

  static void reach(ItemAttributeModifierEvent e) {
    var a = of(e.getItemStack());
    if (a != null && a.family == Family.SCYTHE)
      e.addModifier(
          Attributes.ENTITY_INTERACTION_RANGE,
          new AttributeModifier(Identifier.fromNamespaceAndPath("noctis", "scythe_reach"), 1, AttributeModifier.Operation.ADD_VALUE),
          EquipmentSlotGroup.MAINHAND);
  }

  /** Scythes cut everything in a 100 degree arc in front of the wielder. */
  static void sweep(net.neoforged.neoforge.event.entity.living.LivingDamageEvent.Post e) {
    if (!(e.getSource().getDirectEntity() instanceof ServerPlayer p) || e.getEntity().getPersistentData().getBooleanOr("noctisSwept", false)) return;
    var a = of(p.getMainHandItem());
    if (a == null || a.family != Family.SCYTHE) return;
    var l = p.level();
    var look = p.getLookAngle();
    int hits = 0;
    for (var m : l.getEntitiesOfClass(LivingEntity.class, p.getBoundingBox().inflate(4.5), x -> x != e.getEntity() && Bloodline.foe(x, p))) {
      var to = m.position().subtract(p.position());
      if (to.lengthSqr() > 20 || to.normalize().dot(look) < .3) continue;
      m.getPersistentData().putBoolean("noctisSwept", true);
      if (m.hurtServer(l, p.damageSources().playerAttack(p), e.getHealthDamage() * .75f)) {
        hits++;
        if (a.tier >= 3) buff(m, MobEffects.WITHER, 60, 0);
      }
      m.getPersistentData().remove("noctisSwept");
    }
    if (a.id.equals("sanguine_scythe")) p.heal(2 * Math.min(hits, 3));
    if (a.id.equals("last_night")) gain(p, 2 * hits);
    if (a.tier >= 3) buff(e.getEntity(), MobEffects.WITHER, 60, 0);
    for (int i = -5; i <= 5; i++) {
      var v = look.yRot(i * .16f).scale(2.6);
      l.sendParticles(new DustParticleOptions(a.tier >= 3 ? 0x8f58e8 : 0xc8c8d0, 1.1f), p.getX() + v.x, p.getY() + 1, p.getZ() + v.z, 1, 0, 0, 0, 0);
    }
  }

  /** Shield specials trigger after a successful block. */
  static void blocked(net.neoforged.neoforge.event.entity.living.LivingShieldBlockEvent e) {
    if (!(e.getEntity() instanceof ServerPlayer p) || !e.getBlocked()) return;
    var a = of(p.getUseItem());
    if (a == null || a.family != Family.SHIELD) return;
    var attacker = e.getDamageSource().getEntity() instanceof LivingEntity m ? m : null;
    switch (a.id) {
      case "vesper_aegis" -> {
        if (attacker != null && attacker.hurtServer(p.level(), p.damageSources().magic(), 1)) p.heal(1);
      }
      case "dawn_pavise" -> {
        if (attacker != null && e.getDamageSource().is(DamageTypeTags.IS_PROJECTILE)) attacker.igniteForSeconds(4);
      }
      case "gehenite_bulwark" -> {
        if (attacker != null) attacker.hurtServer(p.level(), p.damageSources().thorns(p), e.getBlockedDamage() * .3f);
      }
      case "eclipse_ward" -> gain(p, 2);
      default -> {}
    }
  }

  /** Arrows from Armory bows carry their weapon's power. */
  static void arrowHit(net.neoforged.neoforge.event.entity.living.LivingIncomingDamageEvent e) {
    if (e.getSource().getDirectEntity() instanceof AbstractArrow arrow) {
      float power = arrow.getPersistentData().getFloatOr("noctisPower", 1);
      if (power != 1) e.setAmount(e.getAmount() * power);
    }
  }

  /** Starfall arrows burst where they land. */
  static void starfall(net.neoforged.neoforge.event.entity.ProjectileImpactEvent e) {
    if (!(e.getProjectile() instanceof AbstractArrow arrow)
        || !(arrow.level() instanceof ServerLevel l)
        || arrow.getPersistentData().getIntOr("noctisStarfall", 0) != 1
        || !(arrow.getOwner() instanceof ServerPlayer p)) return;
    arrow.getPersistentData().remove("noctisStarfall");
    var at = e.getRayTraceResult().getLocation();
    for (var m : l.getEntitiesOfClass(LivingEntity.class, new AABB(at, at).inflate(3), x -> Bloodline.foe(x, p)))
      m.hurtServer(l, p.damageSources().indirectMagic(arrow, p), 6);
    l.sendParticles(ParticleTypes.END_ROD, at.x, at.y + .3, at.z, 40, 1.2, .6, 1.2, .08);
    l.playSound(null, net.minecraft.core.BlockPos.containing(at), SoundEvents.AMETHYST_BLOCK_CHIME, SoundSource.PLAYERS, 1.5f, .6f);
  }

  static void tooltip(ItemTooltipEvent e) {
    var a = of(e.getItemStack());
    if (a == null) return;
    var tip = e.getToolTip();
    int at = Math.min(1, tip.size());
    String[] fams = {T.n("Scythe"), T.n("Bow"), T.n("Crossbow"), T.n("Shotgun"), T.n("Pistol"), T.n("Shield")};
    String[] tiers = {"", T.n("Common"), T.n("Fine"), T.n("Masterwork"), T.n("Relic")};
    tip.add(at, T.k("noctis.ui.weapon_class", "%s %s", T.tr(tiers[a.tier]), T.tr(fams[a.family.ordinal()])).withColor(0xc0a080));
    tip.add(at + 1, T.tr(a.info).withColor(0xa0a0a8));
  }

  // ------------------------------------------------------------------ firearms

  static class Gun extends Item {
    final Arm arm;

    Gun(Properties p, Arm arm) {
      super(p);
      this.arm = arm;
    }

    @Override
    public InteractionResult use(Level level, Player user, InteractionHand hand) {
      if (!(user instanceof ServerPlayer p)) return InteractionResult.SUCCESS;
      var stack = p.getItemInHand(hand);
      // Paired pistols: when the main hand is reloading, the off hand fires instead.
      if (arm.family == Family.PISTOL && hand == InteractionHand.MAIN_HAND && p.getCooldowns().isOnCooldown(stack)) {
        var off = p.getOffhandItem();
        if (of(off) != null && of(off).family == Family.PISTOL && !p.getCooldowns().isOnCooldown(off)) {
          fire(p, off, InteractionHand.OFF_HAND, of(off));
          return InteractionResult.SUCCESS;
        }
        return InteractionResult.FAIL;
      }
      if (p.getCooldowns().isOnCooldown(stack)) return InteractionResult.FAIL;
      fire(p, stack, hand, arm);
      return InteractionResult.SUCCESS;
    }
  }

  static boolean ammo(ServerPlayer p, boolean arrows) {
    if (p.isCreative()) return true;
    var inv = p.getInventory();
    for (int i = 0; i < inv.getContainerSize(); i++) {
      var s = inv.getItem(i);
      if (arrows ? s.is(Items.ARROW) : s.is(Foundry.item("silver_shot"))) {
        s.shrink(1);
        return true;
      }
    }
    return false;
  }

  static void fire(ServerPlayer p, ItemStack stack, InteractionHand hand, Arm a) {
    var l = p.level();
    boolean bolts = a.id.equals("repeating_crossbow");
    if (!ammo(p, bolts)) {
      say(p, bolts ? T.tr("§7Out of arrows.") : T.tr("§7Out of Silver Shot."));
      l.playSound(null, p.blockPosition(), SoundEvents.DISPENSER_FAIL, SoundSource.PLAYERS, 1, 1.4f);
      p.getCooldowns().addCooldown(stack, 10);
      return;
    }
    // Magazines: count shots in the stack, long reload when empty.
    int magazine = a.family == Family.PISTOL ? a.extra : bolts ? 5 : 1;
    int fired = stack.getOrDefault(DataComponents.CUSTOM_DATA, net.minecraft.world.item.component.CustomData.EMPTY).copyTag().getIntOr("shots", 0) + 1;
    boolean reload = fired >= magazine;
    net.minecraft.world.item.component.CustomData.update(DataComponents.CUSTOM_DATA, stack, t -> t.putInt("shots", reload ? 0 : fired));
    double speed = (Bloodline.is(p, Bloodline.GUNWARDEN) ? .7 : 1) * Enchants.reload(p, stack);
    p.getCooldowns().addCooldown(stack, (int) Math.round((reload && magazine > 1 ? 60 : a.rate) * speed));
    var look = p.getLookAngle();
    var from = p.getEyePosition().add(look.scale(.6)).add(0, -.1, 0);
    if (bolts) {
      var arrow = new net.minecraft.world.entity.projectile.arrow.Arrow(l, p, new ItemStack(Items.ARROW), stack);
      arrow.shootFromRotation(p, p.getXRot(), p.getYRot(), 0, 3.2f, .6f);
      arrow.setBaseDamage(a.power / 2.5);
      arrow.pickup = AbstractArrow.Pickup.CREATIVE_ONLY;
      l.addFreshEntity(arrow);
      l.playSound(null, p.blockPosition(), SoundEvents.CROSSBOW_SHOOT, SoundSource.PLAYERS, 1, 1.3f);
    } else {
      int pellets = a.family == Family.SHOTGUN ? a.extra : 1;
      double spread = a.family == Family.SHOTGUN ? .3 : .02;
      for (int i = 0; i < pellets; i++) {
        var dir = look.add((p.getRandom().nextDouble() - .5) * spread, (p.getRandom().nextDouble() - .5) * spread * .6, (p.getRandom().nextDouble() - .5) * spread).normalize();
        shot(p, from, dir, a, a.family == Family.SHOTGUN ? 12 : 40);
      }
      l.sendParticles(ParticleTypes.FLAME, from.x, from.y, from.z, 3, .04, .04, .04, .02);
      l.sendParticles(ParticleTypes.LARGE_SMOKE, from.x, from.y, from.z, 4, .08, .08, .08, .01);
      float pitch = a.family == Family.SHOTGUN ? 1.1f : a.id.equals("pepperbox_revolver") ? 2f : 1.7f;
      l.playSound(null, p.blockPosition(), Sounds.get(a.family == Family.SHOTGUN ? "art.shotgun" : "art.gunshot"), SoundSource.PLAYERS, a.family == Family.SHOTGUN ? 1.2f : .9f, pitch * .6f);
      double kick = a.family == Family.SHOTGUN ? .45 : a.tier >= 4 ? .3 : .08;
      p.push(-look.x * kick, 0, -look.z * kick);
      p.hurtMarked = true;
    }
    if (reload && magazine > 1) l.playSound(null, p.blockPosition(), Sounds.get("art.reload"), SoundSource.PLAYERS, .8f, 1);
    p.swing(hand, true);
    stack.hurtAndBreak(1, p, hand == InteractionHand.MAIN_HAND ? EquipmentSlot.MAINHAND : EquipmentSlot.OFFHAND);
  }

  /** A hitscan ball: the first creature on the line takes the hit, or all of them for the cannon. */
  static void shot(ServerPlayer p, Vec3 from, Vec3 dir, Arm a, double range) {
    var l = p.level();
    var hit = new HashSet<LivingEntity>();
    boolean pierce = a.id.equals("eclipse_handcannon");
    for (double d = 0; d <= range; d += .4) {
      var v = from.add(dir.scale(d));
      if (!l.getBlockState(net.minecraft.core.BlockPos.containing(v)).getCollisionShape(l, net.minecraft.core.BlockPos.containing(v)).isEmpty()) {
        l.sendParticles(ParticleTypes.SMOKE, v.x, v.y, v.z, 2, .05, .05, .05, .01);
        return;
      }
      if (((int) (d * 2.5)) % 3 == 0) l.sendParticles(pierce ? new DustParticleOptions(0x9b7bff, 1) : ParticleTypes.SMOKE, v.x, v.y, v.z, 1, 0, 0, 0, 0);
      for (var m : l.getEntitiesOfClass(LivingEntity.class, new AABB(v, v).inflate(.35), x -> Bloodline.foe(x, p) && !hit.contains(x))) {
        hit.add(m);
        float dmg = a.power * (Bloodline.silverFoe(m) ? 1.5f : 1);
        m.invulnerableTime = 0;
        if (m.hurtServer(l, p.damageSources().mobProjectile(p, p), dmg)) {
          if (a.id.equals("dragonmouth") || a.id.equals("ember_pistol")) m.igniteForSeconds(4);
          l.sendParticles(ParticleTypes.CRIT, m.getX(), m.getEyeY(), m.getZ(), 6, .2, .2, .2, .2);
        }
        if (!pierce) return;
      }
    }
  }
}
