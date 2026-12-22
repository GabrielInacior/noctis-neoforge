package br.noctis;

import static br.noctis.Noctis.*;
import static net.minecraft.world.effect.MobEffects.*;

import java.util.*;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Holder;
import net.minecraft.core.particles.DustParticleOptions;
import static br.noctis.SpellCue.Style.*;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.sounds.SoundSource;
import net.minecraft.world.effect.MobEffect;
import net.minecraft.world.entity.EntitySpawnReason;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.entity.decoration.ArmorStand;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.Vec3;

/**
 * Bloodline arts: twelve per bloodline, built from a small grammar so 144 arts stay consistent.
 * A spell is a shape (where it lands), numbers (damage, size, count, duration) and effects (what
 * it does to what it touches, and what it does to the caster). Every spell offers three
 * modifiers; the player picks one in the Art Library.
 */
final class Spellcraft {
  enum Shape { BOLT, LANCE, CONE, NOVA, BURST, CHAIN, DASH, BLINK, TARGET, SELF, ZONE, SUMMON, TRAP, FORM }

  enum Mod {
    POTENCY(T.n("Potency"), T.n("+40% damage")), EXPANSE(T.n("Expanse"), T.n("+50% size and range")), ECHO(T.n("Echo"), T.n("+1 bolt, wave, bounce or summon")),
    SWIFT(T.n("Swift"), T.n("-35% cooldown")), FRUGAL(T.n("Frugal"), T.n("-40% energy cost")), LEECH(T.n("Leech"), T.n("Heal 25% of damage dealt")),
    LINGER(T.n("Linger"), T.n("+60% duration")), BLEED(T.n("Hemorrhage"), T.n("Adds bleeding")), FROST(T.n("Frostbite"), T.n("Adds a deep chill")),
    SEAR(T.n("Searing"), T.n("Sets foes ablaze")), VENOM(T.n("Venom"), T.n("Adds poison and wither")), SHATTER(T.n("Shatter"), T.n("+60% damage to slowed or rooted foes"));

    final String name, info;

    Mod(String name, String info) {
      this.name = name;
      this.info = info;
    }

    /** Translated for the client's language (Art Library). */
    String label() {
      return TC.s(name);
    }

    String text() {
      return TC.s(info);
    }
  }

  /** fx: effects on foes; self: effects on the caster; summon: entity kind for SUMMON. */
  record Spell(int line, String id, String name, String kind, Shape shape, float dmg, float size, int count, int dur, int cost, int cd, int level, int color, String sound, String[] fx, String[] self, String summon, Mod[] mods, String info) {}

  static final List<Spell> ALL = new ArrayList<>();

  static void s(int line, String id, String name, String kind, Shape shape, float dmg, float size, int count, int dur, int cost, int cd, int level, int color, String sound, String fx, String self, String summon, String mods, String info) {
    Mod[] m = Arrays.stream(mods.split(",")).map(Mod::valueOf).toArray(Mod[]::new);
    ALL.add(new Spell(line, id, name, kind, shape, dmg, size, count, dur, cost, cd, level, color, sound,
        fx.isEmpty() ? new String[0] : fx.split(" "), self.isEmpty() ? new String[0] : self.split(" "), summon, m, info));
  }

