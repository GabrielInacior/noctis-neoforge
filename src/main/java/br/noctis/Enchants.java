package br.noctis;

import static br.noctis.Noctis.*;

import java.util.*;
import net.minecraft.ChatFormatting;
import net.minecraft.core.component.DataComponents;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.Identifier;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.tags.DamageTypeTags;
import net.minecraft.tags.EntityTypeTags;
import net.minecraft.util.Mth;
import net.minecraft.world.effect.MobEffects;
import net.minecraft.world.entity.EquipmentSlot;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.OwnableEntity;
import net.minecraft.world.entity.item.ItemEntity;
import net.minecraft.world.entity.monster.Monster;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.entity.projectile.arrow.AbstractArrow;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.enchantment.ItemEnchantments;
import net.minecraft.world.phys.AABB;
import net.neoforged.neoforge.common.NeoForge;
import net.neoforged.neoforge.event.entity.living.LivingDamageEvent;
import net.neoforged.neoforge.event.entity.living.LivingDropsEvent;
import net.neoforged.neoforge.event.entity.living.LivingIncomingDamageEvent;
import net.neoforged.neoforge.event.entity.player.ItemTooltipEvent;
import net.neoforged.neoforge.event.tick.PlayerTickEvent;

/**
 * Nineteen data-driven enchantments (data/noctis/enchantment). The numbers that vanilla effect
 * components can carry (Gravebound damage, Beast Hide, Thorned Skin, Hearthfire, Bloodbound,
 * the crossbow side of Quickdraw) live in the JSON. The rest run here: lifesteal, bleeding, backstabs,
 * marks, ricochets, the pact-specific bonuses. An enchantment of a school (blood, wild, hunt) is a
 * quarter stronger for a bound soul of that pact.
 */
final class Enchants {
  /** id -> school: 0 shared, 1 blood (vampire), 2 wild (werewolf), 3 hunt (hunter). */
  static final Map<String, Integer> SCHOOL = new LinkedHashMap<>();

  static {
    for (String id : new String[] {"sanguine_edge", "bloodletting", "veil", "thorned_skin", "bloodbound"}) SCHOOL.put(id, 1);
    for (String id : new String[] {"moonlit", "pack_hunter", "beast_hide"}) SCHOOL.put(id, 2);
    for (String id : new String[] {"silver_bane", "hunters_mark", "silver_load", "hollow_point", "quickdraw", "ricochet", "garlic_ward"}) SCHOOL.put(id, 3);
    for (String id : new String[] {"gravebound", "umbral_edge", "hearthfire", "nightwatch"}) SCHOOL.put(id, 0);
  }

  static int level(ItemStack s, String id) {
    if (s.isEmpty()) return 0;
    var all = s.getOrDefault(DataComponents.ENCHANTMENTS, ItemEnchantments.EMPTY);
    if (all.isEmpty()) return 0;
    var key = Identifier.fromNamespaceAndPath("noctis", id);
    for (var en : all.entrySet()) if (en.getKey().is(key)) return en.getIntValue();
    return 0;
  }

  static final EquipmentSlot[] ARMOR = {EquipmentSlot.HEAD, EquipmentSlot.CHEST, EquipmentSlot.LEGS, EquipmentSlot.FEET};

  /** Sum of one enchantment over the armour an entity wears. */
  static int worn(LivingEntity e, String id) {
    int n = 0;
    for (var slot : ARMOR) n += level(e.getItemBySlot(slot), id);
    return n;
  }

  static double boost(LivingEntity e, String id) {
    int school = SCHOOL.getOrDefault(id, 0);
    return school != 0 && e instanceof ServerPlayer p && get(p, "path") == school ? 1.25 : 1;
  }

  /** The stack whose enchantments act for this blow: the arrow's bow, or the weapon in hand. */
  static ItemStack weapon(net.minecraft.world.damagesource.DamageSource src, LivingEntity att) {
    if (src.getDirectEntity() instanceof AbstractArrow a) return a.getWeaponItem() == null ? ItemStack.EMPTY : a.getWeaponItem();
    if (src.getDirectEntity() != att) return ItemStack.EMPTY;
    var main = att.getMainHandItem();
    if (src.is(DamageTypeTags.IS_PROJECTILE) && !hasAny(main)) return att.getOffhandItem();
    return main;
  }

  static boolean hasAny(ItemStack s) {
    for (String id : SCHOOL.keySet()) if (level(s, id) > 0) return true;
    return false;
  }

  static boolean behind(LivingEntity att, LivingEntity target) {
    return Math.abs(Mth.wrapDegrees(att.getYRot() - target.getYRot())) < 65;
  }

