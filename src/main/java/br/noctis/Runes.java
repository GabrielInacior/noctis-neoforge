package br.noctis;

import static br.noctis.Noctis.*;

import com.mojang.serialization.Codec;
import java.util.*;
import java.util.function.Supplier;
import net.minecraft.ChatFormatting;
import net.minecraft.core.Holder;
import net.minecraft.core.component.DataComponentType;
import net.minecraft.core.component.DataComponents;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.core.registries.Registries;
import net.minecraft.network.chat.Component;
import net.minecraft.network.codec.ByteBufCodecs;
import net.minecraft.resources.Identifier;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.InteractionResult;
import net.minecraft.world.effect.MobEffects;
import net.minecraft.world.entity.*;
import net.minecraft.world.entity.ai.attributes.*;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.*;
import net.minecraft.world.item.component.CustomModelData;
import net.neoforged.bus.api.IEventBus;
import net.neoforged.neoforge.common.NeoForge;
import net.neoforged.neoforge.event.ItemAttributeModifierEvent;
import net.neoforged.neoforge.event.entity.living.LivingDamageEvent;
import net.neoforged.neoforge.event.entity.living.LivingIncomingDamageEvent;
import net.neoforged.neoforge.event.entity.player.ItemTooltipEvent;
import net.neoforged.neoforge.event.entity.player.PlayerInteractEvent;
import net.neoforged.neoforge.registries.DeferredRegister;

/**
 * Runes and sockets. A socketed stack stores the rune indices in the {@code noctis:runes}
 * component. Attribute runes are applied through the attribute event, combat runes through damage
 * events, and the item model reads custom model data to draw one tinted gem per filled socket.
 */
final class Runes {
  static final String[] IDS = {
    "vitae", "fang", "aegis", "gale", "leech", "ember", "rime", "thorn", "umbra", "haste", "ward",
    "fortune", "sanguis", "lupus", "sol"
  };
  static final String[] NAMES = {
    "Vitae", "Fang", "Aegis", "Gale", "Leech", "Ember", "Rime", "Thorn", "Umbra", "Haste", "Ward",
    "Fortune", "Sanguis", "Lupus", "Sol"
  };
  static final String[] EFFECT = {
    "+2 Max Health",
    "+1 Attack Damage",
    "+1.5 Armor",
    "+3% Speed",
    "Weapon: heal 8% of damage dealt. Armor: +1 HP per kill",
    "Weapon: ignite for 3s. Armor: burn attackers",
    "Weapon: slow for 2s. Armor: chill attackers",
    "Weapon: wither for 3s. Armor: reflect 15% damage",
    "+8 energy capacity",
    "+6% Attack Speed",
    "+1 Armor Toughness, +5% Knockback Resistance",
    "+1 Luck, more Blood Vials from kills",
    "Vampire only: +5 Blood per melee kill, +1 HP per hit",
    "Werewolf only: +2 damage in darkness",
    "Hunter only: +25% damage to monsters, sets them alight"
  };
  static final int[] COLOR = {
    0xe0354f, 0xd9d2c0, 0x8fa3b8, 0x9fe8c8, 0xa01a5c, 0xff8a1e, 0x7fd4ff, 0x4fae4a, 0x8f58e8,
    0xffd84a, 0x5a78c8, 0x58e0a0, 0xff2c50, 0x9adfff, 0xffe27a
  };
  static final int VITAE = 0,
      FANG = 1,
      AEGIS = 2,
      GALE = 3,
      LEECH = 4,
      EMBER = 5,
      RIME = 6,
      THORN = 7,
      UMBRA = 8,
      HASTE = 9,
      WARD = 10,
      FORTUNE = 11,
      SANGUIS = 12,
      LUPUS = 13,
      SOL = 14;

  static final DeferredRegister.DataComponents COMPONENTS =
      DeferredRegister.createDataComponents(Registries.DATA_COMPONENT_TYPE, "noctis");
  static final Supplier<DataComponentType<List<Integer>>> RUNES =
      COMPONENTS.registerComponentType(
          "runes",
          b ->
              b.persistent(Codec.INT.listOf())
                  .networkSynchronized(ByteBufCodecs.VAR_INT.apply(ByteBufCodecs.list())));
  /** Socket count by item id, filled by Foundry and Bloodline while they register gear. */
  static final Map<String, Integer> SOCKETS = new HashMap<>();

  static void init(IEventBus bus) {
    COMPONENTS.register(bus);
    Foundry.items.put("blank_rune", ITEMS.registerSimpleItem("blank_rune", p -> p));
    for (String id : IDS)
      Foundry.items.put(
          "rune_" + id, ITEMS.registerSimpleItem("rune_" + id, p -> p.stacksTo(16)));
    var events = NeoForge.EVENT_BUS;
    events.addListener(Runes::attributes);
    events.addListener(Runes::strike);
    events.addListener(Runes::struck);
    events.addListener(Runes::forge);
    events.addListener(Runes::tooltip);
  }