  static {
    // ===== VAMPIRES =====
    // House Vesper: duelists and blood nobility.
    int L = 0, C = 0xc0182f;
    s(L, "riposte", "Riposte", T.n("Duelist"), Shape.TARGET, 9, 4, 1, 0, 10, 5, 3, C, "art.scythe", "bleed", "resist:1:40", "", "POTENCY,LEECH,SWIFT", "A perfect counter-thrust on the foe before you, then a moment of guard.");
    s(L, "crimson_waltz", "Crimson Waltz", T.n("Duelist"), Shape.DASH, 7, 8, 1, 0, 14, 8, 6, C, "art.shadowstep", "bleed", "speed:1:60", "", "ECHO,POTENCY,LEECH", "Glide through enemies in a line, cutting each one.");
    s(L, "sanguine_thrust", "Sanguine Thrust", T.n("Duelist"), Shape.LANCE, 10, 9, 1, 0, 12, 7, 10, C, "art.blood_impact", "bleed", "", "", "POTENCY,EXPANSE,SHATTER", "A lunge of blood that pierces a whole line.");
    s(L, "noble_blood", "Noble Blood", T.n("Aristocrat"), Shape.SELF, 0, 0, 0, 200, 16, 30, 14, C, "art.blood_cast", "", "strength:1:200 regen:0:200", "", "LINGER,FRUGAL,SWIFT", "Your old blood answers: Strength II and regeneration.");
    s(L, "masquerade", "Masquerade", T.n("Aristocrat"), Shape.SELF, 0, 0, 0, 160, 14, 30, 18, C, "art.mist", "", "invis:0:160 speed:1:160", "", "LINGER,SWIFT,FRUGAL", "Vanish among mortals: invisibility and haste.");
    s(L, "blood_rapier", "Blood Rapier", T.n("Duelist"), Shape.BOLT, 8, 18, 3, 0, 14, 6, 22, C, "art.blood_cast", "bleed", "", "", "ECHO,POTENCY,BLEED", "Three thin blades of blood fly at whatever you face.");
    s(L, "court_of_knives", "Court of Knives", T.n("Duelist"), Shape.NOVA, 6, 5, 2, 0, 18, 12, 26, C, "art.scythe", "bleed", "", "", "ECHO,EXPANSE,LEECH", "Blades of blood whirl twice around you.");
    s(L, "dominate", "Dominate", T.n("Aristocrat"), Shape.TARGET, 0, 16, 1, 300, 20, 24, 30, C, "art.blood_cast", "charm", "", "", "LINGER,SWIFT,FRUGAL", "Bend a creature's will: it fights for you.");
    s(L, "exsanguine_kiss", "Exsanguine Kiss", T.n("Aristocrat"), Shape.TARGET, 14, 4, 1, 0, 16, 12, 35, C, "boss.drain", "lifesteal:60", "", "", "POTENCY,LEECH,SWIFT", "Drink deep from the foe before you, healing most of it.");
    s(L, "scarlet_ballroom", "Scarlet Ballroom", T.n("Aristocrat"), Shape.ZONE, 3, 5, 1, 160, 26, 30, 40, C, "art.blood_cast", "slow:1", "", "", "LINGER,EXPANSE,LEECH", "A floor of blood where foes slow and bleed for 8 seconds.");
    s(L, "vesper_guard", "Vesper Guard", T.n("Aristocrat"), Shape.SUMMON, 0, 0, 2, 600, 30, 45, 50, C, "art.blood_cast", "", "", "vindicator", "ECHO,LINGER,FRUGAL", "Two crimson knights rise to serve for 30 seconds.");
    s(L, "endless_night", "Endless Night", T.n("Aristocrat"), Shape.FORM, 0, 0, 0, 300, 40, 60, 60, C, "art.transform_vampire", "", "strength:2:300 resist:1:300 regen:1:300 scale:0.25", "", "LINGER,SWIFT,FRUGAL", "Become the Lord of the House: great, strong and enduring.");
    // Strigoi Brood: assassins of plague and wing.
    L = 1; C = 0x6f9a3a;
    s(L, "plague_claw", "Plague Claw", T.n("Assassin"), Shape.CONE, 7, 4, 1, 0, 10, 5, 3, C, "art.scythe", "poison wither", "", "", "VENOM,POTENCY,EXPANSE", "Rake everything in front of you with rotting claws.");
    s(L, "swarm_burst", "Swarm Burst", T.n("Plaguebringer"), Shape.BURST, 6, 4, 1, 0, 14, 9, 6, C, "art.bat_swarm", "blind poison", "", "", "ECHO,EXPANSE,VENOM", "Bats burst where you look, blinding and infecting.");
    s(L, "grave_step", "Grave Step", T.n("Assassin"), Shape.BLINK, 6, 3, 1, 0, 12, 7, 10, C, "art.shadowstep", "wither", "invis:0:40", "", "SWIFT,POTENCY,VENOM", "Vanish and reappear where you look, withering those nearby.");
    s(L, "rot_cloud", "Rot Cloud", T.n("Plaguebringer"), Shape.ZONE, 2, 4, 1, 200, 18, 24, 14, C, "art.mist", "poison wither", "", "", "LINGER,EXPANSE,VENOM", "A miasma that poisons all inside for 10 seconds.");
    s(L, "ambush", "Ambush", T.n("Assassin"), Shape.SELF, 0, 0, 0, 100, 12, 20, 18, C, "art.mist", "", "invis:0:100 ambush", "", "SWIFT,FRUGAL,LINGER", "Melt into darkness; your next strike deals double.");
    s(L, "bat_storm", "Grave Horde", T.n("Necromancer"), Shape.SUMMON, 0, 0, 4, 400, 22, 35, 22, C, "boss.spawn", "", "", "zombie", "ECHO,LINGER,FRUGAL", "Four plague-dead rise from the soil and hunt for you.");
    s(L, "contagion", "Contagion", T.n("Plaguebringer"), Shape.CHAIN, 6, 7, 4, 0, 16, 10, 26, C, "art.blood_impact", "poison", "", "", "ECHO,VENOM,EXPANSE", "A sickness that leaps from foe to foe.");
    s(L, "night_feast", "Night Feast", T.n("Assassin"), Shape.TARGET, 12, 4, 1, 0, 14, 10, 30, C, "boss.drain", "lifesteal:40 wither", "", "", "LEECH,POTENCY,SWIFT", "Tear into the throat before you.");
    s(L, "catacomb_shroud", "Catacomb Shroud", T.n("Assassin"), Shape.NOVA, 0, 8, 1, 0, 16, 25, 35, C, "art.mist", "blind fear", "", "", "EXPANSE,LINGER,SWIFT", "A burst of grave-dark: foes flee blind.");
    s(L, "carrion_rain", "Carrion Rain", T.n("Plaguebringer"), Shape.BURST, 5, 5, 4, 0, 24, 18, 40, C, "art.bat_swarm", "poison", "", "", "ECHO,EXPANSE,VENOM", "Plague falls four times on the place you look.");
    s(L, "deathless_sleep", "Deathless Sleep", T.n("Assassin"), Shape.SELF, 0, 0, 0, 80, 20, 60, 50, C, "art.mist", "", "resist:4:60 regen:2:80", "", "LINGER,SWIFT,FRUGAL", "Feign death: nearly untouchable while you mend.");
    s(L, "nosferatu", "Nosferatu", T.n("Plaguebringer"), Shape.FORM, 0, 0, 0, 300, 40, 60, 60, C, "art.transform_vampire", "", "flight invis:0:300 speed:2:300 strength:1:300", "", "LINGER,SWIFT,FRUGAL", "Your true face: winged, invisible and swift.");
    // Lilin Coven: blood mages.
    L = 2; C = 0x8a3ff0;
    s(L, "blood_bolt", "Blood Bolt", T.n("Hemomancer"), Shape.BOLT, 8, 22, 1, 0, 8, 3, 3, C, "art.blood_cast", "", "", "", "ECHO,POTENCY,LEECH", "A fast bolt of shaped blood.");
    s(L, "hex_of_frailty", "Hex of Frailty", T.n("Witch"), Shape.TARGET, 0, 20, 1, 240, 12, 14, 6, C, "art.arcane", "weak:2 mark", "", "", "LINGER,EXPANSE,SWIFT", "Curse a creature: weakened, marked, it takes more damage.");
    s(L, "crimson_chain", "Crimson Chain", T.n("Hemomancer"), Shape.CHAIN, 7, 8, 5, 0, 16, 9, 10, C, "art.blood_cast", "bleed", "", "", "ECHO,POTENCY,BLEED", "Blood arcs between five foes.");
    s(L, "sigil_ward", "Sigil Ward", T.n("Witch"), Shape.SELF, 0, 0, 0, 0, 14, 20, 14, C, "art.arcane", "", "absorb:12", "", "POTENCY,SWIFT,FRUGAL", "A sigil of blood absorbs the next 12 damage.");
    s(L, "boiling_blood", "Boiling Blood", T.n("Hemomancer"), Shape.BURST, 9, 3.5f, 1, 0, 18, 10, 18, C, "art.blood_impact", "burn", "", "", "POTENCY,EXPANSE,SEAR", "Make a creature's blood boil; it bursts on everything nearby.");
    s(L, "coven_circle", "Coven Circle", T.n("Witch"), Shape.ZONE, 2, 5, 1, 200, 22, 30, 22, C, "rite.chant", "slow:2 weak:0", "", "", "LINGER,EXPANSE,SHATTER", "A ritual circle that binds and drains all foes within.");
    s(L, "sanguine_volley", "Sanguine Volley", T.n("Hemomancer"), Shape.BOLT, 6, 22, 5, 0, 20, 10, 26, C, "art.blood_cast", "bleed", "", "", "ECHO,POTENCY,BLEED", "Five bolts at once.");
    s(L, "puppet_strings", "Puppet Strings", T.n("Witch"), Shape.TARGET, 0, 16, 1, 300, 20, 26, 30, C, "art.arcane", "charm", "", "", "LINGER,SWIFT,FRUGAL", "Seize a creature's blood and make it fight its kin.");
    s(L, "moon_eclipse", "Moon Eclipse", T.n("Witch"), Shape.NOVA, 14, 7, 1, 0, 22, 18, 35, C, "art.arcane", "blind slow:1", "", "", "EXPANSE,POTENCY,SHATTER", "Darken the moon: a ring of violet night.");
    s(L, "hemorrhage_storm", "Hemorrhage Storm", T.n("Hemomancer"), Shape.BURST, 6, 5, 5, 0, 30, 20, 40, C, "art.blood_impact", "bleed", "", "", "ECHO,EXPANSE,BLEED", "Blood falls five times on one place.");
    s(L, "familiar", "Raise the Drowned Choir", T.n("Necromancer"), Shape.SUMMON, 0, 0, 3, 600, 24, 40, 50, C, "boss.spawn", "", "", "zombie", "ECHO,LINGER,FRUGAL", "Three risen dead claw their way up to serve you for 30 seconds.");
    s(L, "lilith_ascendant", "Lilith Ascendant", T.n("Hemomancer"), Shape.FORM, 0, 0, 0, 300, 40, 60, 60, C, "art.transform_vampire", "", "flight regen:1:300 resist:0:300 artpower", "", "LINGER,SWIFT,FRUGAL", "Rise as the mother of the coven: flight, mending and deadlier arts.");
    // Draugr Host: undead warriors.
    L = 3; C = 0xa8321e;
    s(L, "grave_cleave", "Grave Cleave", T.n("Warrior"), Shape.CONE, 9, 4.5f, 1, 0, 10, 5, 3, C, "art.scythe", "knockup", "", "", "POTENCY,EXPANSE,SHATTER", "A great sweeping cut that throws foes up.");
    s(L, "war_cry", "War Cry", T.n("Warlord"), Shape.SELF, 0, 0, 0, 200, 14, 25, 6, C, "boss.roar", "", "strength:1:200 resist:0:200", "", "LINGER,FRUGAL,SWIFT", "A cry from the barrow: Strength II and resistance.");
    s(L, "barrow_charge", "Barrow Charge", T.n("Warrior"), Shape.DASH, 8, 9, 1, 0, 14, 9, 10, C, "boss.slam", "knockup", "resist:1:40", "", "POTENCY,EXPANSE,SWIFT", "Charge through everything in a line.");
    s(L, "iron_will", "Iron Will", T.n("Warlord"), Shape.SELF, 0, 0, 0, 200, 16, 30, 14, C, "art.transform_hunter", "", "resist:2:200 absorb:8", "", "LINGER,SWIFT,FRUGAL", "Death did not take you; neither will this.");
    s(L, "earthsplitter", "Earthsplitter", T.n("Warrior"), Shape.LANCE, 10, 10, 1, 0, 18, 10, 18, C, "boss.slam", "knockup slow:1", "", "", "POTENCY,EXPANSE,SHATTER", "Split the ground ahead in a straight line.");
    s(L, "taunt", "Taunt of the Dead", T.n("Warlord"), Shape.NOVA, 0, 10, 1, 0, 10, 15, 22, C, "boss.roar", "taunt weak:0", "resist:1:100", "", "EXPANSE,SWIFT,LINGER", "Every monster nearby turns on you, weakened.");
    s(L, "grave_slam", "Grave Slam", T.n("Warrior"), Shape.NOVA, 11, 5, 1, 0, 20, 12, 26, C, "boss.slam", "knockup", "", "", "POTENCY,EXPANSE,ECHO", "Bring both fists down: a ring of broken earth.");
    s(L, "deathless_legion", "Deathless Legion", T.n("Warlord"), Shape.SUMMON, 0, 0, 3, 600, 28, 45, 30, C, "boss.spawn", "", "", "skeleton", "ECHO,LINGER,FRUGAL", "Three draugr archers rise from the earth.");
    s(L, "blood_axe", "Blood Axe", T.n("Warrior"), Shape.BOLT, 12, 16, 1, 0, 14, 8, 35, C, "art.scythe", "bleed", "", "", "POTENCY,ECHO,BLEED", "Hurl a spinning axe of hardened blood.");
    s(L, "unbroken_line", "Unbroken Line", T.n("Warlord"), Shape.ZONE, 0, 5, 1, 200, 22, 35, 40, C, "rite.chant", "slow:1", "resist:1:200", "", "LINGER,EXPANSE,FRUGAL", "Plant your banner: foes slow and you stand firm within.");
    s(L, "reaping_whirl", "Reaping Whirl", T.n("Warrior"), Shape.NOVA, 8, 4.5f, 3, 0, 24, 14, 50, C, "art.scythe", "bleed", "", "", "ECHO,POTENCY,LEECH", "Spin three times with your blade.");
    s(L, "revenant_king", "Revenant King", T.n("Warlord"), Shape.FORM, 0, 0, 0, 300, 40, 60, 60, C, "art.transform_vampire", "", "strength:2:300 resist:2:300 scale:0.45 slow:0:300", "", "LINGER,SWIFT,FRUGAL", "Wear the crown of the barrow: titanic and almost unkillable.");
    // ===== WEREWOLVES =====
    // Frostfang: winter warriors.
    L = 4; C = 0x5fc6ff;
    s(L, "rime_claw", "Rime Claw", T.n("Warrior"), Shape.CONE, 8, 4, 1, 0, 10, 5, 3, C, "art.scythe", "slow:1", "", "", "POTENCY,FROST,SHATTER", "Freezing claws rake everything ahead.");
    s(L, "glacial_roar", "Glacial Roar", T.n("Warrior"), Shape.NOVA, 8, 6, 1, 0, 14, 12, 6, C, "art.howl", "slow:3 fear", "", "", "EXPANSE,FROST,LINGER", "A roar of winter: foes freeze and flee.");
    s(L, "frost_lunge", "Frost Lunge", T.n("Warrior"), Shape.DASH, 8, 9, 1, 0, 12, 7, 10, C, "art.shadowstep", "slow:2", "", "", "POTENCY,FROST,SWIFT", "Charge across the snow, chilling all you pass.");
    s(L, "ice_hide", "Ice Hide", T.n("Guardian"), Shape.SELF, 0, 0, 0, 200, 14, 25, 14, C, "art.transform_wolf", "", "resist:1:200 absorb:6", "", "LINGER,FRUGAL,SWIFT", "Your fur turns to ice.");
    s(L, "shatter_strike", "Shatter Strike", T.n("Warrior"), Shape.TARGET, 12, 4, 1, 0, 14, 8, 18, C, "boss.ward_break", "", "", "", "POTENCY,SHATTER,LEECH", "A blow that shatters frozen foes for great damage.");
    s(L, "blizzard", "Blizzard", T.n("Stormcaller"), Shape.ZONE, 3, 6, 1, 200, 24, 30, 22, C, "ambient.frost", "slow:2", "", "", "LINGER,EXPANSE,FROST", "A snowstorm rages where you look.");
    s(L, "icicle_lance", "Icicle Lance", T.n("Stormcaller"), Shape.LANCE, 10, 14, 1, 0, 14, 8, 26, C, "boss.ward_break", "slow:2", "", "", "POTENCY,FROST,EXPANSE", "An icicle pierces a whole line.");
    s(L, "winter_pack", "Winter Pack", T.n("Guardian"), Shape.SUMMON, 0, 0, 2, 600, 24, 40, 30, C, "art.howl", "", "", "wolf", "ECHO,LINGER,FRUGAL", "Two white wolves join you.");
    s(L, "avalanche", "Avalanche", T.n("Warrior"), Shape.BURST, 12, 5, 1, 0, 22, 14, 35, C, "boss.slam", "slow:3 knockup", "", "", "POTENCY,EXPANSE,SHATTER", "Snow crashes down where you look.");
    s(L, "frozen_tomb", "Frozen Tomb", T.n("Stormcaller"), Shape.TARGET, 0, 16, 1, 100, 18, 20, 40, C, "boss.ward_break", "root", "", "", "LINGER,SWIFT,EXPANSE", "Encase a creature in ice.");
    s(L, "polar_vortex", "Polar Vortex", T.n("Stormcaller"), Shape.NOVA, 6, 6, 3, 0, 26, 18, 50, C, "ambient.frost", "slow:2 pull", "", "", "ECHO,EXPANSE,FROST", "Three waves of cold pull foes inward.");
    s(L, "winter_king", "Winter King", T.n("Guardian"), Shape.FORM, 0, 0, 0, 300, 40, 60, 60, C, "art.transform_wolf", "", "strength:2:300 resist:1:300 scale:0.35 frostaura", "", "LINGER,SWIFT,FRUGAL", "Become the beast of winter: everything near you freezes.");
    // Moonhowl Pack: pack hunters and moon callers.
    L = 5; C = 0xb9c8ff;
    s(L, "moon_fang", "Moon Fang", T.n("Hunter"), Shape.TARGET, 9, 4, 1, 0, 10, 4, 3, C, "art.howl", "bleed", "", "", "POTENCY,BLEED,SWIFT", "Bite the creature before you.");
    s(L, "pack_call", "Pack Call", T.n("Packmaster"), Shape.SUMMON, 0, 0, 2, 500, 18, 30, 6, C, "art.howl", "", "", "wolf", "ECHO,LINGER,FRUGAL", "Two spirit wolves answer your call.");
    s(L, "lunar_beam", "Lunar Beam", T.n("Moonseer"), Shape.LANCE, 9, 20, 1, 0, 14, 8, 10, C, "art.holy_beam", "blind", "", "", "POTENCY,EXPANSE,SHATTER", "A beam of moonlight lances through a line.");
    s(L, "hunters_pace", "Hunter's Pace", T.n("Hunter"), Shape.SELF, 0, 0, 0, 300, 12, 25, 14, C, "art.howl", "", "speed:2:300 jump:1:300", "", "LINGER,FRUGAL,SWIFT", "Run with the pack: great speed and leaps.");
    s(L, "pounce", "Pounce", T.n("Hunter"), Shape.BLINK, 10, 3, 1, 0, 12, 7, 18, C, "boss.slam", "slow:1", "", "", "POTENCY,EXPANSE,SWIFT", "Leap to where you look and crash into everything there.");
    s(L, "moonlight_pool", "Moonlight Pool", T.n("Moonseer"), Shape.ZONE, 0, 5, 1, 160, 20, 30, 22, C, "art.holy_beam", "", "heal:2", "", "LINGER,EXPANSE,FRUGAL", "A pool of moonlight heals you and allies within.");
    s(L, "star_shards", "Star Shards", T.n("Moonseer"), Shape.BOLT, 6, 22, 4, 0, 16, 9, 26, C, "art.arcane", "", "", "", "ECHO,POTENCY,SHATTER", "Four shards of starlight.");
    s(L, "alpha_mark", "Alpha's Mark", T.n("Packmaster"), Shape.TARGET, 0, 24, 1, 300, 10, 14, 30, C, "art.howl", "mark sic", "", "", "LINGER,SWIFT,EXPANSE", "Mark a creature: your pack hunts it and it takes more damage.");
    s(L, "howl_of_the_moon", "Howl of the Moon", T.n("Packmaster"), Shape.NOVA, 0, 12, 1, 0, 20, 30, 35, C, "art.howl", "fear", "strength:1:240 speed:1:240 packbuff", "", "EXPANSE,LINGER,SWIFT", "Your howl empowers your pack and terrifies your prey.");
    s(L, "eclipse_bite", "Eclipse Bite", T.n("Hunter"), Shape.CHAIN, 8, 8, 3, 0, 18, 10, 40, C, "art.howl", "bleed", "", "", "ECHO,BLEED,POTENCY", "Dart between three foes, biting each.");
    s(L, "full_pack", "The Full Pack", T.n("Packmaster"), Shape.SUMMON, 0, 0, 4, 600, 32, 50, 50, C, "art.howl", "", "", "wolf", "ECHO,LINGER,FRUGAL", "Four spirit wolves hunt for 30 seconds.");
    s(L, "moonwolf", "Moonwolf", T.n("Hunter"), Shape.FORM, 0, 0, 0, 300, 36, 60, 60, C, "art.transform_wolf", "", "speed:3:300 jump:2:300 strength:1:300 scale:-0.25 nightsight", "", "LINGER,SWIFT,FRUGAL", "Become a great silver wolf: fastest of all forms.");
    // Bloodmaw Ravagers: berserkers.
    L = 6; C = 0xd0561c;
    s(L, "gore", "Gore", T.n("Berserker"), Shape.TARGET, 11, 4, 1, 0, 10, 4, 3, C, "boss.roar", "bleed knockup", "", "", "POTENCY,BLEED,LEECH", "Gore the creature before you.");
    s(L, "frenzy", "Frenzy", T.n("Berserker"), Shape.SELF, 0, 0, 0, 200, 14, 24, 6, C, "boss.roar", "", "haste:2:200 strength:0:200", "", "LINGER,FRUGAL,SWIFT", "Swing faster and harder.");
    s(L, "bone_crusher", "Bone Crusher", T.n("Berserker"), Shape.NOVA, 9, 4, 1, 0, 14, 9, 10, C, "boss.slam", "slow:1 weak:0", "", "", "POTENCY,EXPANSE,SHATTER", "Smash the ground; bones break around you.");
    s(L, "blood_frenzy", "Blood Frenzy", T.n("Berserker"), Shape.SELF, 0, 0, 0, 160, 10, 30, 14, C, "boss.roar", "", "lifesteal strength:1:160", "", "LINGER,SWIFT,FRUGAL", "Every blow heals you for a while.");
    s(L, "ravage", "Ravage", T.n("Berserker"), Shape.DASH, 9, 8, 1, 0, 14, 8, 18, C, "boss.roar", "bleed", "", "", "POTENCY,BLEED,LEECH", "Tear through a line of enemies.");
    s(L, "skull_toss", "Skull Toss", T.n("Savage"), Shape.BURST, 10, 3, 1, 0, 12, 7, 22, C, "boss.slam", "stun", "", "", "POTENCY,EXPANSE,ECHO", "Hurl a trophy skull; it bursts where it lands.");
    s(L, "chains_of_war", "Chains of War", T.n("Savage"), Shape.TARGET, 6, 16, 1, 0, 12, 10, 26, C, "art.reload", "pull slow:2", "", "", "POTENCY,EXPANSE,SWIFT", "Drag a creature to your feet with a chain.");
    s(L, "bloodbath", "Bloodbath", T.n("Berserker"), Shape.NOVA, 7, 5, 3, 0, 24, 15, 30, C, "art.blood_impact", "bleed", "", "", "ECHO,LEECH,BLEED", "Three spinning waves of claws and gore.");
    s(L, "trophy_totem", "Trophy Totem", T.n("Savage"), Shape.TRAP, 12, 4, 1, 1200, 18, 15, 35, C, "art.trap", "fear", "", "", "POTENCY,EXPANSE,LINGER", "Plant a bone totem that bursts and terrifies the first foe near it.");
    s(L, "unstoppable", "Unstoppable", T.n("Berserker"), Shape.SELF, 0, 0, 0, 160, 20, 40, 40, C, "boss.roar", "", "resist:2:160 knockres strength:1:160", "", "LINGER,SWIFT,FRUGAL", "Nothing can stop you.");
    s(L, "warband", "Warband", T.n("Savage"), Shape.SUMMON, 0, 0, 3, 600, 28, 45, 50, C, "boss.roar", "", "", "wolf", "ECHO,LINGER,FRUGAL", "Three ravager wolves join the slaughter.");
    s(L, "maw_of_the_world", "Maw of the World", T.n("Berserker"), Shape.FORM, 0, 0, 0, 300, 40, 60, 60, C, "art.transform_wolf", "", "strength:3:300 resist:1:300 scale:0.55 lifesteal", "", "LINGER,SWIFT,FRUGAL", "The hunger made flesh: colossal, savage and self-healing.");
    // Thornhide Circle: druids.
    L = 7; C = 0x4f9a2e;
    s(L, "thorn_bolt", "Thorn Bolt", T.n("Druid"), Shape.BOLT, 7, 20, 2, 0, 8, 3, 3, C, "art.roots", "poison", "", "", "ECHO,VENOM,POTENCY", "Two thorns shot from your palm.");
    s(L, "rejuvenate", "Rejuvenate", T.n("Druid"), Shape.SELF, 0, 0, 0, 200, 14, 20, 6, C, "art.roots", "", "regen:2:200 cleanse", "", "LINGER,FRUGAL,SWIFT", "Strong regeneration; poisons and wither fall away.");
    s(L, "grasping_roots", "Grasping Roots", T.n("Druid"), Shape.BURST, 7, 4, 1, 0, 14, 12, 10, C, "art.roots", "root", "", "", "EXPANSE,LINGER,SHATTER", "Roots seize everything where you look.");
    s(L, "swarm_of_wasps", "Hive Call", T.n("Shaman"), Shape.SUMMON, 0, 0, 4, 400, 18, 24, 14, C, "art.bat_swarm", "", "", "bee", "ECHO,LINGER,FRUGAL", "Four furious bees sting your foes for 20 seconds.");
    s(L, "barkskin", "Barkskin", T.n("Guardian"), Shape.SELF, 0, 0, 0, 300, 14, 30, 18, C, "art.roots", "", "resist:1:300 absorb:8 thorns", "", "LINGER,FRUGAL,SWIFT", "Your skin becomes bark: tough and thorned.");
    s(L, "wildfire_seed", "Wildfire Seed", T.n("Shaman"), Shape.TRAP, 10, 4, 1, 1200, 14, 12, 22, C, "art.trap", "burn", "", "", "POTENCY,EXPANSE,SEAR", "Plant a seed that bursts into flame when foes come close.");
    s(L, "stag_spirit", "Call of the Wild", T.n("Shaman"), Shape.SUMMON, 0, 0, 1, 600, 22, 40, 26, C, "art.roots", "", "", "polar_bear", "ECHO,LINGER,FRUGAL", "A great bear of the grove fights beside you.");
    s(L, "thornwall", "Thornwall", T.n("Guardian"), Shape.ZONE, 3, 3, 1, 240, 18, 25, 30, C, "art.roots", "slow:3", "", "", "LINGER,EXPANSE,VENOM", "A barrier of brambles that tangles anything crossing it.");
    s(L, "storm_of_leaves", "Storm of Leaves", T.n("Druid"), Shape.CONE, 8, 7, 1, 0, 18, 10, 35, C, "art.roots", "blind", "", "", "POTENCY,EXPANSE,ECHO", "A cutting gale of leaves.");
    s(L, "lifebloom", "Lifebloom", T.n("Druid"), Shape.NOVA, 0, 8, 1, 0, 22, 25, 40, C, "art.roots", "", "heal:10 healallies", "", "POTENCY,EXPANSE,SWIFT", "Flowers burst open: you and allies heal greatly.");
    s(L, "earthquake", "Earthquake", T.n("Shaman"), Shape.NOVA, 7, 7, 3, 0, 28, 20, 50, C, "boss.slam", "knockup slow:1", "", "", "ECHO,EXPANSE,POTENCY", "The earth shakes three times around you.");
    s(L, "elder_stag", "Elder Stag", T.n("Guardian"), Shape.FORM, 0, 0, 0, 300, 40, 60, 60, C, "art.transform_wolf", "", "regen:2:300 resist:1:300 strength:1:300 scale:0.3 healaura", "", "LINGER,SWIFT,FRUGAL", "Become the antlered guardian: mending everyone near you.");
    // Bjornheim Hold: shieldbearers, skalds and rune-carvers; the great bear of the pines.
    L = 12; C = 0x3f7fd0;
    s(L, "cleaving_stroke", "Cleaving Stroke", T.n("Shieldbearer"), Shape.CONE, 10, 4, 1, 0, 10, 5, 3, C, "art.axe_swing", "weak:0", "", "", "POTENCY,EXPANSE,LEECH", "A sweeping axe stroke cleaves everything ahead and saps its strength.");
    s(L, "shield_wall", "Shield Wall", T.n("Shieldbearer"), Shape.SELF, 0, 0, 0, 200, 14, 25, 6, C, "art.shield_wall", "", "resist:1:200 knockres absorb:8", "", "LINGER,FRUGAL,SWIFT", "Lock your shield: take less damage, shrug off blows and gain a ward.");
    s(L, "thrown_axe", "Thrown Axe", T.n("Shieldbearer"), Shape.BOLT, 9, 18, 1, 0, 10, 4, 10, C, "art.axe_swing", "bleed", "", "", "ECHO,POTENCY,BLEED", "Hurl a throwing axe that bites deep and bleeds.");
    s(L, "war_horn", "War Horn", T.n("Skald"), Shape.NOVA, 0, 10, 1, 0, 16, 30, 14, C, "art.war_horn", "", "strength:0:300 speed:0:300 packbuff", "", "EXPANSE,LINGER,FRUGAL", "Sound the horn: you and your allies fight stronger and faster.");
    s(L, "ward_rune", "Ward Rune", T.n("Runecaster"), Shape.TRAP, 12, 4, 1, 1200, 18, 15, 18, C, "art.rune_cast", "stun", "", "", "POTENCY,EXPANSE,LINGER", "Carve a rune that detonates and stuns the first foe to step on it.");
    s(L, "thunder_strike", "Thunder Strike", T.n("Runecaster"), Shape.BURST, 14, 4, 1, 0, 20, 9, 22, C, "art.thunder_strike", "stun knockup", "", "", "POTENCY,EXPANSE,ECHO", "Call a stroke of thunder down where you look.");
    s(L, "bear_charge", "Bear Charge", T.n("Shieldbearer"), Shape.DASH, 10, 9, 1, 0, 14, 8, 26, C, "art.bear_roar", "knockup", "", "", "POTENCY,SWIFT,SHATTER", "Charge like a bear and throw aside everything in your path.");
    s(L, "honeyed_mead", "Honeyed Mead", T.n("Skald"), Shape.SELF, 0, 0, 0, 200, 12, 30, 30, C, "art.mead", "", "heal:10 regen:1:200", "", "LINGER,FRUGAL,SWIFT", "Drink the hall's mead: mend your wounds and keep mending.");
    s(L, "pine_bear", "Pine Bear", T.n("Skald"), Shape.SUMMON, 0, 0, 1, 600, 26, 45, 35, C, "art.bear_roar", "", "", "polar_bear", "ECHO,LINGER,FRUGAL", "Call a great bear of the pines to fight at your side.");
    s(L, "fenrirs_chain", "Fenrir's Chain", T.n("Runecaster"), Shape.TARGET, 0, 16, 1, 100, 18, 20, 40, C, "art.rune_cast", "root", "", "", "LINGER,SWIFT,EXPANSE", "Bind a creature with a chain no beast has broken.");
    s(L, "valkyrie_spear", "Valkyrie Spear", T.n("Shieldbearer"), Shape.LANCE, 16, 18, 1, 0, 22, 10, 50, C, "art.holy_beam", "knockup", "", "", "POTENCY,EXPANSE,SHATTER", "A spear of light pierces a whole line and lifts it from the ground.");
    s(L, "great_bear", "Great Bear", T.n("Shieldbearer"), Shape.FORM, 0, 0, 0, 300, 40, 60, 60, C, "art.transform_bear", "", "strength:2:300 resist:2:300 scale:0.5 thorns knockres", "", "LINGER,SWIFT,FRUGAL", "Become the bear of the pines: colossal, thorned and very hard to move.");
    // ===== HUNTERS =====
    // Dawn Order: paladins.
    L = 8; C = 0xf5c542;
    s(L, "smite", "Smite", T.n("Paladin"), Shape.TARGET, 10, 5, 1, 0, 10, 5, 3, C, "art.holy_beam", "holy burn", "", "", "POTENCY,SEAR,SWIFT", "Strike with holy force; double against the undead.");
    s(L, "consecrate", "Consecrate", T.n("Paladin"), Shape.ZONE, 3, 5, 1, 200, 18, 24, 6, C, "art.holy_beam", "holy burn", "", "", "LINGER,EXPANSE,SEAR", "Hallow the ground: the unholy burn within.");
    s(L, "shield_of_dawn", "Shield of Dawn", T.n("Templar"), Shape.SELF, 0, 0, 0, 200, 14, 25, 10, C, "art.holy_beam", "", "absorb:10 resist:0:200", "", "POTENCY,LINGER,FRUGAL", "A shell of light.");
    s(L, "radiant_charge", "Radiant Charge", T.n("Templar"), Shape.DASH, 8, 9, 1, 0, 14, 8, 14, C, "art.holy_beam", "holy blind", "", "", "POTENCY,EXPANSE,SWIFT", "Charge in a burst of light.");
    s(L, "judgment", "Judgment", T.n("Paladin"), Shape.BURST, 12, 3.5f, 1, 0, 20, 14, 18, C, "boss.slam", "holy", "", "", "POTENCY,EXPANSE,SEAR", "A pillar of light falls where you look.");
    s(L, "aura_of_valor", "Aura of Valor", T.n("Templar"), Shape.SELF, 0, 0, 0, 300, 16, 35, 22, C, "rite.complete", "", "strength:0:300 resist:0:300 regen:0:300 healallies", "", "LINGER,FRUGAL,SWIFT", "You and allies near you fight with valor.");
    s(L, "holy_lance", "Holy Lance", T.n("Paladin"), Shape.LANCE, 11, 16, 1, 0, 16, 9, 26, C, "art.holy_beam", "holy", "", "", "POTENCY,EXPANSE,SHATTER", "A lance of light through a whole line.");
    s(L, "sanctuary_bell", "Sanctuary Bell", T.n("Templar"), Shape.NOVA, 0, 10, 1, 0, 18, 30, 30, C, "rite.complete", "fear holy", "heal:8", "", "EXPANSE,SWIFT,POTENCY", "Ring the bell: the unholy flee and you heal.");
    s(L, "sunfire", "Sunfire", T.n("Paladin"), Shape.CONE, 9, 6, 1, 0, 18, 10, 35, C, "art.holy_beam", "holy burn", "", "", "POTENCY,SEAR,EXPANSE", "A cone of sunlight.");
    s(L, "angel_ward", "Angel's Ward", T.n("Templar"), Shape.SUMMON, 0, 0, 1, 600, 26, 45, 40, C, "rite.complete", "", "", "iron_golem", "ECHO,LINGER,FRUGAL", "A shining guardian stands with you.");
    s(L, "dawnbreak", "Dawnbreak", T.n("Paladin"), Shape.NOVA, 10, 9, 2, 0, 30, 25, 50, C, "art.holy_beam", "holy burn blind", "", "", "ECHO,EXPANSE,SEAR", "Two waves of dawn break around you.");
    s(L, "seraphic_form", "Seraphic Form", T.n("Templar"), Shape.FORM, 0, 0, 0, 300, 40, 60, 60, C, "art.transform_hunter", "", "flight strength:1:300 resist:1:300 regen:1:300", "", "LINGER,SWIFT,FRUGAL", "Wings of light: flight and holy might.");
    // Gunwardens: gunslingers and engineers.
    L = 9; C = 0xc98a3a;
    s(L, "quickdraw", "Quickdraw", T.n("Gunslinger"), Shape.BOLT, 10, 30, 1, 0, 6, 2, 3, C, "art.gunshot", "silver", "", "", "POTENCY,SWIFT,ECHO", "Draw and fire in one motion.");
    s(L, "fan_the_hammer", "Fan the Hammer", T.n("Gunslinger"), Shape.BOLT, 6, 24, 5, 0, 14, 8, 6, C, "art.gunshot", "silver", "", "", "ECHO,POTENCY,SHATTER", "Five shots in a blur.");
    s(L, "explosive_round", "Explosive Round", T.n("Gunslinger"), Shape.BURST, 11, 3, 1, 0, 14, 9, 10, C, "art.bomb", "knockup burn", "", "", "POTENCY,EXPANSE,SEAR", "A round that bursts on impact.");
    s(L, "steady_aim", "Steady Aim", T.n("Marksman"), Shape.SELF, 0, 0, 0, 300, 12, 30, 14, C, "art.reload", "", "deadeye nightsight", "", "LINGER,FRUGAL,SWIFT", "Your shots crit for a while.");
    s(L, "piercing_shot", "Piercing Shot", T.n("Marksman"), Shape.LANCE, 14, 40, 1, 0, 14, 8, 18, C, "art.gunshot", "silver", "", "", "POTENCY,EXPANSE,SHATTER", "A silver ball through everything in a line.");
    s(L, "caltrops", "Caltrops", T.n("Engineer"), Shape.ZONE, 1.5f, 4, 1, 240, 12, 18, 22, C, "art.trap", "slow:2 bleed", "", "", "LINGER,EXPANSE,BLEED", "Scatter iron spikes where you look.");
    s(L, "turret", "Brass Turret", T.n("Engineer"), Shape.SUMMON, 0, 0, 1, 400, 22, 30, 26, C, "art.reload", "", "", "sentry", "ECHO,LINGER,FRUGAL", "Deploy a brass turret that shoots nearby monsters.");
    s(L, "ricochet", "Ricochet", T.n("Gunslinger"), Shape.CHAIN, 9, 10, 4, 0, 16, 9, 30, C, "art.gunshot", "silver", "", "", "ECHO,POTENCY,SHATTER", "A shot that bounces between four foes.");
    s(L, "smoke_and_powder", "Smoke and Powder", T.n("Engineer"), Shape.NOVA, 6, 5, 1, 0, 14, 16, 35, C, "art.bomb", "blind", "invis:0:80", "", "EXPANSE,SWIFT,POTENCY", "Blow a cloud of black powder and vanish.");
    s(L, "deadeye", "Deadeye", T.n("Marksman"), Shape.TARGET, 30, 40, 1, 0, 24, 20, 40, C, "art.shotgun", "silver", "", "", "POTENCY,SWIFT,SHATTER", "One perfect shot at the creature you look at.");
    s(L, "powder_keg", "Powder Keg", T.n("Engineer"), Shape.TRAP, 20, 5, 1, 1200, 22, 20, 50, C, "art.bomb", "knockup burn", "", "", "POTENCY,EXPANSE,SEAR", "Roll out a keg that explodes when monsters come near.");
    s(L, "high_noon", "High Noon", T.n("Gunslinger"), Shape.FORM, 0, 0, 0, 300, 36, 60, 60, C, "art.transform_hunter", "", "deadeye haste:2:300 speed:1:300 strength:1:300", "", "LINGER,SWIFT,FRUGAL", "Time slows for you: every shot counts.");
    // Arcanum: hermetic mages and alchemists.
    L = 10; C = 0x22c3b5;
    s(L, "arcane_missile", "Arcane Missile", T.n("Magus"), Shape.BOLT, 7, 22, 3, 0, 10, 4, 3, C, "art.arcane", "", "", "", "ECHO,POTENCY,SHATTER", "Three seeking bolts of force.");
    s(L, "glyph_of_binding", "Glyph of Binding", T.n("Magus"), Shape.TRAP, 7, 4, 1, 1200, 12, 12, 6, C, "art.arcane", "root", "", "", "LINGER,EXPANSE,SHATTER", "A glyph that binds whatever steps on it.");
    s(L, "transmute_blood", "Transmute", T.n("Alchemist"), Shape.TARGET, 8, 16, 1, 0, 12, 8, 10, C, "alchemy.brew", "poison weak:1", "", "", "POTENCY,VENOM,SWIFT", "Turn a creature's blood to lead.");
    s(L, "mirror_image", "Mirror Image", T.n("Magus"), Shape.SELF, 0, 0, 0, 160, 14, 30, 14, C, "art.arcane", "", "invis:0:160 resist:1:160 decoy", "", "LINGER,SWIFT,FRUGAL", "Split into illusions; monsters lose you.");
    s(L, "alchemical_flask", "Alchemical Flask", T.n("Alchemist"), Shape.BURST, 8, 3.5f, 1, 0, 12, 7, 18, C, "art.bomb", "burn poison", "", "", "POTENCY,EXPANSE,VENOM", "Throw a volatile flask.");
    s(L, "time_glyph", "Time Glyph", T.n("Magus"), Shape.ZONE, 0, 6, 1, 200, 20, 30, 22, C, "art.arcane", "slow:3", "haste:1:200", "", "LINGER,EXPANSE,SHATTER", "Inside the glyph, foes crawl and you quicken.");
    s(L, "chain_lightning", "Chain Lightning", T.n("Magus"), Shape.CHAIN, 9, 9, 5, 0, 18, 10, 26, C, "art.arcane", "stun", "", "", "ECHO,POTENCY,SHATTER", "Lightning arcs between five foes.");
    s(L, "homunculus", "Homunculus", T.n("Alchemist"), Shape.SUMMON, 0, 0, 2, 600, 22, 40, 30, C, "alchemy.brew", "", "", "vex", "ECHO,LINGER,FRUGAL", "Two homunculi of brass and glass fight for you.");
    s(L, "philosophers_ward", "Philosopher's Ward", T.n("Alchemist"), Shape.SELF, 0, 0, 0, 0, 16, 25, 35, C, "art.arcane", "", "absorb:16 cleanse", "", "POTENCY,SWIFT,FRUGAL", "A golden ward and a cure for every poison.");
    s(L, "starfall", "Starfall", T.n("Magus"), Shape.BURST, 7, 5, 5, 0, 30, 22, 40, C, "art.arcane", "", "", "", "ECHO,EXPANSE,POTENCY", "Stars fall five times where you look.");
    s(L, "elemental_vial", "Elemental Vial", T.n("Alchemist"), Shape.CONE, 9, 6, 1, 0, 18, 10, 50, C, "art.bomb", "burn slow:2", "", "", "POTENCY,SEAR,FROST", "Spray fire and frost from a vial.");
    s(L, "magnum_opus", "Magnum Opus", T.n("Magus"), Shape.FORM, 0, 0, 0, 300, 40, 60, 60, C, "art.transform_hunter", "", "flight artpower regen:1:300 resist:0:300", "", "LINGER,SWIFT,FRUGAL", "The great work complete: levitation and overwhelming arts.");
    // Nightblades: assassins.
    L = 11; C = 0x6a5cff;
    s(L, "backstab", "Backstab", T.n("Assassin"), Shape.TARGET, 12, 4, 1, 0, 10, 5, 3, C, "art.shadowstep", "bleed", "", "", "POTENCY,BLEED,SWIFT", "A blade in the back; deadly from behind.");
    s(L, "shadow_dash", "Shadow Dash", T.n("Assassin"), Shape.DASH, 7, 9, 1, 0, 10, 6, 6, C, "art.shadowstep", "bleed", "invis:0:30", "", "POTENCY,SWIFT,BLEED", "Dash through shadow, cutting everything you pass.");
    s(L, "poison_kiss", "Poison Kiss", T.n("Poisoner"), Shape.BOLT, 5, 18, 2, 0, 8, 4, 10, C, "art.shadowstep", "poison wither", "", "", "ECHO,VENOM,POTENCY", "Two envenomed darts.");
    s(L, "vanish", "Vanish", T.n("Assassin"), Shape.SELF, 0, 0, 0, 120, 12, 20, 14, C, "art.mist", "", "invis:0:120 speed:1:120 ambush", "", "LINGER,SWIFT,FRUGAL", "Disappear; your next strike is double.");
    s(L, "blade_flurry", "Blade Flurry", T.n("Assassin"), Shape.NOVA, 5, 4, 3, 0, 16, 10, 18, C, "art.scythe", "bleed", "", "", "ECHO,BLEED,LEECH", "Three whirling flurries of knives.");
    s(L, "garrote", "Garrote", T.n("Assassin"), Shape.TARGET, 8, 4, 1, 0, 12, 12, 22, C, "art.shadowstep", "root bleed", "", "", "LINGER,BLEED,POTENCY", "Hold a creature still and bleed it.");
    s(L, "shadow_clone", "Shadow Clone", T.n("Trickster"), Shape.SUMMON, 0, 0, 2, 400, 20, 35, 26, C, "art.mist", "", "", "vex", "ECHO,LINGER,FRUGAL", "Two shadows fight beside you.");
    s(L, "smoke_veil", "Smoke Veil", T.n("Trickster"), Shape.ZONE, 0, 5, 1, 200, 14, 25, 30, C, "art.bomb", "blind", "invis:0:100", "", "LINGER,EXPANSE,SWIFT", "A smoke cloud: foes inside are blind.");
    s(L, "throat_slit", "Throat Slit", T.n("Assassin"), Shape.BLINK, 16, 2, 1, 0, 18, 14, 35, C, "art.shadowstep", "bleed", "", "", "POTENCY,BLEED,SWIFT", "Appear where you look and cut everything there.");
    s(L, "deadly_poison", "Deadly Poison", T.n("Poisoner"), Shape.SELF, 0, 0, 0, 300, 12, 30, 40, C, "alchemy.brew", "", "venomblade", "", "LINGER,FRUGAL,SWIFT", "Your blades drip poison and wither for 15 seconds.");
    s(L, "death_mark", "Death Mark", T.n("Assassin"), Shape.TARGET, 0, 30, 1, 300, 14, 24, 50, C, "art.shadowstep", "mark mark2", "", "", "LINGER,SWIFT,EXPANSE", "Mark a creature for death: it takes 60% more damage.");
    s(L, "phantom", "Phantom", T.n("Trickster"), Shape.FORM, 0, 0, 0, 300, 36, 60, 60, C, "art.transform_hunter", "", "invis:0:300 speed:2:300 ambushall", "", "LINGER,SWIFT,FRUGAL", "Become a phantom: invisible and every strike from behind.");
  }

