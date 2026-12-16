package br.noctis;

import net.minecraft.core.Holder;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.sounds.SoundEvent;
import net.minecraft.world.entity.raid.Raider;
import net.neoforged.neoforge.common.NeoForge;
import net.neoforged.neoforge.event.PlayLevelSoundEvent;

/**
 * Who sounds like what. Every Noctis creature has a voice of its own instead of a pillager's or
 * a villager's: Gehena and Overworld monsters by family, townsfolk and clan guards by pact.
 * Clan guards are vanilla raiders underneath, so their ambient, hurt and death sounds are
 * swapped as they play.
 */
final class Voices {
  static final String[] PACT = {"", "vampire", "wolf", "hunter"};

  /** The sound family of each Fiend kind. */
  static String family(String id) {
    return switch (id) {
      case "wild_werewolf", "thorn_stalker", "wendigo", "frost_wight", "blood_leech", "dune_flagellant",
          "briar_hound", "winter_hound", "gore_crawler", "ossuary_brute", "pit_butcher", "ember_toad", "young_werewolf",
          "scarred_werewolf", "packlord_werewolf", "feral_brute", "willow_wretch", "plague_hulk" -> "growl";
      case "ghoul", "ivory_ghoul", "plague_zombie", "bloated_corpse", "mourner", "drowned_sailor", "ice_ghoul", "clot_golem",
          "salt_husk", "gravedigger", "swamp_ghoul", "plague_doctor", "censer_monk" -> "moan";
      case "grave_knight", "crypt_archer", "ash_revenant", "frozen_knight", "obsidian_sentinel", "crypt_arbalist", "pyre_archer",
          "grave_champion", "grave_herald", "crystal_scorpion", "dune_scarab" -> "rattle";
      case "feral_vampire", "zealot_hunter", "rose_widow", "feral_scout", "vampire_matriarch", "zealot_marksman",
          "zealot_pyrebearer", "sinew_flayer", "vein_spinner", "shard_dancer" -> "hiss";
      case "glass_wraith", "wailing_spirit", "rime_wraith", "fen_wisp", "bone_chorister", "tear_moth" -> "wail";
      case "vampire_bat", "spire_gargoyle", "cinder_imp", "gore_manta", "spire_harpy", "charnel_crow", "lantern_angler",
          "glass_heron", "echo_wretch" -> "screech";
      default -> "growl";
    };
  }

  static SoundEvent get(String id) {
    return Sounds.get(id);
  }

  static void init() {
    NeoForge.EVENT_BUS.addListener(Voices::guards);
  }

  /** Clan guards: a pillager's grunt becomes the guard voice of their pact. */
  static void guards(PlayLevelSoundEvent.AtEntity e) {
    if (!(e.getEntity() instanceof Raider r)) return;
    int clan = r.getPersistentData().getIntOr("noctisClan", 0);
    if (clan < 1 || clan > 3) return;
    Holder<SoundEvent> sound = e.getSound();
    if (sound == null) return;
    var key = BuiltInRegistries.SOUND_EVENT.getKey(sound.value());
    if (key == null || !key.getNamespace().equals("minecraft")) return;
    String path = key.getPath();
    String what = path.endsWith(".hurt") ? "hurt" : path.endsWith(".death") ? "death" : path.endsWith(".ambient") || path.endsWith(".celebrate") ? "ambient" : null;
    if (what == null) return;
    int king=Sovereigns.boss(r);
    int role=Math.clamp(r.getPersistentData().getIntOr("role",0),0,2);
    String id=king>0 ? "sovereign."+(king+3*r.getPersistentData().getIntOr("ancient",0)) : "sentry."+clan+"."+role;
    e.setSound(Sounds.ALL.get(id+"."+what));
  }
}