  static String key(ItemStack stack) {
    return stack.getItem().builtInRegistryHolder().key().identifier().getPath();
  }

  static int sockets(ItemStack stack) {
    return stack.isEmpty() ? 0 : SOCKETS.getOrDefault(key(stack), 0);
  }

  static List<Integer> runes(ItemStack stack) {
    var list = stack.isEmpty() ? null : stack.get(RUNES.get());
    return list == null ? List.of() : list;
  }

  static int rune(ItemStack stack) {
    String id = stack.isEmpty() ? "" : key(stack);
    if (!id.startsWith("rune_")) return -1;
    return Arrays.asList(IDS).indexOf(id.substring(5));
  }

  static void set(ItemStack stack, List<Integer> list) {
    if (list.isEmpty()) {
      stack.remove(RUNES.get());
      stack.remove(DataComponents.CUSTOM_MODEL_DATA);
      return;
    }
    stack.set(RUNES.get(), List.copyOf(list));
    var flags = new ArrayList<Boolean>();
    var colors = new ArrayList<Integer>();
    for (int r : list) {
      flags.add(true);
      colors.add(0xff000000 | COLOR[r]);
    }
    stack.set(
        DataComponents.CUSTOM_MODEL_DATA,
        new CustomModelData(List.of(), flags, List.of(), colors));
  }

  /** Counts one rune across the main hand and worn armor of an entity. */
  static int count(LivingEntity e, int rune) {
    int n = 0;
    for (var slot :
        new EquipmentSlot[] {
          EquipmentSlot.MAINHAND,
          EquipmentSlot.HEAD,
          EquipmentSlot.CHEST,
          EquipmentSlot.LEGS,
          EquipmentSlot.FEET
        }) for (int r : runes(e.getItemBySlot(slot))) if (r == rune) n++;
    return n;
  }

  static int worn(LivingEntity e, int rune) {
    return count(e, rune) - held(e, rune);
  }

  static int held(LivingEntity e, int rune) {
    int n = 0;
    for (int r : runes(e.getMainHandItem())) if (r == rune) n++;
    return n;
  }

  static void attributes(ItemAttributeModifierEvent e) {
    var stack = e.getItemStack();
    var list = runes(stack);
    if (list.isEmpty()) return;
    var equip = stack.get(DataComponents.EQUIPPABLE);
    var slot = equip == null ? EquipmentSlot.MAINHAND : equip.slot();
    var group = EquipmentSlotGroup.bySlot(slot);
    for (int i = 0; i < list.size(); i++) {
      int r = list.get(i);
      String id = "rune_" + slot.getName() + "_" + i;
      switch (r) {
        case VITAE -> add(e, Attributes.MAX_HEALTH, id, 2, group);
        case FANG -> add(e, Attributes.ATTACK_DAMAGE, id, 1, group);
        case AEGIS -> add(e, Attributes.ARMOR, id, 1.5, group);
        case GALE ->
            e.addModifier(
                Attributes.MOVEMENT_SPEED,
                new AttributeModifier(
                    Identifier.fromNamespaceAndPath("noctis", id),
                    .03,
                    AttributeModifier.Operation.ADD_MULTIPLIED_BASE),
                group);
        case HASTE ->
            e.addModifier(
                Attributes.ATTACK_SPEED,
                new AttributeModifier(
                    Identifier.fromNamespaceAndPath("noctis", id),
                    .06,
                    AttributeModifier.Operation.ADD_MULTIPLIED_BASE),
                group);
        case WARD -> {
          add(e, Attributes.ARMOR_TOUGHNESS, id, 1, group);
          add(e, Attributes.KNOCKBACK_RESISTANCE, id + "k", .05, group);
        }
        case FORTUNE -> add(e, Attributes.LUCK, id, 1, group);
        default -> {}
      }
    }
  }

  static void add(
      ItemAttributeModifierEvent e,
      Holder<Attribute> attribute,
      String id,
      double value,
      EquipmentSlotGroup group) {
    e.addModifier(
        attribute,
        new AttributeModifier(
            Identifier.fromNamespaceAndPath("noctis", id),
            value,
            AttributeModifier.Operation.ADD_VALUE),
        group);
  }

  /** Weapon runes of the attacker and clan runes that scale outgoing damage. */
  static void strike(LivingIncomingDamageEvent e) {
    if (!(e.getSource().getDirectEntity() instanceof LivingEntity attacker)
        || attacker.level().isClientSide()) return;
    var target = e.getEntity();
    int path = attacker instanceof ServerPlayer p ? get(p, "path") : 0;
    if (held(attacker, EMBER) > 0) target.igniteForSeconds(3);
    if (held(attacker, RIME) > 0) buff(target, MobEffects.SLOWNESS, 40, 1);
    if (held(attacker, THORN) > 0) buff(target, MobEffects.WITHER, 60, 0);
    float scale = 1;
    if (path == 2 && !attacker.level().isBrightOutside())
      e.setAmount(e.getAmount() + 2 * count(attacker, LUPUS));
    if (path == 3 && target instanceof net.minecraft.world.entity.monster.Monster) {
      int sol = count(attacker, SOL);
      if (sol > 0) {
        scale += .25f * sol;
        target.igniteForSeconds(2);
      }
    }
    if (path == 1 && attacker instanceof ServerPlayer p && count(attacker, SANGUIS) > 0)
      p.heal(count(attacker, SANGUIS));
    if (scale != 1) e.setAmount(e.getAmount() * scale);
  }

