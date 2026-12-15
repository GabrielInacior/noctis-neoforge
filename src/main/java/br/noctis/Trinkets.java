package br.noctis;

import static br.noctis.Noctis.*;

import java.util.*;
import net.minecraft.ChatFormatting;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.network.chat.Component;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.InteractionResult;
import net.minecraft.world.effect.MobEffects;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.ai.attributes.AttributeModifier;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.entity.monster.Monster;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Rarity;
import net.minecraft.world.level.Level;
import net.neoforged.neoforge.common.NeoForge;
import net.neoforged.neoforge.event.entity.living.LivingDamageEvent;
import net.neoforged.neoforge.event.entity.living.LivingIncomingDamageEvent;
import net.neoforged.neoforge.event.entity.player.ItemTooltipEvent;
import net.neoforged.neoforge.event.tick.PlayerTickEvent;

/**
 * Amulets made from what monsters drop. Using one attunes it: it leaves the inventory and
 * takes one of your amulet slots (two, a third at Blood Level 30, a fourth at 60). Using an
 * amulet when the slots are full returns the oldest one. Sneak-use any amulet to list them.
 */
final class Trinkets {
  record Amulet(String id, String name, String info, String... recipe) {}

  static final List<Amulet> ALL = List.of(
      new Amulet("fang_pendant", "Fang Pendant", "Melee hits steal 6% as health.", "vampire_fang", "vampire_fang", "minecraft:string", "minecraft:gold_nugget"),
      new Amulet("pelt_totem", "Pelt Totem", "+1.5 attack damage; faster at night.", "beast_pelt", "beast_pelt", "minecraft:bone", "minecraft:string"),
      new Amulet("grave_charm", "Grave Charm", "Take 25% less damage from the undead.", "grave_dust", "grave_dust", "cursed_bone", "minecraft:iron_nugget"),
      new Amulet("ghostlight_locket", "Ghostlight Locket", "Night vision; 12% chance to slip through a blow.", "ectoplasm", "ectoplasm", "minecraft:glass_pane", "minecraft:gold_nugget"),
      new Amulet("rimeheart_amulet", "Rimeheart Amulet", "Attackers are chilled; you never freeze.", "rime_heart", "minecraft:packed_ice", "minecraft:string", "moonsteel"),
      new Amulet("bone_ward", "Bone Ward", "+4 armor and +10% knockback resistance.", "cursed_bone", "cursed_bone", "cursed_bone", "minecraft:iron_ingot"),
      new Amulet("ember_heart", "Ember Heart", "Fire resistance; your blows ignite.", "ember_core", "ember_core", "minecraft:blaze_powder", "minecraft:gold_ingot"),
      new Amulet("zealots_seal", "Zealot's Seal", "+25% damage to vampires and werewolves.", "zealot_sigil", "zealot_sigil", "sunstone", "minecraft:paper"),
      new Amulet("blood_moon_pendant", "Blood Moon Pendant", "+15 energy capacity and +20% energy gain.", "vampire_fang", "eclipse_shard", "blood_vial", "minecraft:gold_ingot"),
      new Amulet("wolfking_torc", "Wolfking's Torc", "+2 hearts; kills grant Speed for 3s.", "beast_pelt", "rime_heart", "fang_crown", "minecraft:gold_ingot"),
      new Amulet("inquisitor_rosary", "Inquisitor's Rosary", "Arts cost 15% less.", "zealot_sigil", "ectoplasm", "dawn_sigil", "minecraft:gold_ingot"),
      new Amulet("seraph_feather", "Seraph's Feather", "+4 hearts, slow falling and 10% less damage.", "primordial_core", "ectoplasm", "ectoplasm", "minecraft:feather"));

