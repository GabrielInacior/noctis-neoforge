package br.noctis;

import java.util.function.Consumer;
import net.minecraft.core.registries.Registries;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.Identifier;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.tags.TagKey;
import net.minecraft.world.effect.MobEffect;
import net.minecraft.world.effect.MobEffectCategory;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Rarity;
import net.minecraft.world.item.TooltipFlag;
import net.minecraft.world.item.component.TooltipDisplay;
import net.neoforged.bus.api.IEventBus;
import net.neoforged.neoforge.common.NeoForge;
import net.neoforged.neoforge.event.tick.PlayerTickEvent;
import net.neoforged.neoforge.registries.DeferredHolder;
import net.neoforged.neoforge.registries.DeferredRegister;

/**
 * The Hollow Mist. Gehena is wrapped in a mist that only the blood of its masters pierces.
 *
 * <ul>
 *   <li>Vampires see Gehena as it is: no mist at all.
 *   <li>Werewolves smell their way through it: a medium mist, a stone's throw of sight.
 *   <li>Mortals and hunters are nearly blind: a dense mist, a few steps of sight.
 *   <li>Anyone carrying a Veilglass Lens (any item of the {@code noctis:mistward} tag) sees clearly.
 * </ul>
 *
 * The lens is the first real gate to the late game for a hunter: it is made from an Eye of Ender, so it
 * needs the End. The mist itself is drawn on the client ({@link SkyClient}); the server's whole job is a
 * hidden effect that tells the client the player is warded, which the game already syncs.
 */
final class Mist {
  static final DeferredRegister<MobEffect> EFFECTS = DeferredRegister.create(Registries.MOB_EFFECT, "noctis");
  static final DeferredHolder<MobEffect, MobEffect> WARD = EFFECTS.register("mistward", () -> new Ward());
  static final TagKey<Item> WARDS = TagKey.create(Registries.ITEM, Identifier.fromNamespaceAndPath("noctis", "mistward"));
  static final String LENS = "veilglass_lens";

  static void init(IEventBus bus) {
    EFFECTS.register(bus);
    Foundry.items.put(LENS, Noctis.ITEMS.registerItem(LENS, p -> new Lens(p.stacksTo(1).rarity(Rarity.RARE).fireResistant())));
    NeoForge.EVENT_BUS.addListener(net.neoforged.neoforge.event.tick.PlayerTickEvent.Post.class, Perf.w("Mist.tick", Mist::tick));
  }

  /** True if the player carries anything that clears the mist. */
  static boolean warded(ServerPlayer p) {
    return p.getInventory().contains(s -> s.is(WARDS));
  }

  static void tick(PlayerTickEvent.Post e) {
    if (!(e.getEntity() instanceof ServerPlayer p) || p.tickCount % 20 != 7) return;
    if (!p.level().dimension().equals(Gehena.KEY) || !warded(p)) return;
    // Ambient and invisible: no icon, no particles. It exists only so the client knows.
    p.addEffect(new MobEffectInstance(WARD, 70, 0, true, false, false));
  }

  static final class Ward extends MobEffect {
    Ward() {
      super(MobEffectCategory.BENEFICIAL, 0x7c1026);
    }
  }

  static final class Lens extends Item {
    Lens(Properties p) {
      super(p);
    }

    @Override
    public void appendHoverText(ItemStack stack, Item.TooltipContext ctx, TooltipDisplay display, Consumer<Component> out, TooltipFlag flag) {
      out.accept(T.tr("§7Carry it in your inventory."));
      out.accept(T.tr("§7Clears the Hollow Mist of Gehena."));
      out.accept(T.tr("§8Vampires never need it. Werewolves see a little without it."));
    }
  }
}
