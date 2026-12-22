package br.noctis;

import java.util.List;
import net.minecraft.core.component.DataComponents;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.Identifier;
import net.minecraft.world.entity.EquipmentSlotGroup;
import net.minecraft.world.entity.ai.attributes.AttributeModifier;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.component.CustomData;
import net.neoforged.neoforge.common.NeoForge;
import net.neoforged.neoforge.event.AnvilUpdateEvent;
import net.neoforged.neoforge.event.ItemAttributeModifierEvent;
import net.neoforged.neoforge.event.entity.player.ItemTooltipEvent;

/**
 * Tempering (docs/GEAR.md "Tempering"): the upgrade path of the plain gear toward the bloodline tiers. A Temper Core, made from an upgrade
 * template, the ingots of a realm ore and a boss drop, is worked into a plain tool or armour piece on the anvil, keeping its enchantments, name
 * and wear. Three stages, taken in order (Ascendant, Exalted, Eternal), each adding to the piece and each tier from II on opening a rune
 * socket. The stage is one number in the item's custom data, so it survives everything the item survives.
 */
final class Temper {
  private Temper() {}

  static final String KEY = "noctis_temper";
  static final String[] CORES = {"ascendant_temper_core", "exalted_temper_core", "eternal_temper_core"};
  static final int[] LEVELS = {3, 6, 10};
  /** Per stage: armour points, toughness and health of an armour piece; attack damage of a tool. */
  static final double ARMOR = 1, TOUGHNESS = .5, HEALTH = 1, DAMAGE = 1;

  static void register() {
    for (String id : CORES) Foundry.items.put(id, Noctis.ITEMS.registerSimpleItem(id, p -> id.startsWith("eternal") ? p.fireResistant() : p));
  }

  static void init() {
    var bus = NeoForge.EVENT_BUS;
    bus.addListener(Temper::anvil);
    bus.addListener(Temper::attributes);
    bus.addListener(Temper::tooltip);
  }

  static int stage(ItemStack s) {
    if (s.isEmpty()) return 0;
    var data = s.get(DataComponents.CUSTOM_DATA);
    return data == null ? 0 : Math.clamp(data.copyTag().getIntOr(KEY, 0), 0, 3);
  }

  /** Rune sockets the temper opens: none at stage I, one at II, two at III. */
  static int sockets(ItemStack s) {
    return Math.max(0, stage(s) - 1);
  }

  /** The stage this core gives, 0 for anything else. */
  static int core(ItemStack s) {
    if (s.isEmpty()) return 0;
    var id = Runes.key(s);
    for (int i = 0; i < 3; i++) if (CORES[i].equals(id)) return i + 1;
    return 0;
  }

  /** The tempered copy, or empty when this core cannot work this piece. */
  static ItemStack apply(ItemStack piece, ItemStack core) {
    int to = core(core);
    if (to == 0 || piece.isEmpty() || piece.getCount() != 1 || Gear.info(piece) == null || stage(piece) != to - 1) return ItemStack.EMPTY;
    var out = piece.copy();
    CustomData.update(DataComponents.CUSTOM_DATA, out, t -> t.putInt(KEY, to));
    return out;
  }

  static void anvil(AnvilUpdateEvent e) {
    var out = apply(e.getLeft(), e.getRight());
    if (out.isEmpty()) return;
    e.setOutput(out);
    e.setXpCost(LEVELS[core(e.getRight()) - 1]);
    e.setMaterialCost(1);
  }

  static void attributes(ItemAttributeModifierEvent e) {
    int st = stage(e.getItemStack());
    if (st == 0) return;
    var i = Gear.info(e.getItemStack());
    if (i == null) return;
    if (i.armor() != null) {
      var slot = EquipmentSlotGroup.bySlot(i.part().getSlot());
      var part = i.part().getName();
      e.addModifier(Attributes.ARMOR, mod("temper_armor_" + part, ARMOR * st), slot);
      e.addModifier(Attributes.ARMOR_TOUGHNESS, mod("temper_tough_" + part, TOUGHNESS * st), slot);
      e.addModifier(Attributes.MAX_HEALTH, mod("temper_health_" + part, HEALTH * st), slot);
    } else e.addModifier(Attributes.ATTACK_DAMAGE, mod("temper_damage", DAMAGE * st), EquipmentSlotGroup.MAINHAND);
  }

  private static AttributeModifier mod(String id, double v) {
    return new AttributeModifier(Identifier.fromNamespaceAndPath("noctis", id), v, AttributeModifier.Operation.ADD_VALUE);
  }

  static void tooltip(ItemTooltipEvent e) {
    int st = stage(e.getItemStack());
    if (st > 0) e.getToolTip().addAll(lines(st));
  }

  static List<Component> lines(int stage) {
    return List.of(T.tr("§6Tempered %s", ProgData.roman(stage)));
  }
}