  static Spell of(String id) {
    for (var s : ALL) if (s.id.equals(id)) return s;
    return null;
  }

  // ------------------------------------------------------------------ casting

  static float mul(Mod m, Mod want, float v) {
    return m == want ? v : 1;
  }

  /** Casts a spell. Returns false when it found nothing to hit, so nothing is spent. */
  static boolean cast(ServerPlayer p, Spell s, Mod mod) {
    SpellKit.begin();
    Fiends.noted(p, s); // the Limiar's Mirror Double replays the last art cast
    var l = p.level();
    float dmg = s.dmg * mul(mod, Mod.POTENCY, 1.4f) * Mastery.dmg(p, s.id);
    float size = s.size * mul(mod, Mod.EXPANSE, 1.5f);
    int count = s.count + (mod == Mod.ECHO ? 1 : 0) + Mastery.extra(p, s.id);
    int dur = Math.round(s.dur * mul(mod, Mod.LINGER, 1.6f) * Mastery.duration(p, s.id));
    var dust = new DustParticleOptions(s.color, 1.4f);
    var hits = new ArrayList<LivingEntity>();
    var look = p.getLookAngle();
    switch (s.shape) {
      case BOLT -> {
        var aimed = SpellKit.assist(p, look, size);
        for (int i = 0; i < count; i++) {
          var dir = aimed.yRot((i - (count - 1) / 2f) * .07f);
          var m = trace(p, dir, size, s, false, hits);
          ArtFx.shot(p, s, dir, traceEnd, i);
          if (m == null) {
            // a bolt that finds no one bursts where it lands, on anything standing close (the client's cue draws the burst; the server one is for a client without it)
            if (!traceDrawn) SpellKit.impact(l, s.color, traceEnd);
            for (var x : Arts.around(p, traceEnd, 1.8)) if (!hits.contains(x)) {
              m = x;
              break;
            }
          }
          if (m != null) hits.add(m);
        }
      }
      case LANCE -> {
        var aimed = SpellKit.assist(p, look, size);
        trace(p, aimed, size, s, true, hits);
        ArtFx.line(p, s, traceEnd, aimed, hits);
        if (!traceDrawn) SpellKit.impact(l, s.color, traceEnd);
      }
      case CONE -> {
        hits.addAll(Bloodline.ahead(p, size, .5));
        ArtFx.cone(p, s, size, hits);
        SpellCue.send(p,SWEEP,s,p.getEyePosition().add(0,-.4,0),p.getEyePosition().add(look).add(0,-.4,0),size);
        for (int i = -5; i <= 5; i++) {
          var v = look.yRot(i * .1f).scale(size * .7);
          SpellKit.dust(l, dust, p.getX() + v.x, p.getEyeY() - .3 + v.y, p.getZ() + v.z, 3, .2, .2, .2, 0);
        }
      }
      case NOVA -> {
        self(p,s,mod,dur);
        sound(p,s);
        ArtFx.wave(p, s, ArtFx.Phase.WIND, p.position(), size, hits);
        for (int w = 0; w < count; w++) waves.add(new Wave(p, l, s, mod, p.position(), size, l.getGameTime() + w * 10L));
        return true;
      }
      case BURST -> {
        var at = Arts.aim(p, 26);
        self(p,s,mod,dur);
        sound(p,s);
        ArtFx.wave(p, s, ArtFx.Phase.WIND, at, size, hits);
        for (int w = 0; w < count; w++) waves.add(new Wave(p, l, s, mod, at, size, l.getGameTime() + w * 8L));
        return true;
      }
      case CHAIN -> {
        var first = Arts.target(p, 20);
        if (first == null) {
          // nothing under the crosshair: the arc strikes where you point and jumps to the nearest foe there
          var at = Arts.aim(p, 20);
          SpellCue.send(p, chainStyle(s), s, p.getEyePosition(), at, 1);
          SpellKit.impact(l, s.color, at);
          var near = Arts.around(p, at, Math.min(size, 5));
          if (near.isEmpty()) {
            self(p, s, mod, dur);
            sound(p, s);
            return true;
          }
          first = near.get(0);
        }
        LivingEntity cur = first;
        var from = p.getEyePosition();
        for (int i = 0; i < count && cur != null; i++) {
          if (!SpellCue.send(p, chainStyle(s), s, from, cur.getEyePosition(), 1)) SpellKit.streak(l, s.color, from.add(0, -.25, 0), cur.getEyePosition());
          ArtFx.link(p, s, from, cur);
          hits.add(cur);
          from = cur.getEyePosition();
          LivingEntity next = null;
          for (var m : Arts.around(p, cur.position(), size)) if (!hits.contains(m) && (next == null || m.distanceToSqr(cur) < next.distanceToSqr(cur))) next = m;
          cur = next;
        }
      }
      case DASH -> {
        var flat = new Vec3(look.x, 0, look.z).normalize();
        var start = p.position();
        for (double d = .5; d <= size; d += .5) {
          var v = start.add(flat.scale(d));
          if (!l.isEmptyBlock(BlockPos.containing(v.add(0, .5, 0))) || !l.isEmptyBlock(BlockPos.containing(v.add(0, 1.5, 0)))) break;
          p.teleportTo(v.x, v.y, v.z);
          SpellKit.dust(l, dust, v.x, v.y + 1, v.z, 3, .2, .4, .2, 0);
          for (var m : Arts.around(p, v, 1.5)) if (!hits.contains(m)) hits.add(m);
        }
        if (!SpellCue.send(p, BEAM, s, start.add(0, 1, 0), p.position().add(0, 1, 0), 1.2)) SpellCue.send(p, THREAD, s, start.add(0, 1, 0), p.position().add(0, 1, 0), 1);
        ArtFx.dash(p, s, start, p.position(), hits);
      }
      case BLINK -> {
        var at = Arts.aim(p, 16);
        var back = look.scale(-.6);
        SpellCue.send(p,GATE,s,p.position(),p.position(),1);
        SpellKit.dust(l, dust, p.getX(), p.getY() + 1, p.getZ(), 30, .3, .6, .3, 0);
        var origin = p.position();
        p.teleportTo(at.x + back.x, at.y, at.z + back.z);
        SpellKit.dust(l, dust, p.getX(), p.getY() + 1, p.getZ(), 30, .3, .6, .3, 0);
        SpellCue.send(p,GATE,s,p.position(),p.position(),1);
        ArtFx.blink(p, s, ArtFx.Phase.MAIN, origin, p.position());
        hits.addAll(Arts.around(p, p.position(), size));
      }
      case TARGET -> {
        var m = Arts.target(p, size);
        if (m == null) reach(p, s, mod, dmg, hits);
        else {
          // a long shot (Deadeye) is a bolt in flight with an impact; a short one is the old thread
          var muzzle = p.getEyePosition().add(look.scale(.7)).add(0, -.3, 0);
          if (s.size > 6) {
            if (!SpellCue.send(p, BOLT, s, muzzle, m.getEyePosition(), .7)) SpellKit.streak(l, s.color, muzzle, m.getEyePosition());
          } else SpellCue.send(p, THREAD, s, p.getEyePosition(), m.getEyePosition(), 1);
          ArtFx.target(p, s, m);
          hits.add(m);
        }
      }
      case SELF, FORM -> {
        SpellCue.send(p,CROWN,s,p.position(),p.position(),1);
        ArtFx.self(p, s, dur);
      }
      case ZONE -> {
        var at = Arts.aim(p, 20);
        Arts.device(p, at, "zone", dur);
        last.put(p.getUUID(), new Object[] {s, mod});
        ArtFx.zone(p, s, ArtFx.Phase.MAIN, at, size, dur);
        zones.add(new Zone(p.getUUID(), l, s, mod, at, size, l.getGameTime() + dur));
      }
      case SUMMON -> {
        summon(p, s, count, dur);
        SpellCue.send(p,GATE,s,p.position(),p.position(),1);
        ArtFx.self(p, s, dur);
      }
      case TRAP -> {
        var trap = new Zone(p.getUUID(), l, s, mod, p.position(), size, l.getGameTime() + dur);
        traps.add(trap);
        ArtFx.arm(trap, ArtFx.zone(p, s, ArtFx.Phase.MAIN, p.position(), size, dur));
      }
    }
    if (s.shape == Shape.ZONE || s.shape == Shape.TRAP || s.shape == Shape.SUMMON) {
      self(p, s, mod, dur);
      sound(p, s);
      return true;
    }
    for (var m : hits) strike(p, s, mod, m, dmg);
    self(p, s, mod, dur);
    sound(p, s);
    return true;
  }

