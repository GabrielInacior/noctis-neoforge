package br.noctis;

import static br.noctis.Noctis.*;

import java.util.Map;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.entity.EquipmentSlot;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ItemStack;
import net.neoforged.neoforge.common.NeoForge;
import net.neoforged.neoforge.event.entity.living.LivingEntityUseItemEvent;
import net.neoforged.neoforge.event.entity.living.LivingEquipmentChangeEvent;
import net.neoforged.neoforge.event.entity.living.LivingIncomingDamageEvent;
import net.neoforged.neoforge.event.entity.player.PlayerInteractEvent;

/**
 * Faction gear belongs to its pact: a vampire cannot wear or wield hunter or werewolf gear, and so
 * on. Bloodline sets, blades and signature weapons follow their bloodline's pact; the Armory's
 * weapons are assigned by craft (scythes to vampires, bows to werewolves, firearms and crossbows to
 * hunters). Armour of another pact slides off into the inventory, other pacts' weapons deal no
 * damage and cannot be used.
 */
final class Exclusive {
  static final String[] NAMES = {"", T.n("Vampire"), T.n("Werewolf"), T.n("Hunter")};

  static final Map<String, Integer> ARMORY = Map.ofEntries(
      Map.entry("reaper_scythe", 1), Map.entry("sanguine_scythe", 1), Map.entry("gehenite_reaper", 1), Map.entry("last_night", 1),
      Map.entry("vesper_aegis", 1), Map.entry("eclipse_ward", 1),
      Map.entry("bone_recurve", 2), Map.entry("yew_longbow", 2), Map.entry("gehenite_warbow", 2), Map.entry("starfall_bow", 2),
      Map.entry("wolfhide_buckler", 2), Map.entry("skald_roundshield", 2), Map.entry("gehenite_bulwark", 2),
      Map.entry("double_barrel", 3), Map.entry("dragonmouth", 3), Map.entry("eclipse_handcannon", 3), Map.entry("ember_pistol", 3),
      Map.entry("flintlock_pistol", 3), Map.entry("pepperbox_revolver", 3), Map.entry("hunters_crossbow", 3), Map.entry("repeating_crossbow", 3),
      Map.entry("gehenite_arbalest", 3), Map.entry("dawn_pavise", 3), Map.entry("silver_brand", 3), Map.entry("blunderbuss", 3));

  /** Pact of other modules' items (accessories register theirs here). */
  static final Map<String, Integer> EXTRA = new java.util.HashMap<>();

  /** The pact an item belongs to, or 0 if anyone may use it. */
  static int pactOf(ItemStack stack) {
    if (stack.isEmpty()) return 0;
    var key = net.minecraft.core.registries.BuiltInRegistries.ITEM.getKey(stack.getItem());
    if (!"noctis".equals(key.getNamespace())) return 0;
    Integer armory = ARMORY.get(key.getPath());
    if (armory != null) return armory;
    Integer extra = EXTRA.get(key.getPath());
    if (extra != null && extra != 0) return extra;
    int line = Bloodline.lineOf(stack);
    return line >= 0 ? Bloodline.pact(line) : 0;
  }

  static boolean allowed(Player p, ItemStack stack) {
    int pact = pactOf(stack);
    // Creative players are builders and testers: they may hold anything.
    return pact == 0 || p.isCreative() || get(p, "path") == pact;
  }

  static void init() {
    var bus = NeoForge.EVENT_BUS;
    bus.addListener(Exclusive::equip);
    bus.addListener(Exclusive::strike);
    bus.addListener(Exclusive::use);
    bus.addListener(Exclusive::draw);
  }

  static void warn(ServerPlayer p, ItemStack stack) {
    if (active(p, "exclusiveWarn")) return;
    data(p).putLong("exclusiveWarn", now(p) + 60);
    p.level().playSound(null, p.blockPosition(), Sounds.get("ui.refuse"), net.minecraft.sounds.SoundSource.PLAYERS, .7f, 1);
    say(p, T.tr("§c%s answers only to the %s pact.", stack.getHoverName(), T.tr(NAMES[pactOf(stack)])));
  }

  /** Armour of another pact slides off into the inventory (or drops if it is full). */
  static void equip(LivingEquipmentChangeEvent e) {
    if (!(e.getEntity() instanceof ServerPlayer p) || e.getSlot().getType() != EquipmentSlot.Type.HUMANOID_ARMOR) return;
    var stack = e.getTo();
    if (allowed(p, stack)) return;
    warn(p, stack);
    var off = stack.copy();
    p.setItemSlot(e.getSlot(), ItemStack.EMPTY);
    if (!p.getInventory().add(off)) p.drop(off, false);
  }

  /** Other pacts' weapons strike for nothing. */
  static void strike(LivingIncomingDamageEvent e) {
    if (!(e.getSource().getEntity() instanceof ServerPlayer p) || e.getSource().getDirectEntity() != p) return;
    var held = p.getMainHandItem();
    if (allowed(p, held)) return;
    warn(p, held);
    e.setCanceled(true);
  }

  /** Signature arts, guns and shields of another pact refuse to work. */
  static void use(PlayerInteractEvent.RightClickItem e) {
    if (!(e.getEntity() instanceof ServerPlayer p) || allowed(p, e.getItemStack())) return;
    warn(p, e.getItemStack());
    e.setCanceled(true);
  }

  /** Bows and crossbows of another pact cannot be drawn (client and server agree). */
  static void draw(LivingEntityUseItemEvent.Start e) {
    if (e.getEntity() instanceof Player p && !allowed(p, e.getItem())) e.setCanceled(true);
  }
}