  /** Lifesteal for the attacker and reactive armor runes for the victim. */
  static void struck(LivingDamageEvent.Post e) {
    var victim = e.getEntity();
    if (victim.level().isClientSide() || e.getNewDamage() <= 0) return;
    if (e.getSource().getDirectEntity() instanceof LivingEntity attacker && attacker != victim) {
      int leech = held(attacker, LEECH);
      if (leech > 0) attacker.heal(e.getNewDamage() * .08f * leech);
      if (worn(victim, EMBER) > 0) attacker.igniteForSeconds(2 * worn(victim, EMBER));
      if (worn(victim, RIME) > 0) buff(attacker, MobEffects.SLOWNESS, 40, worn(victim, RIME) - 1);
      int thorn = worn(victim, THORN);
      if (thorn > 0 && victim.level() instanceof net.minecraft.server.level.ServerLevel l)
        attacker.hurtServer(
            l, victim.damageSources().thorns(victim), Math.max(1, e.getNewDamage() * .15f * thorn));
    }
  }

  /** Called by Noctis when a bound player kills a monster. */
  static void kill(ServerPlayer p) {
    int leech = worn(p, LEECH);
    if (leech > 0) p.heal(leech);
    if (get(p, "path") == 1) gain(p, 5 * count(p, SANGUIS));
    if (p.getRandom().nextInt(20) < count(p, FORTUNE)) Foundry.reward(p, Foundry.item("blood_vial"));
  }

  static void forge(PlayerInteractEvent.RightClickBlock e) {
    var l = e.getLevel();
    var pos = e.getPos();
    if (l.getBlockState(pos).getBlock().asItem() != Foundry.item("runeforge")) return;
    if (e.getEntity().isShiftKeyDown() || e.getHand() != InteractionHand.MAIN_HAND) return;
    e.setCanceled(true);
    e.setCancellationResult(InteractionResult.SUCCESS);
    if (!(e.getEntity() instanceof ServerPlayer p)) return;
    var gear = p.getMainHandItem();
    var off = p.getOffhandItem();
    int max = sockets(gear);
    if (max == 0) {
      say(p, "§7Hold socketed clan gear. Offhand: a rune to set, or flint to pry one loose.");
      return;
    }
    var list = new ArrayList<>(runes(gear));
    int rune = rune(off);
    if (rune >= 0) {
      if (list.size() >= max) {
        say(p, "§7Every socket is filled. Use flint to pry a rune loose.");
        return;
      }
      list.add(rune);
      set(gear, list);
      Foundry.consume(p, off);
      say(p, "§d◆ Rune of " + NAMES[rune] + " set • " + list.size() + " / " + max);
      Deeds.award(p, "rune");
    } else if (off.is(Items.FLINT) && !list.isEmpty()) {
      int out = list.removeLast();
      set(gear, list);
      Foundry.consume(p, off);
      Foundry.reward(p, Foundry.item("rune_" + IDS[out]));
      say(p, "§7Rune of " + NAMES[out] + " pried loose.");
    } else {
      say(p, "§7Sockets " + list.size() + " / " + max + " • Offhand: a rune, or flint to remove.");
      return;
    }
    l.playSound(null, pos, SoundEvents.SMITHING_TABLE_USE, SoundSource.BLOCKS, 1, 1.2f);
    if (l instanceof net.minecraft.server.level.ServerLevel s)
      s.sendParticles(
          ParticleTypes.ENCHANT, pos.getX() + .5, pos.getY() + 1.1, pos.getZ() + .5, 40, .4, .4,
          .4, .6);
  }

  static void tooltip(ItemTooltipEvent e) {
    var stack = e.getItemStack();
    var tip = e.getToolTip();
    int rune = rune(stack);
    if (rune >= 0) {
      tip.add(Component.literal(EFFECT[rune]).withColor(COLOR[rune]));
      tip.add(Component.literal("Set at a Runeforge").withStyle(ChatFormatting.DARK_GRAY));
      return;
    }
    int max = sockets(stack);
    if (max == 0) return;
    var list = runes(stack);
    for (int i = 0; i < max; i++) {
      if (i < list.size()) {
        int r = list.get(i);
        tip.add(Component.literal("◆ " + NAMES[r] + "  ").withColor(COLOR[r])
            .append(Component.literal(EFFECT[r]).withStyle(ChatFormatting.GRAY)));
      } else tip.add(Component.literal("◇ Empty socket").withStyle(ChatFormatting.DARK_GRAY));
    }
  }

  static Player owner(LivingEntity e) {
    return e instanceof Player p ? p : null;
  }
}