  /**
   * A single-target spell with nothing under the crosshair. A close one lunges forward and rakes what is in reach; a far one
   * flies to where you point, strikes what stands there, or else leaves a rune that waits for the first foe (see {@link SpellKit#snare}).
   */
  static void reach(ServerPlayer p, Spell s, Mod mod, float dmg, List<LivingEntity> hits) {
    var l = p.level();
    if (s.size <= 6) {
      var from = p.position();
      double moved = SpellKit.lunge(p, Math.min(3.2, s.size));
      var found = SpellKit.cone(p, s.size + 1.2, .35, 1);
      hits.addAll(found);
      var eye = p.getEyePosition().add(0, -.4, 0);
      SpellCue.send(p, SWEEP, s, eye, eye.add(p.getLookAngle()), s.size + 1.2);
      // the rake must be seen even when it finds nothing: a trail of the art's colour along the lunge, a crescent across the reach,
      // sparks where the claws close
      var tint = new DustParticleOptions(s.color, 1.7f);
      for (int i = 0; i <= 4; i++) {
        var v = from.lerp(p.position(), i / 4.0);
        SpellKit.dust(l, tint, v.x, v.y + 1, v.z, 3, .2, .4, .2, 0);
      }
      SpellKit.claw(p, s.color, s.size);
      return;
    }
    var at = Arts.aim(p, s.size);
    var muzzle = p.getEyePosition().add(p.getLookAngle().scale(.7)).add(0, -.3, 0);
    if (!SpellCue.send(p, BOLT, s, muzzle, at, .7)) {
      SpellKit.streak(l, s.color, muzzle, at);
      SpellKit.impact(l, s.color, at);
    }
    var near = Arts.around(p, at, 2.2);
    if (!near.isEmpty()) hits.add(near.get(0));
    else SpellKit.snare(p, at, 3f, 160, s.color, x -> true, x -> strike(p, s, mod, x, dmg));
  }

