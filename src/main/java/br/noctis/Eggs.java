package br.noctis;

import static br.noctis.Noctis.*;

import java.util.ArrayList;
import java.util.List;
import java.util.function.Supplier;
import net.minecraft.core.component.DataComponents;
import net.minecraft.core.registries.Registries;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.network.chat.Component;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.item.CreativeModeTab;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.SpawnEggItem;
import net.minecraft.world.item.component.TypedEntityData;
import net.neoforged.bus.api.IEventBus;
import net.neoforged.neoforge.event.ModifyDefaultComponentsEvent;
import net.neoforged.neoforge.registries.DeferredHolder;
import net.neoforged.neoforge.registries.DeferredRegister;

/**
 * Spawn eggs for every Noctis creature, in their own creative tab: each monster, each boss (the
 * boss kind travels in the egg's entity data) and the people of each faction. The entity is set
 * on the egg once all registries exist, so the order of registration does not matter.
 */
final class Eggs {
  /** One egg: its item id, the entity it spawns, the extra entity data, and its two colours. */
  record Egg(String id, Supplier<? extends EntityType<?>> type, CompoundTag data, int base, int spots) {}

  static final List<Egg> ALL = new ArrayList<>();
  static final List<DeferredHolder<Item, Item>> ITEMS_OUT = new ArrayList<>();

  static void init(IEventBus bus) {
    for (int i = 0; i < Fiends.KINDS.length; i++) {
      var k = Fiends.KINDS[i];
      ALL.add(new Egg(k.id() + "_spawn_egg", Fiends.HOLDERS.get(i), new CompoundTag(), k.color(), darker(k.color())));
    }
    String[] bossIds = {"hollow_seraph", "countess_maren", "hrodulf", "grandmaster_aldric", "gorged_one", "fenrath", "kael", "vharn", "nyx", "jarl_bjarnulf", "baba_rada", "mother_naamah", "steinar_unpaid", "oona_who_answers", "dagan_the_lean", "hesper_rootbound", "dorcas_reed", "magister_quell", "mister_lamb"};
    for (int i = 0; i < Dread.KINDS.length; i++) {
      var tag = new CompoundTag();
      tag.putInt("DreadKind", i);
      String id = i < bossIds.length ? bossIds[i] : "boss_" + i;
      ALL.add(new Egg(id + "_spawn_egg", Dread.BOSS, tag, Dread.KINDS[i].hue(), 0x1a0f1c));
    }
    int[] factionHue = {0xb0102a, 0x7fd4ff, 0xffd84a, 0x8a2050, 0xcfd6e8, 0xff7a2a, 0x8a8a8a, 0xe0b050, 0x2f6bb8};
    for (int f = 0; f < Denizens.FACTIONS.length; f++) {
      var tag = new CompoundTag();
      tag.putInt("Faction", f);
      tag.putInt("Role", 0);
      tag.putInt("Rank", 1);
      ALL.add(new Egg(Denizens.FACTIONS[f].id() + "_folk_spawn_egg", Denizens.DENIZEN, tag, factionHue[f % factionHue.length], 0xe8d8c0));
    }
    for (var egg : ALL) ITEMS_OUT.add(ITEMS.registerItem(egg.id(), SpawnEggItem::new, p -> p));
    bus.addListener(Eggs::components);
    var tabs = DeferredRegister.create(Registries.CREATIVE_MODE_TAB, "noctis");
    tabs.register("creatures", () -> CreativeModeTab.builder()
        .title(T.tr("Noctis • Creatures"))
        .icon(() -> ITEMS_OUT.getFirst().get().getDefaultInstance())
        .displayItems((params, out) -> ITEMS_OUT.forEach(h -> out.accept(h.get())))
        .build());
    tabs.register(bus);
  }

  static int darker(int c) {
    return ((c >> 16 & 255) * 2 / 5) << 16 | ((c >> 8 & 255) * 2 / 5) << 8 | (c & 255) * 2 / 5;
  }

  /** Every egg learns which entity it hatches once the entity types are registered. */
  static void components(ModifyDefaultComponentsEvent e) {
    for (int i = 0; i < ALL.size(); i++) {
      var egg = ALL.get(i);
      e.modify(ITEMS_OUT.get(i).get(), b -> b.set(DataComponents.ENTITY_DATA, TypedEntityData.of(egg.type().get(), egg.data().copy())));
    }
  }
}