  static boolean armoured(LivingEntity t) {
    return t.getAttributeValue(net.minecraft.world.entity.ai.attributes.Attributes.ARMOR) >= 6;
  }

  static int allies(LivingEntity att) {
    int n = 0;
    for (var m : att.level().getEntitiesOfClass(LivingEntity.class, att.getBoundingBox().inflate(8), x -> x != att && x.isAlive())) {
      if (m instanceof OwnableEntity o && o.getOwner() == att) n++;
      else if (m instanceof ServerPlayer && att.isAlliedTo(m)) n++;
    }
    return Math.min(n, 4);
  }

  static final ThreadLocal<Boolean> BOUNCING = ThreadLocal.withInitial(() -> false);

  // ------------------------------------------------------------------ damage
  static void outgoing(LivingIncomingDamageEvent e) {
    var src = e.getSource();
    if (!(src.getEntity() instanceof LivingEntity att) || att.level().isClientSide()) return;
    var target = e.getEntity();
    var w = weapon(src, att);
    if (w.isEmpty() || !hasAny(w)) return;
    float amt = e.getAmount();
    boolean kin = Alchemy.vampire(target) || Alchemy.werewolf(target);
    boolean night = !att.level().isBrightOutside();
    int silver = level(w, "silver_bane");
    if (silver > 0 && kin) {
      amt += (float) (2 * silver * boost(att, "silver_bane"));
      if (silver >= 3) Brews.afflict(target, Brews.SILVER_POISON, 80 * silver, 0);
    }
    int load = level(w, "silver_load");
    if (load > 0 && kin) {
      amt *= 1 + (float) (.25 * load * boost(att, "silver_load"));
      Brews.afflict(target, Brews.SILVER_POISON, 60 * load, 0);
    }
    int moon = level(w, "moonlit");
    if (moon > 0 && night) amt += (float) (1.5 * moon * boost(att, "moonlit"));
    int pack = level(w, "pack_hunter");
    if (pack > 0) amt += (float) (.75 * pack * allies(att) * boost(att, "pack_hunter"));
    int umbral = level(w, "umbral_edge");
    if (umbral > 0 && behind(att, target)) amt *= 1 + .2f * umbral + (att.isShiftKeyDown() ? .1f : 0);
    int hollow = level(w, "hollow_point");
    if (hollow > 0 && !armoured(target)) amt *= 1 + (float) (.12 * hollow * boost(att, "hollow_point"));
    int mark = level(w, "hunters_mark");
    if (mark > 0) {
      if (target.hasEffect(MobEffects.GLOWING)) amt *= 1 + (float) (.06 * mark * boost(att, "hunters_mark"));
      Brews.afflict(target, MobEffects.GLOWING, 100 * mark, 0);
    }
    int bleed = level(w, "bloodletting");
    if (bleed > 0 && src.getDirectEntity() == att) Brews.afflict(target, Brews.BLEEDING, (int) (60 * bleed * boost(att, "bloodletting")), Math.max(0, bleed - 2));
    int ricochet = level(w, "ricochet");
    if (ricochet > 0 && !BOUNCING.get() && src.is(DamageTypeTags.IS_PROJECTILE) && target.level() instanceof ServerLevel l
        && att.getRandom().nextFloat() < .3f * ricochet) {
      LivingEntity next = null;
      double best = 36;
      for (var m : l.getEntitiesOfClass(LivingEntity.class, target.getBoundingBox().inflate(6), x -> x != target && x != att && x.isAlive())) {
        boolean foe = att instanceof ServerPlayer p ? Bloodline.foe(m, p) : m instanceof Monster;
        if (foe && m.distanceToSqr(target) < best) {
          next = m;
          best = m.distanceToSqr(target);
        }
      }
      if (next != null) {
        BOUNCING.set(true);
        try {
          next.invulnerableTime = 0;
          next.hurtServer(l, src, amt * .5f);
        } finally {
          BOUNCING.set(false);
        }
        l.sendParticles(net.minecraft.core.particles.ParticleTypes.CRIT, next.getX(), next.getEyeY(), next.getZ(), 8, .2, .2, .2, .2);
      }
    }
    e.setAmount(amt);
  }

  /** Lifesteal for the blow that landed. */
  static void dealt(LivingDamageEvent.Post e) {
    if (!(e.getSource().getEntity() instanceof LivingEntity att) || att.level().isClientSide() || e.getHealthDamage() <= 0) return;
    var w = weapon(e.getSource(), att);
    int edge = level(w, "sanguine_edge");
    if (edge > 0) att.heal((float) (e.getHealthDamage() * .05f * edge * boost(att, "sanguine_edge")));
  }