  static void init() {
    for (var a : ALL)
      Foundry.items.put(a.id, ITEMS.registerItem(a.id, p -> new Charm(p.stacksTo(1).rarity(a.id.equals("seraph_feather") ? Rarity.EPIC : Rarity.UNCOMMON), a)));
    var bus = NeoForge.EVENT_BUS;
    bus.addListener(Trinkets::tick);
    bus.addListener(Trinkets::incoming);
    bus.addListener(Trinkets::outgoing);
    bus.addListener(Trinkets::dealt);
    bus.addListener(Trinkets::tooltip);
  }

  static int slots(Player p) {
    int level = Web.level(p);
    return 2 + (level >= 30 ? 1 : 0) + (level >= 60 ? 1 : 0);
  }

  static List<String> worn(Player p) {
    var list = new ArrayList<String>();
    for (int i = 0; i < 4; i++) {
      String id = data(p).getStringOr("amulet" + i, "");
      if (!id.isEmpty()) list.add(id);
    }
    return list;
  }

  static boolean wears(Player p, String id) {
    return get(p, "path") != 0 && worn(p).contains(id);
  }

  static void store(Player p, List<String> list) {
    for (int i = 0; i < 4; i++) {
      if (i < list.size()) data(p).putString("amulet" + i, list.get(i));
      else data(p).remove("amulet" + i);
    }
  }

  static class Charm extends Item {
    final Amulet amulet;

    Charm(Properties p, Amulet a) {
      super(p);
      amulet = a;
    }

    @Override
    public InteractionResult use(Level level, Player user, InteractionHand hand) {
      if (!(user instanceof ServerPlayer p)) return InteractionResult.SUCCESS;
      var list = worn(p);
      if (p.isShiftKeyDown()) {
        say(p, "§6Amulets §7(" + list.size() + " / " + slots(p) + "): §f" + (list.isEmpty() ? "none" : String.join(", ", list.stream().map(id -> Foundry.item(id).getDefaultInstance().getHoverName().getString()).toList())));
        return InteractionResult.SUCCESS;
      }
      if (get(p, "path") == 0) {
        say(p, "§7Only a bound soul can attune an amulet.");
        return InteractionResult.FAIL;
      }
      if (list.contains(amulet.id)) {
        say(p, "§7You already wear a " + amulet.name + ".");
        return InteractionResult.FAIL;
      }
      if (list.size() >= slots(p)) {
        String old = list.removeFirst();
        Foundry.reward(p, Foundry.item(old));
        say(p, "§7" + Foundry.item(old).getDefaultInstance().getHoverName().getString() + " returns to your pack.");
      }
      list.add(amulet.id);
      store(p, list);
      Foundry.consume(p, p.getItemInHand(hand));
      if (p.isCreative()) p.getItemInHand(hand).shrink(1);
      p.level().playSound(null, p.blockPosition(), SoundEvents.AMETHYST_BLOCK_CHIME, SoundSource.PLAYERS, 1, .8f);
      p.level().sendParticles(ParticleTypes.ENCHANT, p.getX(), p.getY() + 1.2, p.getZ(), 30, .4, .5, .4, .5);
      say(p, "§6✦ " + amulet.name + " attuned §7• " + amulet.info);
      Deeds.award(p, "amulet");
      return InteractionResult.SUCCESS;
    }
  }

