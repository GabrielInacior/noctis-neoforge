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
    "music.gehena",
    // creatures: six voices, each with an ambient call, a hurt cry and a death
    "fiend.growl.ambient", "fiend.growl.hurt", "fiend.growl.death",
    "fiend.moan.ambient", "fiend.moan.hurt", "fiend.moan.death",
    "fiend.rattle.ambient", "fiend.rattle.hurt", "fiend.rattle.death",
    "fiend.hiss.ambient", "fiend.hiss.hurt", "fiend.hiss.death",
    "fiend.wail.ambient", "fiend.wail.hurt", "fiend.wail.death",
    "fiend.screech.ambient", "fiend.screech.hurt", "fiend.screech.death",
    // the Hall of Oaths and the interface
    // the people: townsfolk voices and clan guard voices
    "npc.vampire.ambient", "npc.vampire.hurt", "npc.vampire.death", "npc.vampire.yes", "npc.vampire.no", "guard.vampire.ambient", "guard.vampire.hurt", "guard.vampire.death", "npc.wolf.ambient", "npc.wolf.hurt", "npc.wolf.death", "npc.wolf.yes", "npc.wolf.no", "guard.wolf.ambient", "guard.wolf.hurt", "guard.wolf.death", "npc.hunter.ambient", "npc.hunter.hurt", "npc.hunter.death", "npc.hunter.yes", "npc.hunter.no", "guard.hunter.ambient", "guard.hunter.hurt", "guard.hunter.death",
    "hall.enter", "hall.swear", "hall.altar", "hall.return", "ui.web_take", "ui.art_equip", "ui.refuse",
    // Bjornheim Hold: bear arts and forms, the Norse folk and Jarl Bjarnulf (tools/sounds.py)
    "art.bear_roar", "art.war_horn", "art.rune_cast", "art.transform_bear", "art.axe_swing", "art.axe_hit", "art.shield_wall", "art.thunder_strike", "art.mead",
    "form.bear.idle", "form.bear.growl", "form.bear.hurt", "form.bear.death", "form.bear.step", "form.bear.roar",
    "npc.norse.ambient", "npc.norse.hurt", "npc.norse.death", "npc.norse.yes", "npc.norse.no",
    "lord.9.spawn", "lord.9.ambient", "lord.9.hurt", "lord.9.death", "lord.9.warning"
  };

  static void init(IEventBus bus) {
    for (String id : IDS)
      ALL.put(id, REG.register(id, () -> SoundEvent.createVariableRangeEvent(Identifier.fromNamespaceAndPath("noctis", id))));
    for(String id:SoundSet.IDS)
      ALL.put(id,REG.register(id,()->SoundEvent.createVariableRangeEvent(Identifier.fromNamespaceAndPath("noctis",id))));
    REG.register(bus);
  }

  private static final java.util.Set<String> WARNED = new java.util.HashSet<>();

  /** A sound by id. An unknown id falls back to a generic cast sound (and logs once) instead of crashing the server tick. */
  static SoundEvent get(String id) {
    var h = ALL.get(id);
    if (h == null) {
      if (WARNED.add(id)) System.err.println("[noctis] Unknown sound id " + id);
      h = ALL.get("art.shadowstep");
    }
    return h.get();
  }
}