  /** Storm and arcane chains are jagged lightning; every other chain is drawn as links. */
  static SpellCue.Style chainStyle(Spell s) {
    var e = element(s);
    return e == Element.STORM || e == Element.ARCANE ? LIGHTNING : CHAIN;
  }

  static void sound(ServerPlayer p, Spell s) {
    p.level().playSound(null, p.blockPosition(), Sounds.get(Sounds.ALL.containsKey("skill."+s.id()) ? "skill."+s.id() : s.sound()), SoundSource.PLAYERS, 1.2f, .9f + p.getRandom().nextFloat() * .2f);
  }

  /** Where the last {@link #trace} stopped, for the art props. */
  static Vec3 traceEnd = Vec3.ZERO;
  /** Whether the last {@link #trace} was drawn by the client's cue (its own impact included). */
  static boolean traceDrawn;

  static LivingEntity trace(ServerPlayer p, Vec3 dir, double range, Spell spell, boolean pierce, List<LivingEntity> into) {
    var l=p.level();
    var from=p.getEyePosition();
    var end=from;
    LivingEntity first=null;
    for(double d=1;d<=range;d+=.5){
      var v=from.add(dir.scale(d));
      var pos=BlockPos.containing(v);
      if(!l.getBlockState(pos).getCollisionShape(l,pos).isEmpty())break;
      end=v;
      for(var m:Arts.around(p,v,pierce?1:.6)){
        if(into.contains(m))continue;
        if(!pierce){first=m;break;}
        into.add(m);
      }
      if(first!=null)break;
    }
    traceEnd=end;
    traceDrawn=false;
    if(!end.equals(from)){
      // the client draws the projectile (BOLT) or the beam (BEAM) in layers; the old server streak stays only for a client that cannot
      var tail=from.add(dir.scale(.7));
      traceDrawn=SpellCue.send(p,pierce?BEAM:BOLT,spell,tail,end,1);
      if(!traceDrawn) SpellKit.streak(l,spell.color,tail.add(0,-.25,0),end);
    }
    return first;
  }