  /** Armour: Garlic Ward answers vampires, Beast Hide and Thorned Skin are in the data. */
  static void struck(LivingIncomingDamageEvent e) {
    var victim = e.getEntity();
    if (victim.level().isClientSide()) return;
    if (!(e.getSource().getEntity() instanceof LivingEntity att) || att == victim) return;
    int garlic = worn(victim, "garlic_ward");
    if (garlic > 0 && Alchemy.vampire(att)) {
      double k = boost(victim, "garlic_ward");
      e.setAmount(e.getAmount() * (1 - (float) Math.min(.5, .04 * garlic * k)));
      Brews.afflict(att, Brews.GARLIC_BURN, (int) (40 * garlic * k), 0);
    }
  }

  /** Gravebound reaps grave dust from the undead it kills. */
  static void drops(LivingDropsEvent e) {
    var dead = e.getEntity();
    if (!(dead.level() instanceof ServerLevel l) || !(e.getSource().getEntity() instanceof LivingEntity att)) return;
    int lvl = level(att.getMainHandItem(), "gravebound");
    if (lvl > 0 && dead.is(EntityTypeTags.UNDEAD) && l.getRandom().nextInt(100) < 18 * lvl)
      e.getDrops().add(new ItemEntity(l, dead.getX(), dead.getY(), dead.getZ(), new ItemStack(Foundry.item("grave_dust"))));
  }

  /** Veil: every level on worn armour hides a fifth of what would raise Exposure. */
  static int veil(ServerPlayer p, int n) {
    int v = worn(p, "veil");
    return v == 0 ? n : Math.max(1, Math.round(n * (1 - Math.min(.6f, .2f * v * (float) boost(p, "veil")))));
  }

  /** Hearthfire sums to a sunward ward: three pieces at III quench the vampire sun. */
  static boolean sunward(Player p) {
    return worn(p, "hearthfire") >= 9;
  }

  /** Quickdraw: shorter cooldown between shots for guns (and the Powder rune). */
  static double reload(ServerPlayer p, ItemStack gun) {
    int q = level(gun, "quickdraw");
    double k = 1 - Math.min(.45, .12 * q * boost(p, "quickdraw"));
    return k * Runes.reload(p);
  }

  static void tick(PlayerTickEvent.Post e) {
    if (!(e.getEntity() instanceof ServerPlayer p) || p.tickCount % 40 != 29) return;
    if (worn(p, "nightwatch") > 0 && !p.level().isBrightOutside()) buff(p, MobEffects.NIGHT_VISION, 260, 0);
  }

  // ------------------------------------------------------------------ tooltips
  static void tooltip(ItemTooltipEvent e) {
    var all = e.getItemStack().getOrDefault(DataComponents.ENCHANTMENTS, ItemEnchantments.EMPTY);
    var book = e.getItemStack().get(DataComponents.STORED_ENCHANTMENTS);
    var tip = e.getToolTip();
    for (var src : new ItemEnchantments[] {all, book}) {
      if (src == null || src.isEmpty()) continue;
      for (var en : src.entrySet()) {
        String key = en.getKey().unwrapKey().map(k -> k.identifier().getNamespace().equals("noctis") ? k.identifier().getPath() : "").orElse("");
        if (!SCHOOL.containsKey(key)) continue;
        int school = SCHOOL.get(key);
        var line = Component.translatable("enchantment.noctis." + key + ".desc").withStyle(ChatFormatting.DARK_GRAY);
        int at = -1;
        for (int i = 0; i < tip.size(); i++)
          if (tip.get(i).getContents() instanceof net.minecraft.network.chat.contents.TranslatableContents tc && tc.getKey().equals("enchantment.noctis." + key)) at = i;
        var tag = school == 0 ? Component.empty() : Component.literal("  ").append(T.tr(new String[] {"", T.n("Blood school"), T.n("Wild school"), T.n("Hunt school")}[school]).withColor(SCHOOL_COLOR[school]));
        if (at >= 0) {
          tip.set(at, tip.get(at).copy().append(tag));
          tip.add(at + 1, line);
        }
      }
    }
  }

  static final int[] SCHOOL_COLOR = {0xa8a0b0, 0xc0182f, 0x6fae4a, 0xd9a441};

  static void init() {
    var bus = NeoForge.EVENT_BUS;
    bus.addListener(Enchants::outgoing);
    bus.addListener(Enchants::dealt);
    bus.addListener(Enchants::struck);
    bus.addListener(Enchants::drops);
    bus.addListener(net.neoforged.neoforge.event.tick.PlayerTickEvent.Post.class, Perf.w("Enchants.tick", Enchants::tick));
    bus.addListener(Enchants::tooltip);
  }
}
