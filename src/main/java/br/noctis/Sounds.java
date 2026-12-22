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
    "lord.9.spawn", "lord.9.ambient", "lord.9.hurt", "lord.9.death", "lord.9.warning",
    "lord.10.spawn", "lord.10.ambient", "lord.10.hurt", "lord.10.death", "lord.10.warning",
    "lord.11.spawn", "lord.11.ambient", "lord.11.hurt", "lord.11.death", "lord.11.warning",
    "lord.12.spawn", "lord.12.ambient", "lord.12.hurt", "lord.12.death", "lord.12.warning",
    "lord.13.spawn", "lord.13.ambient", "lord.13.hurt", "lord.13.death", "lord.13.warning",
    "lord.14.spawn", "lord.14.ambient", "lord.14.hurt", "lord.14.death", "lord.14.warning",
    "lord.15.spawn", "lord.15.ambient", "lord.15.hurt", "lord.15.death", "lord.15.warning",
    "lord.16.spawn", "lord.16.ambient", "lord.16.hurt", "lord.16.death", "lord.16.warning",
    "lord.17.spawn", "lord.17.ambient", "lord.17.hurt", "lord.17.death", "lord.17.warning",
    "lord.18.spawn", "lord.18.ambient", "lord.18.hurt", "lord.18.death", "lord.18.warning",
    // quests, Nemesis, raid horns, listener loops, footsteps and music (docs/SOUND_HOOKS.md)
    "quest.accepted.t1","quest.accepted.t2","quest.accepted.t3","quest.accepted.t4","quest.accepted.t5",
    "quest.progress.t1","quest.progress.t2","quest.progress.t3","quest.progress.t4","quest.progress.t5",
    "quest.complete.t1","quest.complete.t2","quest.complete.t3","quest.complete.t4","quest.complete.t5",
    "quest.failed.t1","quest.failed.t2","quest.failed.t3","quest.failed.t4","quest.failed.t5",
    "dialogue.open","dialogue.close","dialogue.choice_hover","dialogue.choice_confirm","dialogue.choice_defining",
    "journal.page","journal.ink",
    "nemesis.rank_up","nemesis.fall","nemesis.taunt.vampire","nemesis.taunt.wolf","nemesis.taunt.hunter",
    "raid.horn.vampire.i1","raid.horn.vampire.i2","raid.horn.vampire.i3",
    "raid.horn.wolf.i1","raid.horn.wolf.i2","raid.horn.wolf.i3",
    "raid.horn.hunter.i1","raid.horn.hunter.i2","raid.horn.hunter.i3",
    "status.heartbeat.low","status.heartbeat.critical","blood.underwater","blood.submerge",
    "footstep.flesh","footstep.bone","footstep.ash","footstep.glass",
    "gehena.choir","gehena.creak","gehena.whisper","gehena.drip","gehena.ash","gehena.glass","gehena.ice","gehena.bones",
    "ambient.overworld_night",
    "music.limiar","music.hall","music.combat","music.boss","music.menu","music.hunters",
    // the organ of the Hall of Oaths (tools/music_organ.py)
    "music.hall_hush","music.hall_vampire","music.hall_wolf","music.hall_hunter","hall.organ_swell","hall.organ_arrival"
  };

  static void init(IEventBus bus) {
    for (String id : IDS)
      ALL.put(id, REG.register(id, () -> SoundEvent.createVariableRangeEvent(Identifier.fromNamespaceAndPath("noctis", id))));
    for(String id:SoundSet.IDS)
      ALL.put(id,REG.register(id,()->SoundEvent.createVariableRangeEvent(Identifier.fromNamespaceAndPath("noctis",id))));
    REG.register(bus);
  }

  /** A sound only this player hears, at the player. */
  static void to(net.minecraft.server.level.ServerPlayer p, String id, float volume, float pitch) {
    var h = ALL.get(id);
    if (p == null || p.connection == null || h == null) return;
    p.connection.send(new net.minecraft.network.protocol.game.ClientboundSoundPacket(h, net.minecraft.sounds.SoundSource.PLAYERS, p.getX(), p.getY(), p.getZ(), volume, pitch, p.getRandom().nextLong()));
  }

  /** A chord of the Hall's organ for one player, on the Music slider. */
  static void organ(net.minecraft.server.level.ServerPlayer p, String id) {
    var h = ALL.get(id);
    if (p == null || p.connection == null || h == null) return;
    p.connection.send(new net.minecraft.network.protocol.game.ClientboundSoundPacket(h, net.minecraft.sounds.SoundSource.MUSIC, p.getX(), p.getY(), p.getZ(), 1, 1, p.getRandom().nextLong()));
  }

  private static final Map<net.minecraft.server.level.ServerPlayer, Long> PROGRESS = new WeakHashMap<>();

  /** A quest counter moved. At most one chime every two seconds for a player, so a killing spree is not a music box. */
  static void questProgress(net.minecraft.server.level.ServerPlayer p, int tier) {
    long now = p.level().getGameTime();
    Long last = PROGRESS.get(p);
    if (last != null && now - last < 40 && now >= last) return;
    PROGRESS.put(p, now);
    to(p, "quest.progress.t" + Math.clamp(tier, 1, 5), .5f, 1);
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