  static boolean slowed(LivingEntity m) {
    return m.hasEffect(SLOWNESS);
  }

  /** Damage and on-hit effects for one creature. */
  static void strike(ServerPlayer p, Spell s, Mod mod, LivingEntity m, float dmg) {
    strike(p, s, mod, m, dmg, 0);
  }

  /** {@code gap} above 0 is a repeating source (a zone): its hits are spaced per target and respect hit immunity. */
  static void strike(ServerPlayer p, Spell s, Mod mod, LivingEntity m, float dmg, int gap) {
    var l = p.level();
    float amount = dmg;
    if (mod == Mod.SHATTER && slowed(m)) amount *= 1.6f;
    if (amount > 0 && hit(p, m, amount, element(s), "art:" + s.id, gap)) {
      int steal = 0;
      for (String fx : s.fx) if (fx.startsWith("lifesteal:")) steal = Integer.parseInt(fx.substring(10));
      if (mod == Mod.LEECH) steal += 25;
      if (steal > 0) p.heal(amount * steal / 100f);
    }
    int ticks = Math.round(80 * mul(mod, Mod.LINGER, 1.5f));
    for (String fx : s.fx) apply(p, m, fx, ticks, s.dur > 0 ? s.dur : 200);
    if (mod != null) switch (mod) {
      case BLEED -> apply(p, m, "bleed", ticks, 0);
      case FROST -> apply(p, m, "slow:3", ticks, 0);
      case SEAR -> apply(p, m, "burn", ticks, 0);
      case VENOM -> {
        apply(p, m, "poison", ticks, 0);
        apply(p, m, "wither", ticks, 0);
      }
      default -> {}
    }
    SpellKit.dust(l, new DustParticleOptions(s.color, 1.6f), m.getX(), m.getEyeY(), m.getZ(), 8, .25, .3, .25, 0);
  }

  static void apply(ServerPlayer p, LivingEntity m, String fx, int ticks, int dur) {
    String[] k = fx.split(":");
    int amp = k.length > 1 && !k[0].equals("lifesteal") ? Integer.parseInt(k[1]) : 0;
    switch (k[0]) {
      case "bleed" -> {
        m.getPersistentData().putLong("noctisBleed", m.level().getGameTime() + ticks);
        m.getPersistentData().putString("noctisBleedBy", p.getStringUUID());
      }
      case "burn" -> m.igniteForSeconds(ticks / 20f);
      case "slow" -> buff(m, SLOWNESS, ticks, amp);
      case "weak" -> buff(m, WEAKNESS, ticks, amp);
      case "poison" -> buff(m, POISON, ticks, amp);
      case "wither" -> buff(m, WITHER, ticks, amp);
      case "blind" -> buff(m, BLINDNESS, ticks, 0);
      case "root" -> buff(m, SLOWNESS, Math.max(60, ticks), 9);
      case "stun" -> {
        buff(m, SLOWNESS, 40, 9);
        buff(m, WEAKNESS, 40, 4);
      }
      case "knockup" -> {
        m.push(0, .7, 0);
        m.hurtMarked = true;
      }
      case "pull" -> {
        var to = p.position().subtract(m.position()).normalize();
        m.push(to.x * 1.2, .3, to.z * 1.2);
        m.hurtMarked = true;
      }
      case "fear" -> {
        var away = m.position().subtract(p.position()).normalize();
        m.push(away.x * 1.3, .3, away.z * 1.3);
        m.hurtMarked = true;
        if (m instanceof Mob mob) mob.setTarget(null);
      }
      case "taunt" -> {
        if (m instanceof Mob mob) mob.setTarget(p);
      }
      case "mark", "mark2" -> {
        m.getPersistentData().putLong("noctisMarked", m.level().getGameTime() + Math.max(dur, 200));
        if (k[0].equals("mark2")) m.getPersistentData().putLong("noctisDoomed", m.level().getGameTime() + Math.max(dur, 200));
        buff(m, GLOWING, Math.max(dur, 200), 0);
      }
      case "sic" -> {
        for (var w : m.level().getEntitiesOfClass(net.minecraft.world.entity.animal.wolf.Wolf.class, p.getBoundingBox().inflate(24), w -> w.isOwnedBy(p))) w.setTarget(m);
      }
      case "charm" -> {
        if (m instanceof Mob mob) {
          mob.getPersistentData().putLong("noctisPuppet", m.level().getGameTime() + Math.max(dur, 200));
          mob.getPersistentData().putString("noctisPuppetOwner", p.getStringUUID());
          mob.setTarget(null);
          buff(mob, GLOWING, Math.max(dur, 200), 0);
        }
      }
      default -> {}
    }
  }

  static Holder<MobEffect> effect(String id) {
    return switch (id) {
      case "strength" -> STRENGTH;
      case "resist" -> RESISTANCE;
      case "regen" -> REGENERATION;
      case "speed" -> SPEED;
      case "haste" -> HASTE;
      case "jump" -> JUMP_BOOST;
      case "invis" -> INVISIBILITY;
      case "slow" -> SLOWNESS;
      default -> null;
    };
  }

  /** Effects on the caster. */
  static void self(ServerPlayer p, Spell s, Mod mod, int dur) {
    int time = dur > 0 ? dur : 200;
    for (String fx : s.self) {
      String[] k = fx.split(":");
      var e = effect(k[0]);
      if (e != null) {
        int ticks = k.length > 2 ? Math.round(Integer.parseInt(k[2]) * mul(mod, Mod.LINGER, 1.6f)) : time;
        buff(p, e, ticks, Integer.parseInt(k[1]));
        continue;
      }
      switch (k[0]) {
        case "absorb" -> SpellKit.shield(p, Float.parseFloat(k[1]) * mul(mod, Mod.POTENCY, 1.4f), 600);
        case "heal" -> p.heal(Float.parseFloat(k[1]) * mul(mod, Mod.POTENCY, 1.4f));
        case "healallies" -> {
          for (var pl : p.level().getEntitiesOfClass(net.minecraft.world.entity.player.Player.class, p.getBoundingBox().inflate(8))) pl.heal(6);
        }
        case "cleanse" -> {
          p.removeEffect(POISON);
          p.removeEffect(WITHER);
          p.removeEffect(WEAKNESS);
          p.removeEffect(SLOWNESS);
        }
        case "flight" -> {
          data(p).putLong("spellflight", now(p) + time);
          p.getAbilities().mayfly = true;
          p.onUpdateAbilities();
        }
        case "scale" -> {
          data(p).putLong("spellscale", now(p) + time);
          data(p).putDouble("spellscaleV", Double.parseDouble(k[1]));
        }
        case "ambush" -> data(p).putLong("ambush", now(p) + 100);
        case "ambushall", "lifesteal", "artpower", "frostaura", "healaura", "deadeye", "venomblade", "thorns", "packbuff", "decoy", "nightsight", "knockres" ->
            data(p).putLong("sp_" + k[0], now(p) + time);
        default -> {}
      }
    }
    if (s.shape == Shape.FORM) {
      SpellKit.dust(p.level(), new DustParticleOptions(s.color, 2f), p.getX(), p.getY() + 1.2, p.getZ(), 120, .7, 1.2, .7, 0);
      data(p).putInt("spellform", s.line + 1);
    }
  }

  // ------------------------------------------------------------------ waves, zones, traps, summons

  record Wave(ServerPlayer p, ServerLevel origin, Spell s, Mod mod, Vec3 at, float size, long when) {}

  record Zone(UUID owner, ServerLevel origin, Spell s, Mod mod, Vec3 at, float size, long until) {}