  static void tick(PlayerTickEvent.Post e) {
    if (!(e.getEntity() instanceof ServerPlayer p) || p.tickCount % 20 != 13) return;
    var add = AttributeModifier.Operation.ADD_VALUE;
    boolean night = !p.level().isBrightOutside();
    Bloodline.modifier(p, Attributes.ATTACK_DAMAGE, "amulet_pelt", wears(p, "pelt_totem") ? 1.5 : 0, add);
    Bloodline.modifier(p, Attributes.MOVEMENT_SPEED, "amulet_pelt_night", wears(p, "pelt_totem") && night ? .08 : 0, AttributeModifier.Operation.ADD_MULTIPLIED_BASE);
    Bloodline.modifier(p, Attributes.ARMOR, "amulet_bone", wears(p, "bone_ward") ? 4 : 0, add);
    Bloodline.modifier(p, Attributes.KNOCKBACK_RESISTANCE, "amulet_bone_kb", wears(p, "bone_ward") ? .1 : 0, add);
    float before = p.getMaxHealth();
    Bloodline.modifier(p, Attributes.MAX_HEALTH, "amulet_hearts", (wears(p, "wolfking_torc") ? 4 : 0) + (wears(p, "seraph_feather") ? 8 : 0), add);
    if (p.getMaxHealth() < before && p.getHealth() > p.getMaxHealth()) p.setHealth(p.getMaxHealth());
    if (wears(p, "ghostlight_locket")) buff(p, MobEffects.NIGHT_VISION, 400, 0);
    if (wears(p, "ember_heart")) buff(p, MobEffects.FIRE_RESISTANCE, 60, 0);
    if (wears(p, "seraph_feather") && !p.isShiftKeyDown()) buff(p, MobEffects.SLOW_FALLING, 30, 0);
    if (wears(p, "rimeheart_amulet")) p.setTicksFrozen(0);
  }

  static void incoming(LivingIncomingDamageEvent e) {
    if (!(e.getEntity() instanceof ServerPlayer p)) return;
    float amount = e.getAmount();
    var src = e.getSource().getEntity();
    if (wears(p, "grave_charm") && src instanceof LivingEntity a && a.is(net.minecraft.tags.EntityTypeTags.UNDEAD)) amount *= .75f;
    if (wears(p, "seraph_feather")) amount *= .9f;
    if (wears(p, "ghostlight_locket") && src != null && p.getRandom().nextInt(100) < 12) {
      p.level().sendParticles(ParticleTypes.CLOUD, p.getX(), p.getY() + 1, p.getZ(), 10, .3, .5, .3, .02);
      e.setCanceled(true);
      return;
    }
    if (wears(p, "rimeheart_amulet") && src instanceof LivingEntity a && a != p) buff(a, MobEffects.SLOWNESS, 60, 1);
    e.setAmount(amount);
  }

  static void outgoing(LivingIncomingDamageEvent e) {
    if (!(e.getSource().getEntity() instanceof ServerPlayer p)) return;
    var t = e.getEntity();
    if (wears(p, "zealots_seal") && (Alchemy.vampire(t) || Alchemy.werewolf(t))) e.setAmount(e.getAmount() * 1.25f);
    if (wears(p, "ember_heart") && e.getSource().getDirectEntity() == p) t.igniteForSeconds(3);
  }

  static void dealt(LivingDamageEvent.Post e) {
    if (e.getSource().getDirectEntity() instanceof ServerPlayer p && wears(p, "fang_pendant") && e.getNewDamage() > 0) p.heal(e.getNewDamage() * .06f);
  }

  /** Called by Noctis on a monster kill. */
  static void kill(ServerPlayer p) {
    if (wears(p, "wolfking_torc")) buff(p, MobEffects.SPEED, 60, 1);
  }

  static int capacity(Player p) {
    return wears(p, "blood_moon_pendant") ? 15 : 0;
  }

  static float gain(Player p) {
    return wears(p, "blood_moon_pendant") ? 1.2f : 1;
  }

  static float artCost(Player p) {
    return wears(p, "inquisitor_rosary") ? .85f : 1;
  }

  static void tooltip(ItemTooltipEvent e) {
    var id = Runes.key(e.getItemStack());
    for (var a : ALL)
      if (a.id.equals(id)) {
        e.getToolTip().add(Component.literal(a.info).withStyle(ChatFormatting.GRAY));
        e.getToolTip().add(Component.literal("Use to attune • Sneak-use to list").withStyle(ChatFormatting.DARK_GRAY));
      }
    for (var m : Spoils.MATERIALS)
      if (m[0].equals(id)) e.getToolTip().add(Component.literal("Material • amulets, alchemy and contracts").withStyle(ChatFormatting.DARK_GRAY));
  }
}
