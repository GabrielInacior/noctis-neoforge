package br.noctis;

import java.util.*;
import net.minecraft.core.registries.Registries;
import net.minecraft.resources.Identifier;
import net.minecraft.sounds.SoundEvent;
import net.neoforged.bus.api.IEventBus;
import net.neoforged.neoforge.registries.DeferredHolder;
import net.neoforged.neoforge.registries.DeferredRegister;

/**
 * Noctis' own sounds. Each id maps to assets/noctis/sounds/<path>.ogg through sounds.json,
 * written by tools/sounds.py, which synthesises them.
 */
final class Sounds {
  static final DeferredRegister<SoundEvent> REG = DeferredRegister.create(Registries.SOUND_EVENT, "noctis");
  static final Map<String, DeferredHolder<SoundEvent, SoundEvent>> ALL = new LinkedHashMap<>();
  static final String[] IDS = {
    // arts and weapons
    "art.blood_cast", "art.blood_impact", "art.bat_swarm", "art.mist", "art.howl", "art.roots",
    "art.holy_beam", "art.arcane", "art.shadowstep", "art.scythe", "art.gunshot", "art.shotgun",
    "art.reload", "art.trap", "art.bomb", "art.transform_vampire", "art.transform_wolf",
    "art.transform_hunter",
    // bosses
    "boss.spawn", "boss.telegraph", "boss.slam", "boss.roar", "boss.hurt", "boss.death",
    "boss.seraph_choir", "boss.ward_break", "boss.drain",
    // the gate, rites and alchemy
    "gate.open", "gate.heartbeat", "gate.ambient", "gate.travel", "rite.chant", "rite.complete",
    "alchemy.brew", "alchemy.bubble", "basin.fill", "level.up",
    // Gehena ambience
    "ambient.gehena", "ambient.blood_sea", "ambient.frost", "ambient.ember", "ambient.caverns",
    "music.gehena"
  };

  static void init(IEventBus bus) {
    for (String id : IDS)
      ALL.put(id, REG.register(id, () -> SoundEvent.createVariableRangeEvent(Identifier.fromNamespaceAndPath("noctis", id))));
    REG.register(bus);
  }

  static SoundEvent get(String id) {
    return ALL.get(id).get();
  }
}