  /** Ticks between two hits of one zone art on one target, however many zones overlap. */
  static final int ZONE_GAP = 15;
  static final List<Wave> waves = new ArrayList<>();
  static final List<Zone> zones = new ArrayList<>();
  static final List<Zone> traps = new ArrayList<>();
  static final Map<UUID, Object[]> last = new HashMap<>();

  static void summon(ServerPlayer p, Spell s, int count, int dur) {
    var l = p.level();
    String ally = Minions.of(s.id);
    if (ally != null) {
      float mastery = Mastery.dmg(p, s.id);
      // Ghosts and swarms are cheap to call and easy to lose: they come in numbers.
      for (int i = 0; i < count; i++) Minions.spawn(p, ally, i, count, dur, mastery);
      return;
    }
    for (int i = 0; i < count; i++) {
      if (s.summon.equals("sentry")) {
        var spot = p.position().add(p.getLookAngle().x * 1.5 + i, 0, p.getLookAngle().z * 1.5);
        Arts.device(p, spot, "sentry", dur);
        ArtFx.turret(p, spot, dur, Mastery.level(p, s.id));
        continue;
      }
      if (s.summon.equals("wolf")) {
        var wolf = EntityType.WOLF.create(l, EntitySpawnReason.MOB_SUMMONED);
        if (wolf == null) continue;
        wolf.snapTo(p.getX() + (i - count / 2.0) * 1.5, p.getY(), p.getZ() + 1.5, p.getYRot(), 0);
        wolf.tame(p);
        wolf.getPersistentData().putLong("noctisSpirit", l.getGameTime() + dur);
        wolf.setCustomName(T.tr("§bSpirit Wolf"));
        wolf.getAttribute(net.minecraft.world.entity.ai.attributes.Attributes.MAX_HEALTH).setBaseValue(30);
        wolf.setHealth(30);
        wolf.getAttribute(net.minecraft.world.entity.ai.attributes.Attributes.ATTACK_DAMAGE).setBaseValue(7);
        l.addFreshEntity(wolf);
        continue;
      }
      EntityType<? extends Mob> type = switch (s.summon) {
        case "vindicator" -> EntityType.VINDICATOR;
        case "skeleton" -> EntityType.SKELETON;
        case "iron_golem" -> EntityType.IRON_GOLEM;
        case "zombie" -> EntityType.ZOMBIE;
        case "polar_bear" -> EntityType.POLAR_BEAR;
        case "bee" -> EntityType.BEE;
        default -> EntityType.VEX;
      };
      var m = type.create(l, EntitySpawnReason.MOB_SUMMONED);
      if (m == null) continue;
      m.snapTo(p.getX() + (i - count / 2.0) * 1.5, p.getY() + (type == EntityType.VEX || type == EntityType.BEE ? 1 : 0), p.getZ() + 1.5, p.getYRot(), 0);
      if (type == EntityType.ZOMBIE) {
        m.setItemSlot(net.minecraft.world.entity.EquipmentSlot.HEAD, new net.minecraft.world.item.ItemStack(net.minecraft.world.item.Items.LEATHER_HELMET));
        buff(m, FIRE_RESISTANCE, dur, 0);
      }
      m.getPersistentData().putLong("noctisPuppet", l.getGameTime() + dur);
      m.getPersistentData().putString("noctisPuppetOwner", p.getStringUUID());
      m.getPersistentData().putBoolean("noctisSummon", true);
      m.setCustomName(T.tr("§7%s", T.k("noctis.art." + s.id + ".name", s.name)));
      if (m instanceof net.minecraft.world.entity.raid.Raider r) r.setCanJoinRaid(false);
      l.addFreshEntity(m);
      SpellKit.dust(l, new DustParticleOptions(s.color, 1.5f), m.getX(), m.getY() + 1, m.getZ(), 30, .3, .6, .3, 0);
    }
  }

  static void tick(net.neoforged.neoforge.event.tick.ServerTickEvent.Post e) {
    if (waves.isEmpty() && zones.isEmpty() && traps.isEmpty()) return;
    var server = e.getServer();
    waves.removeIf(w -> {
      var l = w.p.level();
      if(w.p.isRemoved() || l!=w.origin)return true;
      if(l.getGameTime()<w.when)return false;
      float dmg = w.s.dmg * mul(w.mod, Mod.POTENCY, 1.4f) * Mastery.dmg(w.p, w.s.id);
      SpellCue.send(w.p,w.s.shape==Shape.NOVA?WAVE:SHARDS,w.s,w.at,w.at,w.size);
      var struck = Arts.around(w.p, w.at, w.size);
      ArtFx.wave(w.p, w.s, ArtFx.Phase.MAIN, w.at, w.size, struck);
      for (var m : struck) strike(w.p, w.s, w.mod, m, dmg);
      return true;
    });
    for (var list : List.of(zones, traps))
      list.removeIf(z -> {
        var p = server.getPlayerList().getPlayer(z.owner);
        if (p == null) {
          if (list == traps) ArtFx.disarm(z);
          return true;
        }
        var l = p.level();
        if (l!=z.origin || l.getGameTime() > z.until) {
          if (list == traps) ArtFx.disarm(z);
          return true;
        }
        var dust = new DustParticleOptions(z.s.color, 1.2f);
        if (list == traps) {
          if (l.getGameTime() % 10 == 0) SpellKit.dust(l, dust, z.at.x, z.at.y + .1, z.at.z, 3, .25, 0, .25, 0);
          var prey = Arts.around(p, z.at, 1.4);
          if (prey.isEmpty()) return false;
          float dmg = z.s.dmg * mul(z.mod, Mod.POTENCY, 1.4f) * Mastery.dmg(p, z.s.id);
          for (var m : Arts.around(p, z.at, z.size)) strike(p, z.s, z.mod, m, dmg);
          SpellCue.send(p,SHARDS,z.s,z.at,z.at,z.size);
          ArtFx.disarm(z);
          ArtFx.zone(p, z.s, ArtFx.Phase.TRIGGER, z.at, z.size, 0);
          SpellKit.dust(l, ParticleTypes.EXPLOSION, z.at.x, z.at.y + .5, z.at.z, 2, .3, .3, .3, 0);
          l.playSound(null, BlockPos.containing(z.at), Sounds.get(Sounds.ALL.containsKey("skill."+z.s.id()) ? "skill."+z.s.id() : z.s.sound()), SoundSource.PLAYERS, 1.2f, 1);
          return true;
        }
        if ((z.until-l.getGameTime())%20==19) {
          SpellCue.send(p,FIELD,z.s,z.at,z.at,z.size);
          ArtFx.zone(p, z.s, ArtFx.Phase.PULSE, z.at, z.size, 0);
        }
        if (l.getGameTime() % 20 == 0) {
          float dmg = z.s.dmg * mul(z.mod, Mod.POTENCY, 1.4f) * Mastery.dmg(p, z.s.id);
          for (var m : Arts.around(p, z.at, z.size)) strike(p, z.s, z.mod, m, dmg, ZONE_GAP);
          for (String fx : z.s.self)
            if (p.distanceToSqr(z.at) <= z.size * z.size) {
              if (fx.startsWith("heal:")) {
                p.heal(Float.parseFloat(fx.substring(5)));
                for (var pl : l.getEntitiesOfClass(net.minecraft.world.entity.player.Player.class, new AABB(z.at, z.at).inflate(z.size))) pl.heal(Float.parseFloat(fx.substring(5)));
              } else if (effect(fx.split(":")[0]) != null) buff(p, effect(fx.split(":")[0]), 30, Integer.parseInt(fx.split(":")[1]));
            }
        }
        return false;
      });
  }

  /** Lasting self effects of spells and forms. */
  static void player(net.neoforged.neoforge.event.tick.PlayerTickEvent.Post e) {
    if (!(e.getEntity() instanceof ServerPlayer p)) return;
    if (data(p).contains("spellflight") && !active(p, "spellflight")) {
      data(p).remove("spellflight");
      if (!p.isCreative() && !p.isSpectator() && !active(p, "batform")) {
        p.getAbilities().mayfly = false;
        p.getAbilities().flying = false;
        p.onUpdateAbilities();
        buff(p, SLOW_FALLING, 100, 0);
      }
    }
    double scale = active(p, "spellscale") ? data(p).getDoubleOr("spellscaleV", 0) : 0;
    Bloodline.modifier(p, net.minecraft.world.entity.ai.attributes.Attributes.SCALE, "spell_form", scale,
        net.minecraft.world.entity.ai.attributes.AttributeModifier.Operation.ADD_MULTIPLIED_TOTAL);
    if (p.tickCount % 20 != 0) return;
    var l = p.level();
    if (active(p, "sp_frostaura")) for (var m : Arts.around(p, p.position(), 5)) buff(m, SLOWNESS, 30, 2);
    if (active(p, "sp_healaura")) for (var pl : l.getEntitiesOfClass(net.minecraft.world.entity.player.Player.class, p.getBoundingBox().inflate(6))) pl.heal(1);
    if (active(p, "sp_nightsight")) buff(p, NIGHT_VISION, 260, 0);
    if (active(p, "sp_knockres")) buff(p, RESISTANCE, 30, 0);
    if (active(p, "sp_decoy")) for (var m : l.getEntitiesOfClass(Mob.class, p.getBoundingBox().inflate(16), x -> x.getTarget() == p)) m.setTarget(null);
  }

  /** Damage riders from lasting spells. */
  static void outgoing(net.neoforged.neoforge.event.entity.living.LivingIncomingDamageEvent e) {
    var t = e.getEntity();
    if (t.getPersistentData().getLongOr("noctisDoomed", 0) > t.level().getGameTime()) e.setAmount(e.getAmount() * 1.3f);
    if (e.getSource().getEntity() instanceof ServerPlayer p) {
      float amount = e.getAmount();
      if (active(p, "sp_artpower") && data(p).getLongOr("artcast", -1) == now(p)) amount *= 1.4f;
      if (active(p, "sp_deadeye") && e.getSource().getDirectEntity() != p) amount *= 1.5f;
      if (active(p, "sp_ambushall") && e.getSource().getDirectEntity() == p) amount *= 1.6f;
      if (active(p, "sp_venomblade") && e.getSource().getDirectEntity() == p) {
        buff(t, POISON, 80, 1);
        buff(t, WITHER, 80, 0);
      }
      if (active(p, "sp_lifesteal")) p.heal(amount * .15f);
      e.setAmount(amount);
    }
    if (t instanceof ServerPlayer p && active(p, "sp_thorns") && e.getSource().getEntity() instanceof LivingEntity a && a != p)
      a.hurtServer(p.level(), p.damageSources().thorns(p), 3);
  }

  static void init() {
    ArtFx.init();
    var bus = net.neoforged.neoforge.common.NeoForge.EVENT_BUS;
    bus.addListener(net.neoforged.neoforge.event.tick.ServerTickEvent.Post.class, Perf.w("Spellcraft.tick", Spellcraft::tick));
    bus.addListener((net.neoforged.neoforge.event.server.ServerStoppedEvent e)->{
      waves.clear(); zones.clear(); traps.clear(); last.clear(); clearGates();
    });
    bus.addListener(net.neoforged.neoforge.event.tick.PlayerTickEvent.Post.class, Perf.w("Spellcraft.player", Spellcraft::player));
    bus.addListener(Spellcraft::outgoing);
  }

  // ------------------------------------------------------------------ the one damage path

  /** What a hit is made of. It picks the on-hit multipliers (holy against the undead, silver against the cursed) and the combos. */
  enum Element { PHYS, BLOOD, SHADOW, FROST, NATURE, STORM, FIRE, HOLY, SILVER, ARCANE }

  /**
   * Optional hook for the system that grows the player's strength (wt/might): returns a multiplier applied to every spell,
   * art and innate power the player deals. Null (the default) or a bad value means 1.
   */
  static volatile java.util.function.ToDoubleFunction<ServerPlayer> powerHook;

  /** The player's power multiplier from the optional {@link #powerHook}; 1.0 when none is installed. */
  static float powerMult(ServerPlayer p) {
    var hook = powerHook;
    if (hook == null) return 1f;
    try {
      double v = hook.applyAsDouble(p);
      return Double.isFinite(v) && v > 0 ? (float) Math.min(v, 25) : 1f;
    } catch (RuntimeException e) {
      return 1f;
    }
  }

  /** Duellists: both players need this flag, set for a while by {@link #duel}, before spells may hurt each other (and only with the spellPvp config). */
  static void duel(ServerPlayer p, int ticks) {
    p.getPersistentData().putLong("noctisDuel", p.level().getGameTime() + ticks);
  }

  static boolean duelist(ServerPlayer p) {
    return p.getPersistentData().getLongOr("noctisDuel", 0) > p.level().getGameTime();
  }

  /**
   * Whether a spell may harm this creature: no allies, pets, summons, townsfolk, armour stands or other players. The one exception is the
   * server option spellPvp (default off): two flagged duellists who vanilla PvP lets hurt each other.
   */
  static boolean foe(ServerPlayer p, LivingEntity t) {
    if (t instanceof ServerPlayer o) return o != p && t.isAlive() && Config.spellPvp() && duelist(p) && duelist(o) && p.canHarmPlayer(o);
    if (t == null || !Bloodline.foe(t, p) || t instanceof ArmorStand) return false;
    if (t instanceof net.minecraft.world.entity.npc.Npc && !(t instanceof Mob m && m.getTarget() == p)) return false;
    var d = t.getPersistentData();
    if (d.getLongOr("noctisPuppet", 0) > t.level().getGameTime() && p.getStringUUID().equals(d.getStringOr("noctisPuppetOwner", ""))) return false;
    return !(t instanceof Minions.Minion m && p.getUUID().equals(m.owner));
  }

  static final Element[] LINE_ELEMENT = {
    Element.BLOOD, Element.SHADOW, Element.BLOOD, Element.PHYS, Element.FROST, Element.ARCANE, Element.PHYS, Element.NATURE,
    Element.HOLY, Element.SILVER, Element.ARCANE, Element.SHADOW, Element.STORM
  };

  /** The element of a bloodline art: holy and silver and fire by what it does, else by its house. */
  static Element element(Spell s) {
    for (String fx : s.fx) if (fx.equals("holy")) return Element.HOLY;
    for (String fx : s.fx) if (fx.equals("silver")) return Element.SILVER;
    for (String fx : s.fx) if (fx.equals("burn")) return Element.FIRE;
    return s.line >= 0 && s.line < LINE_ELEMENT.length ? LINE_ELEMENT[s.line] : Element.PHYS;
  }

  /** Total multiplier the combos may add to one hit. */
  static final float COMBO_CAP = 1.8f;

  /**
   * A single hit never takes more than this share of the target's health (or {@link #hitFloor}, whichever is more): a runaway multiplier cannot
   * one-shot a boss. The floor of 40 is for creatures too small for a share to mean anything; it grows with the caster ({@link #hitFloor}),
   * because a fixed 40 clipped every art of a veteran (x8 and more) to a third of one sword blow against an ordinary 140 health native.
   */
  static final float HIT_SHARE = .25f, HIT_FLOOR = 40f;

  /** The per-hit floor for a caster whose spells are multiplied by {@code mult}: 40 up to x2, then in step with the multiplier (x10 gives 200), never more than 200: under a quarter of a 1024 boss bar (256), so no boss is ever one-shot however big the multiplier. */
  static float hitFloor(float mult) {
    return Math.min(HIT_FLOOR * 5, HIT_FLOOR * Math.max(1f, mult / 2f));
  }
  /**
   * A flat amount scaled once by the caster's spell power and held under the per-hit floor: for the damage that is not dealt through
   * {@link #hit} (an arrow or a bleed tick that carries its own damage). Everything else of an art goes through {@link #hit}; nothing
   * may multiply by {@link #powerMult} and then call it.
   */
  static float scaled(ServerPlayer p, float base) {
    float mult = powerMult(p);
    return Math.min(base * mult, hitFloor(mult));
  }

  /** At most this many spell hits from one caster land on one target in one second, whatever their sources. */
  static final int HITS_PER_SECOND = 16;

  private record Gate(UUID caster, String key, UUID target) {}

  /** Last tick of each (caster, spell, target) gated hit, and the one-second windows of the backstop. */
  static final HashMap<Gate, Long> GAPS = new HashMap<>();
  static final HashMap<Gate, int[]> WINDOW = new HashMap<>();

  static void clearGates() {
    GAPS.clear();
    WINDOW.clear();
  }

  private static boolean gated(ServerPlayer p, LivingEntity t, String key, int gap, long gt) {
    if (GAPS.size() > 1024) GAPS.values().removeIf(v -> v < gt - 400);
    if (WINDOW.size() > 1024) WINDOW.values().removeIf(v -> v[0] < gt - 40);
    if (key != null && gap > 0) {
      var k = new Gate(p.getUUID(), key, t.getUUID());
      Long last = GAPS.get(k);
      if (last != null && gt - last < gap) return false;
      GAPS.put(k, gt);
    }
    var w = WINDOW.computeIfAbsent(new Gate(p.getUUID(), "", t.getUUID()), x -> new int[] {(int) gt, 0});
    if (gt - w[0] >= 20) {
      w[0] = (int) gt;
      w[1] = 0;
    }
    return ++w[1] <= HITS_PER_SECOND;
  }

  /**
   * THE damage method of every art and power: one discrete hit (a bolt, a shock, a nova, a landing). Applies friend/foe filtering, the
   * powerHook, the element's multipliers and the status combos: a bleeding foe hit by fire or light is cauterised (+30%), a frozen or
   * rooted foe hit by something heavy shatters (+35%), and a foe still shrouded by Gloom takes +40% from blood and shadow. Physical
   * elements (PHYS, SILVER) are armour-piercing, not armour-ignoring: half of the target's armour counts. Hit immunity is reset for
   * discrete hits so every bolt of a volley lands; anything that repeats must use {@link #hit(ServerPlayer, LivingEntity, float, Element, String, int)}.
   * Returns whether the creature took damage.
   */
  static boolean hit(ServerPlayer p, LivingEntity t, float base, Element el) {
    return hit(p, t, base, el, null, 0);
  }

  /**
   * A repeating hit (a field, zone, aura or channel): the same caster's spell {@code key} hurts the same target at most once every
   * {@code gap} ticks however many fields or pulses overlap, and the target's hit immunity is respected (not reset). A gap of 0 is a
   * discrete hit.
   */
  static boolean hit(ServerPlayer p, LivingEntity t, float base, Element el, String key, int gap) {
    if (base <= 0 || !t.isAlive() || !foe(p, t)) return false;
    var l = p.level();
    long gt = l.getGameTime();
    if (!gated(p, t, key, gap, gt)) return false;
    float mult = powerMult(p);
    float amount = base * mult;
    switch (el) {
      case HOLY -> {
        if (t.is(net.minecraft.tags.EntityTypeTags.UNDEAD) || Alchemy.vampire(t)) amount *= 2;
      }
      case SILVER -> {
        if (Bloodline.silverFoe(t)) amount *= 1.5f;
      }
      default -> {}
    }
    float combo = 1;
    var d = t.getPersistentData();
    if ((el == Element.FIRE || el == Element.HOLY) && d.getLongOr("noctisBleed", 0) > gt) {
      combo *= 1.3f;
      d.remove("noctisBleed");
      t.igniteForSeconds(2);
      SpellKit.dust(l, ParticleTypes.FLAME, t.getX(), t.getY() + 1, t.getZ(), 10, .25, .4, .25, .04);
    }
    var slow = t.getEffect(SLOWNESS);
    if (slow != null && slow.getAmplifier() >= 3 && (el == Element.PHYS || el == Element.STORM || el == Element.SILVER || el == Element.ARCANE)) {
      combo *= 1.35f;
      t.removeEffect(SLOWNESS);
      SpellKit.dust(l, ParticleTypes.SNOWFLAKE, t.getX(), t.getY() + 1, t.getZ(), 18, .3, .5, .3, .08);
    }
    if ((el == Element.BLOOD || el == Element.SHADOW) && d.getLongOr("noctisGloom", 0) > gt) {
      combo *= 1.4f;
      d.remove("noctisGloom");
      SpellKit.dust(l, ParticleTypes.SOUL, t.getX(), t.getY() + 1, t.getZ(), 6, .25, .4, .25, .03);
    }
    amount *= Math.min(combo, COMBO_CAP);
    var src = p.damageSources().indirectMagic(p, p);
    if (el == Element.PHYS || el == Element.SILVER) {
      float after = net.minecraft.world.damagesource.CombatRules.getDamageAfterAbsorb(t, amount, src, (float) t.getArmorValue(), (float) t.getAttributeValue(net.minecraft.world.entity.ai.attributes.Attributes.ARMOR_TOUGHNESS));
      amount = (amount + after) / 2; // half of the armour counts
    }
    amount = Math.min(amount, Math.max(hitFloor(mult), t.getMaxHealth() * HIT_SHARE));
    Web.casting(p);
    if (gap <= 0) t.invulnerableTime = 0;
    boolean hurt = t.hurtServer(l, src, amount);
    if (hurt && gap <= 0) Glyphs.rider(p, t, base, el, amount);
    return hurt;
  }

  /**
   * The one line the old signature arts of {@code Bloodline.art} need (docs/POWERS.md "Integration"): replaces
   * {@code m.hurtServer(l, p.damageSources().playerAttack(p), X)} and the {@code indirectMagic} variants with
   * {@code Spellcraft.legacyHit(p, m, X, line)}. The element comes from the bloodline's house (holy for Dawn, silver for Gunwardens),
   * so friends, the power hook, combos, armour and hit caps all apply.
   */
  static boolean legacyHit(ServerPlayer p, LivingEntity m, float base, int line) {
    var el = line >= 0 && line < LINE_ELEMENT.length ? LINE_ELEMENT[line] : Element.PHYS;
    return hit(p, m, base, el);
  }

  /**
   * Nightblade's signature art with nobody to step behind (docs/POWERS.md section 8): instead of "No target in sight." a six-block dash
   * through shadow that cuts what it passes and primes the ambush. {@code Bloodline.art} calls it where it used to refuse.
   */
  static void shadowDash(ServerPlayer p) {
    var l = p.level();
    var start = p.position();
    SpellKit.begin();
    SpellKit.dust(l, ParticleTypes.LARGE_SMOKE, start.x, start.y + 1, start.z, 20, .3, .5, .3, .02);
    double moved = SpellKit.lunge(p, 6);
    var end = p.position();
    var cut = new HashSet<LivingEntity>();
    int steps = Math.max(1, (int) Math.ceil(moved));
    for (int i = 0; i <= steps; i++) {
      var v = start.lerp(end, (double) i / steps);
      if (i % 2 == 0) SpellKit.dust(l, ParticleTypes.LARGE_SMOKE, v.x, v.y + 1, v.z, 4, .2, .4, .2, .02);
      for (var m : SpellKit.foes(p, v.add(0, 1, 0), 1.5, 4)) if (cut.add(m)) legacyHit(p, m, 6, Bloodline.NIGHTBLADE);
    }
    SpellKit.dust(l, ParticleTypes.LARGE_SMOKE, end.x, end.y + 1, end.z, 20, .3, .5, .3, .02);
    data(p).putLong("ambush", now(p) + 60);
    l.playSound(null, p.blockPosition(), Sounds.get("art.shadowstep"), SoundSource.PLAYERS, 1, 1);
  }

  // ------------------------------------------------------------------ player choices

  static Mod mod(ServerPlayer p, Spell s) {
    int i = data(p).getIntOr("mod." + s.id, -1);
    return i >= 0 && i < s.mods.length ? s.mods[i] : null;
  }
}
