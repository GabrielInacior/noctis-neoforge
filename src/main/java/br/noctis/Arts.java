package br.noctis;

import static br.noctis.Noctis.*;
import static net.minecraft.world.effect.MobEffects.*;

import java.util.*;
import net.minecraft.core.BlockPos;
import net.minecraft.core.particles.DustParticleOptions;
import net.minecraft.core.particles.ParticleOptions;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.network.FriendlyByteBuf;
import net.minecraft.network.codec.StreamCodec;
import net.minecraft.network.protocol.common.custom.CustomPacketPayload;
import net.minecraft.resources.Identifier;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.sounds.SoundSource;
import net.minecraft.world.effect.MobEffects;
import net.minecraft.world.entity.EntitySpawnReason;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.entity.decoration.ArmorStand;
import net.minecraft.world.entity.monster.Monster;
import net.minecraft.world.level.ClipContext;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.HitResult;
import net.minecraft.world.phys.Vec3;
import net.neoforged.neoforge.common.NeoForge;
import net.neoforged.neoforge.event.tick.EntityTickEvent;
import net.neoforged.neoforge.event.tick.PlayerTickEvent;

/**
 * The art library: twelve arts per pact beyond the five innate ones, unlocked by Blood Level and
 * equipped into any of the five wheel slots. Vampires work blood, shapes and minds; werewolves
 * fight with claw, shape and druid magic; hunters set traps, use gadgets and fight with craft.
 */
final class Arts {
  enum Kind { ATTACK, FORM, BUFF, CONTROL, SUMMON, TRAP }

  /** line is -1 for arts every member of the pact can learn, else the bloodline index. */
  record Art(int pact, String id, String name, Kind kind, int level, int cost, int cooldown, String info, int line, String archetype) {
    /** Name and description as Components (noctis.art.&lt;id&gt;.name / .info) or Strings in the client's language. */
    net.minecraft.network.chat.MutableComponent title() {
      return T.k("noctis.art." + id + ".name", name);
    }

    net.minecraft.network.chat.MutableComponent desc() {
      return T.k("noctis.art." + id + ".info", info);
    }

    String label() {
      return TC.k("noctis.art." + id + ".name", name);
    }

    String text() {
      return TC.k("noctis.art." + id + ".info", info);
    }
  }

  static final List<Art> ALL = new ArrayList<>();

  static void a(int pact, String id, String name, Kind kind, int level, int cost, int cd, String info) {
    ALL.add(new Art(pact, id, name, kind, level, cost, cd, info, -1, T.n("Pact")));
  }

  static {
    // Each pact's innate form: the one every character learns first, bound to the form slot.
    a(1, "nightwing_form", "Nightwing", Kind.FORM, 1, 30, 35, "Take your sire's shape: a bat at first, a half-form and finally the full monster of your bloodline as you grow. Flight, speed and fangs.");
    a(2, "direwolf_form", "Direwolf", Kind.FORM, 1, 30, 35, "Become the beast of your pack: a wolf at first, then a hulking half-wolf and finally the full monster. Speed, leaps and savage bites.");
    a(3, "warden_form", "Warden Plate", Kind.FORM, 1, 30, 35, "Don your order's full battle armour: a sealed helm, no face, no mercy. Resistance, speed and a glow that unmasks monsters.");
    // Vampire: blood, forms and dominion.
    a(1, "hemorrhage_lance", "Hemorrhage Lance", Kind.ATTACK, 5, 12, 6, "A spear of blood pierces every foe in a line for 9 damage and makes them bleed.");
    a(1, "crimson_nova", "Crimson Nova", Kind.ATTACK, 10, 18, 12, "Blood bursts outward for 7 damage. Heal 2 per foe struck.");
    a(1, "bat_form", "Bat Form", Kind.FORM, 15, 25, 30, "Become a swarm of bats: true flight, invisibility and speed for 8 seconds.");
    a(1, "mist_form", "Mist Form", Kind.FORM, 18, 20, 25, "Dissolve into mist: untouchable for 3 seconds and swift for 6.");
    a(1, "sanguine_shield", "Sanguine Shield", Kind.BUFF, 20, 15, 20, "A shell of blood absorbs damage equal to half your missing health.");
    a(1, "blood_puppet", "Blood Puppet", Kind.CONTROL, 25, 22, 25, "Seize a monster's blood: it fights for you for 12 seconds.");
    a(1, "exsanguinate", "Exsanguinate", Kind.ATTACK, 30, 20, 14, "Drain one creature over 3 seconds: 4 damage a second, all of it healing you.");
    a(1, "night_veil", "Night Veil", Kind.CONTROL, 35, 24, 30, "Blind monsters within 9 blocks for 6 seconds; you gain Strength in the dark.");
    a(1, "blood_rain", "Blood Rain", Kind.ATTACK, 40, 28, 24, "Red rain falls where you look: 3 damage every half second for 5 seconds.");
    a(1, "gaze_of_command", "Gaze of Command", Kind.CONTROL, 45, 18, 30, "Freeze every mortal and monster around you for 4 seconds. Calms Exposure by 10.");
    a(1, "thrall_call", "Call the Thralls", Kind.SUMMON, 50, 30, 45, "Raise three blood thralls that hunt monsters for 30 seconds.");
    a(1, "ancient_form", "Ancient Form", Kind.FORM, 60, 40, 60, "Take the shape of your sire: huge, strong and hard to wound for 12 seconds.");
    // Werewolf: claw, shape and the druid's craft.
    a(2, "maul", "Maul", Kind.ATTACK, 5, 10, 5, "Three raking blows on the creature in front of you, 5 damage each.");
    a(2, "feral_leap", "Feral Leap", Kind.ATTACK, 10, 14, 8, "Leap to where you look and crash down for 8 damage around you.");
    a(2, "wolf_form", "True Wolf", Kind.FORM, 15, 20, 25, "Run on four legs: Speed III, Jump II and savage bites for 15 seconds.");
    a(2, "entangling_roots", "Entangling Roots", Kind.CONTROL, 18, 16, 16, "Roots seize every foe within 7 blocks for 4 seconds.");
    a(2, "alpha_howl", "Alpha Howl", Kind.BUFF, 20, 18, 25, "Monsters flee from you; you and your wolves gain Strength II for 10 seconds.");
    a(2, "thorn_volley", "Thorn Volley", Kind.ATTACK, 25, 15, 9, "A fan of thorns: 6 damage and poison to everything ahead.");
    a(2, "moonwell", "Moonwell", Kind.BUFF, 30, 22, 30, "Moonlight pools around you: heals you and allies 2 health a second for 6 seconds.");
    a(2, "stormcaller", "Stormcaller", Kind.ATTACK, 35, 26, 22, "Call lightning on the three nearest monsters.");
    a(2, "bark_ward", "Bark Ward", Kind.BUFF, 40, 18, 25, "Bark grows over you: 8 absorption and thorns for 12 seconds.");
    a(2, "rend", "Rend", Kind.ATTACK, 45, 14, 10, "Tear open the creature in front of you: it bleeds 3 damage a second for 6 seconds.");
    a(2, "spirit_pack", "Spirit Pack", Kind.SUMMON, 50, 28, 45, "Three spirit wolves join the hunt for 40 seconds.");
    a(2, "primal_form", "Primal Form", Kind.FORM, 60, 40, 60, "Become the first beast: enormous, Strength III and Resistance II for 12 seconds.");
    // Hunter: traps, gadgets and the trained hand.
    a(3, "bear_trap", "Bear Trap", Kind.TRAP, 5, 10, 6, "Set a jaw trap: the first monster to step on it takes 10 damage and is held for 4 seconds.");
    a(3, "silver_mine", "Silver Mine", Kind.TRAP, 10, 14, 10, "Bury a mine that bursts for 12 damage, double to vampires and werewolves.");
    a(3, "hunters_mark", "Hunter's Mark", Kind.CONTROL, 15, 10, 12, "Mark the creature you look at: it glows and takes 30% more damage for 12 seconds.");
    a(3, "smoke_bomb", "Smoke Bomb", Kind.BUFF, 18, 12, 18, "Vanish in smoke: invisibility and speed for 6 seconds, monsters around you lose sight.");
    a(3, "grapple", "Grappling Hook", Kind.BUFF, 20, 8, 6, "Fire a hook up to 24 blocks and pull yourself to it.");
    a(3, "sentry", "Crossbow Sentry", Kind.SUMMON, 25, 24, 30, "Deploy a sentry that shoots the nearest monster every second for 20 seconds.");
    a(3, "flash_powder", "Flash Powder", Kind.CONTROL, 30, 12, 14, "A blinding flash: everything ahead is blinded and stunned for 3 seconds.");
    a(3, "volley", "Volley", Kind.ATTACK, 35, 20, 16, "Twelve bolts rain on the place you look at.");
    a(3, "holy_water", "Holy Water", Kind.BUFF, 40, 18, 20, "Shatter a flask: heals you and allies, burns the undead and vampires nearby.");
    a(3, "adrenaline", "Adrenaline", Kind.BUFF, 45, 20, 40, "Speed II, Haste II, Strength and regeneration for 10 seconds.");
    a(3, "net_launcher", "Net Launcher", Kind.CONTROL, 50, 14, 14, "Pin the creature you look at to the ground for 5 seconds.");
    a(3, "witchfire", "Witchfire", Kind.TRAP, 60, 30, 35, "A ring of holy fire burns everything inside it for 8 seconds.");
  }

  static {
    for (var s : Spellcraft.ALL) {
      Kind kind = switch (s.shape()) {
        case SUMMON -> Kind.SUMMON;
        case TRAP, ZONE -> Kind.TRAP;
        case FORM -> Kind.FORM;
        case SELF -> Kind.BUFF;
        case TARGET -> s.dmg() > 0 ? Kind.ATTACK : Kind.CONTROL;
        default -> Kind.ATTACK;
      };
      ALL.add(new Art(Bloodline.pact(s.line()), s.id(), s.name(), kind, s.level(), s.cost(), s.cd(), s.info(), s.line(), s.kind()));
    }
  }

  static List<Art> of(int pact) {
    return ALL.stream().filter(a -> a.pact == pact).toList();
  }

  /** What a player can browse: the pact's shared arts and their own bloodline's arts. */
  static List<Art> of(int pact, int line) {
    return ALL.stream().filter(a -> a.pact == pact && (a.line < 0 || a.line == line)).toList();
  }

  static int cost(ServerPlayer p, Art a) {
    var s = a.line < 0 ? null : Spellcraft.of(a.id);
    var mod = s == null ? null : Spellcraft.mod(p, s);
    return Math.round(a.cost * (mod == Spellcraft.Mod.FRUGAL ? .6f : 1) * (Lessons.foreign(p, a) ? Lessons.ENERGY : 1));
  }

  static int cooldown(ServerPlayer p, Art a) {
    var s = a.line < 0 ? null : Spellcraft.of(a.id);
    var mod = s == null ? null : Spellcraft.mod(p, s);
    return Math.round(a.cooldown * (mod == Spellcraft.Mod.SWIFT ? .65f : 1) * (Lessons.foreign(p, a) ? Lessons.COOLDOWN : 1));
  }

  static int index(String id) {
    for (int i = 0; i < ALL.size(); i++) if (ALL.get(i).id.equals(id)) return i;
    return -1;
  }

  /** Loadout slot value: -1 keeps the innate art, otherwise an index into ALL. */
  static int slot(ServerPlayer p, int i) {
    int v = data(p).getIntOr("loadout" + i, -1);
    if (v < 0 || v >= ALL.size() || ALL.get(v).kind == Kind.FORM) return -1;
    var a = ALL.get(v);
    return Lessons.native_(p, a) || Lessons.usable(p, a) ? v : -1;
  }

  static boolean unlocked(ServerPlayer p, Art a) {
    // Arts are learned by taking their node in the Blood Web, or from a lesson; foreign arts only from a lesson.
    if (Lessons.native_(p, a)) return Web.knows(p, ALL.indexOf(a)) || Lessons.knows(p, a);
    return Lessons.usable(p, a);
  }

  static void equip(ServerPlayer p, int slot, int art) {
    if (slot < 0 || slot > 5) return;
    if (slot == 5) {
      Forms.equip(p, art);
      return;
    }
    if (art < 0) data(p).remove("loadout" + slot);
    else {
      var a = ALL.get(art);
      if (a.kind == Kind.FORM) {
        say(p, T.tr("§7Forms go in the form slot."));
        return;
      }
      if (!unlocked(p, a)) {
        say(p, T.tr("§7Learn %s in the Blood Web first (Pact Menu, %s).", a.title(), net.minecraft.network.chat.Component.keybind("key.noctis.book")));
        return;
      }
      for (int i = 0; i < 5; i++) if (slot(p, i) == art) data(p).remove("loadout" + i);
      data(p).putInt("loadout" + slot, art);
      p.level().playSound(null, p.blockPosition(), Sounds.get("ui.art_equip"), SoundSource.PLAYERS, .7f, 1);
    }
    sync(p);
  }

  /** Choose the modifier of a bloodline art: 0..2, or -1 for none. */
  static void modify(ServerPlayer p, int art, int mod) {
    if (art < 0 || art >= ALL.size() || ALL.get(art).line < 0) return;
    var a = ALL.get(art);
    if (!unlocked(p, a)) return;
    if (mod < 0 || mod > 2) data(p).remove("mod." + a.id);
    else data(p).putInt("mod." + a.id, mod);
    sync(p);
  }

  static void init() {
    Spellcraft.init();
    SpellKit.init();
    Innate.init();
    var bus = NeoForge.EVENT_BUS;
    bus.addListener(net.neoforged.neoforge.event.tick.PlayerTickEvent.Post.class, Perf.w("Arts.tick", Arts::tick));
    bus.addListener(net.neoforged.neoforge.event.tick.EntityTickEvent.Post.class, Perf.w("Arts.devices", Arts::devices));
    bus.addListener(Arts::outgoing);
    bus.addListener(net.neoforged.neoforge.event.tick.EntityTickEvent.Post.class, Perf.w("Arts.creature", Arts::creature));
    bus.addListener(Arts::targets);
  }

  // ------------------------------------------------------------------ casting

  /** The creature under the crosshair, with a little aim assist: the nearest foe within about seven degrees of it. */
  static LivingEntity target(ServerPlayer p, double range) {
    var m = Bloodline.ray(p, range, null);
    return m != null && Spellcraft.foe(p, m) ? m : SpellKit.pick(p, p.getLookAngle(), range);
  }

  static Vec3 aim(ServerPlayer p, double range) {
    var from = p.getEyePosition();
    var hit = p.level().clip(new ClipContext(from, from.add(p.getLookAngle().scale(range)), ClipContext.Block.COLLIDER, ClipContext.Fluid.NONE, p));
    return hit.getLocation();
  }

  static List<LivingEntity> around(ServerPlayer p, Vec3 at, double r) {
    return SpellKit.foes(p, at, r, 24);
  }

  static void ring(ServerLevel l, Vec3 c, double r, ParticleOptions o, int n) {
    for (int i = 0; i < n; i++) {
      double a = i * Math.PI * 2 / n;
      SpellKit.dust(l, o, c.x + Math.cos(a) * r, c.y + .2, c.z + Math.sin(a) * r, 1, 0, .05, 0, 0);
    }
  }

  /** Damage from a pact art, through the one damage method of {@link Spellcraft#hit}. */
  static void hurt(ServerPlayer p, LivingEntity m, float dmg) {
    hurt(p, m, dmg, get(p, "path") == 1 ? Spellcraft.Element.BLOOD : Spellcraft.Element.PHYS);
  }

  static void hurt(ServerPlayer p, LivingEntity m, float dmg, Spellcraft.Element el) {
    Spellcraft.hit(p, m, dmg * Mastery.dmg(), el);
  }

  /** A repeating hit (channel, rain, ring of fire): at most once every {@code gap} ticks per target, hit immunity respected (docs/POWERS.md 1.2). */
  static void hurtEvery(ServerPlayer p, LivingEntity m, float dmg, Spellcraft.Element el, String key, int gap) {
    Spellcraft.hit(p, m, dmg * Mastery.dmg(), el, key, gap);
  }

  /** Returns false if the art could not be cast (no target), so no energy is spent. */
  static boolean cast(ServerPlayer p, Art a) {
    SpellKit.begin();
    if (a.line >= 0) {
      var spell = Spellcraft.of(a.id);
      return spell != null && Spellcraft.cast(p, spell, Spellcraft.mod(p, spell));
    }
    var l = p.level();
    var look = p.getLookAngle();
    var blood = new DustParticleOptions(0xb0102a, 1.4f);
    var green = new DustParticleOptions(0x4f9a2e, 1.3f);
    var gold = new DustParticleOptions(0xf5c542, 1.2f);
    switch (a.id) {
      // ---------------- vampire
      case "hemorrhage_lance" -> {
        var from = p.getEyePosition();
        var hit = new HashSet<LivingEntity>();
        double reach = 22;
        for (double d = 1; d < 22; d += .5) {
          var v = from.add(look.scale(d));
          if (!l.getBlockState(BlockPos.containing(v)).getCollisionShape(l, BlockPos.containing(v)).isEmpty()) {
            reach = d;
            break;
          }
          for (var m : around(p, v, 1)) if (hit.add(m)) {
            hurt(p, m, 9, Spellcraft.Element.BLOOD);
            buff(m, Alchemy.BANE, 120, 0);
            buff(m, WITHER, 80, 0);
          }
        }
        // one drawn spear, not a dust trail: the beam of the layered cue (core, sheath, helix, pulse, muzzle and impact)
        if (!SpellCue.coloured(p, SpellCue.Style.BEAM, 0xd01838, from.add(look.scale(.7)).add(0, -.3, 0), from.add(look.scale(reach)), 1.1))
          for (double d = 1; d < reach; d += .8) {
            var v = from.add(look.scale(d));
            SpellKit.dust(l, blood, v.x, v.y, v.z, 1, .05, .05, .05, 0);
          }
        sound(p, "art.blood_impact");
      }
      case "crimson_nova" -> {
        var foes = around(p, p.position(), 6);
        for (var m : foes) hurt(p, m, 7, Spellcraft.Element.BLOOD);
        p.heal(2 * foes.size());
        SpellCue.send(p,new SpellCue(SpellCue.Style.WAVE,0xe51839,0,p.position(),p.position(),6));
        sound(p, "art.blood_impact");
      }
      case "bat_form" -> {
        data(p).putLong("batform", now(p) + 160);
        p.getAbilities().mayfly = true;
        p.getAbilities().flying = true;
        p.onUpdateAbilities();
        buff(p, INVISIBILITY, 160, 0);
        buff(p, SPEED, 160, 2);
        SpellKit.dust(l, ParticleTypes.SMOKE, p.getX(), p.getY() + 1, p.getZ(), 6, .6, .8, .6, .05);
        sound(p, "art.bat_swarm");
      }
      case "mist_form" -> {
        data(p).putLong("mist", now(p) + 60);
        buff(p, Alchemy.MISTFORM, 120, 0);
        buff(p, INVISIBILITY, 120, 0);
        SpellKit.dust(l, ParticleTypes.CLOUD, p.getX(), p.getY() + 1, p.getZ(), 10, .5, .8, .5, .02);
        sound(p, "art.mist");
      }
      case "sanguine_shield" -> {
        float missing = p.getMaxHealth() - p.getHealth();
        SpellKit.shield(p, Math.max(4, missing / 2), 600);
        for (int r = 0; r < 3; r++) ring(l, p.position().add(0, r * .7, 0), 1, blood, 20);
        sound(p, "art.blood_cast");
      }
      case "blood_puppet" -> {
        var m = target(p, 16);
        if (m instanceof Monster mob) puppet(p, mob);
        else {
          // nothing to seize: a tendril of blood lands where you aim and waits there for the first monster
          var at = aim(p, 16);
          SpellCue.coloured(p, SpellCue.Style.CHAIN, 0xb0102a, p.getEyePosition().add(0, -.3, 0), at, 1);
          SpellKit.snare(p, at, 3f, 160, 0xb0102a, x -> x instanceof Monster, x -> puppet(p, (Monster) x));
        }
        sound(p, "art.blood_cast");
      }
      case "exsanguinate" -> {
        var m = target(p, 14);
        if (m != null) drain(p, m);
        else {
          var at = aim(p, 14);
          SpellCue.coloured(p, SpellCue.Style.CHAIN, 0xb0102a, p.getEyePosition().add(0, -.3, 0), at, 1);
          SpellKit.snare(p, at, 3f, 160, 0xb0102a, x -> true, x -> drain(p, x));
        }
        sound(p, "boss.drain");
      }
      case "night_veil" -> {
        for (var m : around(p, p.position(), 9)) buff(m, BLINDNESS, 120, 0);
        buff(p, STRENGTH, 120, l.isBrightOutside() ? 0 : 1);
        for (int r = 2; r <= 9; r += 2) ring(l, p.position(), r, new DustParticleOptions(0x2a1030, 1f), 4 * r);
        sound(p, "art.mist");
      }
      case "blood_rain" -> {
        var at = aim(p, 24);
        data(p).putLong("rain", now(p) + 100);
        data(p).putDouble("rainX", at.x);
        data(p).putDouble("rainY", at.y);
        data(p).putDouble("rainZ", at.z);
        sound(p, "art.blood_cast");
      }
      case "gaze_of_command" -> {
        for (var m : l.getEntitiesOfClass(Mob.class, p.getBoundingBox().inflate(10), x -> x.isAlive() && (x instanceof Monster || x instanceof net.minecraft.world.entity.npc.villager.Villager))) {
          buff(m, SLOWNESS, 80, 9);
          buff(m, WEAKNESS, 80, 2);
          m.setTarget(null);
          SpellKit.dust(l, blood, m.getX(), m.getEyeY() + .3, m.getZ(), 6, .1, .1, .1, 0);
        }
        Veil.calm(p, 10);
        sound(p, "art.blood_cast");
      }
      case "thrall_call" -> {
        for (int i = 0; i < 3; i++) {
          var z = EntityType.ZOMBIE.create(l, EntitySpawnReason.MOB_SUMMONED);
          if (z == null) continue;
          z.snapTo(p.getX() + (i - 1) * 1.5, p.getY(), p.getZ() + 1.5, p.getYRot(), 0);
          z.getPersistentData().putLong("noctisPuppet", l.getGameTime() + 600);
          z.getPersistentData().putString("noctisPuppetOwner", p.getStringUUID());
          z.setCustomName(net.minecraft.network.chat.Component.literal("§cBlood Thrall"));
          buff(z, FIRE_RESISTANCE, 600, 0);
          buff(z, STRENGTH, 600, 1);
          l.addFreshEntity(z);
          SpellKit.dust(l, blood, z.getX(), z.getY() + 1, z.getZ(), 30, .3, .6, .3, 0);
        }
        sound(p, "art.blood_cast");
      }
      case "ancient_form" -> {
        data(p).putLong("ancient", now(p) + 240);
        buff(p, STRENGTH, 240, 2);
        buff(p, RESISTANCE, 240, 1);
        buff(p, REGENERATION, 240, 1);
        SpellKit.dust(l, blood, p.getX(), p.getY() + 1.5, p.getZ(), 120, .8, 1.5, .8, 0);
        sound(p, "art.transform_vampire");
      }
      // ---------------- werewolf
      case "maul" -> {
        var m = target(p, 4);
        if (m == null) {
          // a lunge: close the distance, then rake whatever is in reach
          SpellKit.lunge(p, 3.2);
          m = SpellKit.cone(p, 4.5, .35, 1).stream().findFirst().orElse(null);
        }
        SpellKit.claw(p, 0xb0102a, 4);
        if (m != null) {
          data(p).putLong("maul", now(p) + 12);
          data(p).putInt("maulTarget", m.getId());
        }
        sound(p, "art.howl");
      }
      case "feral_leap" -> {
        var at = aim(p, 14);
        var to = at.subtract(p.position());
        p.push(to.x * .16, .9, to.z * .16);
        p.hurtMarked = true;
        data(p).putLong("leap", now(p) + 40);
        sound(p, "art.howl");
      }
      case "wolf_form" -> {
        data(p).putLong("wolfform", now(p) + 300);
        buff(p, SPEED, 300, 2);
        buff(p, JUMP_BOOST, 300, 1);
        buff(p, STRENGTH, 300, 0);
        sound(p, "art.transform_wolf");
      }
      case "entangling_roots" -> {
        for (var m : around(p, p.position(), 7)) {
          buff(m, SLOWNESS, 80, 9);
          SpellKit.dust(l, green, m.getX(), m.getY() + .2, m.getZ(), 16, .3, .1, .3, 0);
          SpellKit.dust(l, ParticleTypes.COMPOSTER, m.getX(), m.getY() + .5, m.getZ(), 10, .3, .4, .3, 0);
        }
        ring(l, p.position(), 7, green, 60);
        sound(p, "art.roots");
      }
      case "alpha_howl" -> {
        for (var m : around(p, p.position(), 10)) {
          var away = m.position().subtract(p.position()).normalize();
          m.push(away.x * 1.4, .4, away.z * 1.4);
          if (m instanceof Mob mob) mob.setTarget(null);
          buff(m, WEAKNESS, 160, 0);
        }
        buff(p, STRENGTH, 200, 1);
        for (var w : l.getEntitiesOfClass(net.minecraft.world.entity.animal.wolf.Wolf.class, p.getBoundingBox().inflate(16), w -> w.isOwnedBy(p))) buff(w, STRENGTH, 200, 1);
        for (int r = 2; r <= 10; r += 2) ring(l, p.position(), r, ParticleTypes.SONIC_BOOM, 3);
        sound(p, "art.howl");
      }
      case "thorn_volley" -> {
        // a fan of nine rays, but a creature is struck once however many thorns cross it (it used to be hit by every ray at every step)
        var struck = new HashSet<LivingEntity>();
        for (int i = -4; i <= 4; i++) {
          var dir = look.yRot(i * .12f);
          double reach = 10;
          for (double d = 1; d < 10; d += .6) {
            var v = p.getEyePosition().add(dir.scale(d));
            if (!l.getBlockState(BlockPos.containing(v)).getCollisionShape(l, BlockPos.containing(v)).isEmpty()) {
              reach = d;
              break;
            }
            for (var m : around(p, v, .8))
              if (struck.add(m)) {
                hurt(p, m, 6, Spellcraft.Element.NATURE);
                buff(m, POISON, 80, 0);
              }
          }
          // five of the nine are drawn, each a thorn in flight with a trail and a burst where it lands
          if (i % 2 == 0)
            if (!SpellCue.coloured(p, SpellCue.Style.BOLT, 0x6cc23a, p.getEyePosition().add(dir.scale(.9)).add(0, -.35, 0), p.getEyePosition().add(dir.scale(reach)).add(0, -.2, 0), .35))
              SpellKit.dust(l, green, p.getX() + dir.x * 4, p.getEyeY() - .3, p.getZ() + dir.z * 4, 2, .2, .1, .2, 0);
        }
        sound(p, "art.roots");
      }
      case "moonwell" -> {
        data(p).putLong("moonwell", now(p) + 120);
        data(p).putDouble("wellX", p.getX());
        data(p).putDouble("wellY", p.getY());
        data(p).putDouble("wellZ", p.getZ());
        sound(p, "art.roots");
      }
      case "stormcaller" -> {
        var near = new ArrayList<>(around(p, p.position(), 16));
        near.sort(Comparator.comparingDouble(m -> m.distanceToSqr(p)));
        if (near.isEmpty()) {
          // no one near: three bolts fall around the crosshair and burst on whatever stands there
          var at = aim(p, 20);
          var side = look.cross(new Vec3(0, 1, 0));
          side = side.lengthSqr() < 1e-4 ? new Vec3(1, 0, 0) : side.normalize();
          for (int k = -1; k <= 1; k++) {
            var c = at.add(side.scale(k * 2.6));
            strike(p, c);
            for (var m : around(p, c, 2.8)) {
              hurt(p, m, 10, Spellcraft.Element.STORM);
              m.igniteForSeconds(3);
            }
          }
          SpellKit.kick(p, at, .6f, 8);
        } else
          for (var m : near.subList(0, Math.min(3, near.size()))) {
            strike(p, m.position());
            hurt(p, m, 10, Spellcraft.Element.STORM);
            m.igniteForSeconds(3);
          }
      }
      case "bark_ward" -> {
        SpellKit.shield(p, 8, 300);
        buff(p, Alchemy.BARKSKIN, 240, 0);
        data(p).putLong("barkward", now(p) + 240);
        SpellKit.dust(l, green, p.getX(), p.getY() + 1, p.getZ(), 50, .5, .8, .5, 0);
        sound(p, "art.roots");
      }
      case "rend" -> {
        var m = target(p, 4);
        if (m == null) {
          SpellKit.lunge(p, 3.2);
          m = SpellKit.cone(p, 4.5, .35, 1).stream().findFirst().orElse(null);
        }
        SpellKit.claw(p, 0xb0102a, 4);
        if (m != null) {
          hurt(p, m, 5, Spellcraft.Element.PHYS);
          m.getPersistentData().putLong("noctisBleed", l.getGameTime() + 120);
          m.getPersistentData().putString("noctisBleedBy", p.getStringUUID());
          SpellKit.dust(l, blood, m.getX(), m.getEyeY(), m.getZ(), 30, .3, .3, .3, 0);
        }
        sound(p, "art.blood_impact");
      }
      case "spirit_pack" -> {
        for (int i = 0; i < 3; i++) Bloodline.art(p, Bloodline.MOONHOWL, 1);
      }
      case "primal_form" -> {
        data(p).putLong("primal", now(p) + 240);
        buff(p, STRENGTH, 240, 2);
        buff(p, RESISTANCE, 240, 1);
        sound(p, "art.transform_wolf");
      }
      // ---------------- hunter
      case "bear_trap", "silver_mine", "witchfire" -> {
        var at = a.id.equals("witchfire") ? aim(p, 12) : p.position();
        device(p, at, a.id, a.id.equals("witchfire") ? 160 : 1200);
        sound(p, "art.trap");
      }
      case "sentry" -> {
        device(p, p.position().add(look.x, 0, look.z), "sentry", 400);
        sound(p, "art.trap");
      }
      case "hunters_mark" -> {
        var m = target(p, 30);
        if (m != null) mark(p, m);
        else {
          var at = aim(p, 30);
          SpellCue.coloured(p, SpellCue.Style.BEAM, 0xf5c542, p.getEyePosition().add(0, -.3, 0), at, .5);
          SpellKit.snare(p, at, 3f, 200, 0xf5c542, x -> true, x -> mark(p, x));
        }
        sound(p, "art.holy_beam");
      }
      case "smoke_bomb" -> {
        buff(p, INVISIBILITY, 120, 0);
        buff(p, SPEED, 120, 1);
        for (var m : l.getEntitiesOfClass(Mob.class, p.getBoundingBox().inflate(12), x -> x.getTarget() == p)) m.setTarget(null);
        SpellKit.dust(l, ParticleTypes.CAMPFIRE_COSY_SMOKE, p.getX(), p.getY() + .5, p.getZ(), 60, 1.2, .6, 1.2, .02);
        sound(p, "art.bomb");
      }
      case "grapple" -> {
        var at = aim(p, 24);
        if (at.distanceTo(p.getEyePosition()) > 23.5) {
          // no surface in reach: the line runs out and the recoil hauls you forward like an air dash
          p.push(look.x * 1.15, Math.max(.25, look.y * .7 + .25), look.z * 1.15);
          p.hurtMarked = true;
          buff(p, SLOW_FALLING, 40, 0);
          sound(p, "art.reload");
          at = p.getEyePosition().add(look.scale(18));
        } else {
        var pull = at.subtract(p.position());
        p.push(pull.x * .18, pull.y * .18 + .35, pull.z * .18);
        p.hurtMarked = true;
        }
        buff(p, SLOW_FALLING, 40, 0);
        // the hook line: a taut chain of links from the hand to where it bit, a spark where it landed
        if (!SpellCue.coloured(p, SpellCue.Style.CHAIN, 0xc8ccd6, p.getEyePosition().add(0, -.4, 0), at, .7))
          for (int i = 1; i <= 20; i++) {
            var v = p.getEyePosition().lerp(at, i / 20.);
            SpellKit.dust(l, ParticleTypes.CRIT, v.x, v.y, v.z, 1, 0, 0, 0, 0);
          }
        SpellKit.dust(l, ParticleTypes.CRIT, at.x, at.y, at.z, 10, .2, .2, .2, .2);
        sound(p, "art.reload");
      }
      case "flash_powder" -> {
        for (var m : Bloodline.ahead(p, 9, .4)) {
          buff(m, BLINDNESS, 60, 0);
          buff(m, SLOWNESS, 60, 9);
        }
        var v = p.getEyePosition().add(look.scale(2));
        SpellKit.dust(l, ParticleTypes.END_ROD, v.x, v.y, v.z, 60, .8, .5, .8, .2);
        sound(p, "art.bomb");
      }
      case "volley" -> {
        var at = aim(p, 30);
        for (int i = 0; i < 12; i++) {
          var arrow = new net.minecraft.world.entity.projectile.arrow.Arrow(l, p, new net.minecraft.world.item.ItemStack(net.minecraft.world.item.Items.ARROW), null);
          arrow.setPos(at.x + (p.getRandom().nextDouble() - .5) * 6, at.y + 14 + p.getRandom().nextDouble() * 4, at.z + (p.getRandom().nextDouble() - .5) * 6);
          arrow.setDeltaMovement(0, -2.2, 0);
          arrow.setBaseDamage(Spellcraft.scaled(p, 4) / 2.2); // an arrow deals its base times its speed: scaled once, here, by the spell power
          // the first six are drawn as streaks (a bolt each, from above to the ground), the rest fall unmarked
          if (i < 6) SpellCue.coloured(p, SpellCue.Style.BOLT, 0xd8c690, arrow.position(), arrow.position().add(0, -15, 0), .3);
          arrow.pickup = net.minecraft.world.entity.projectile.arrow.AbstractArrow.Pickup.DISALLOWED;
          l.addFreshEntity(arrow);
        }
        sound(p, "art.reload");
      }
      case "holy_water" -> {
        for (var e : l.getEntitiesOfClass(LivingEntity.class, p.getBoundingBox().inflate(6))) {
          boolean unholy = e.is(net.minecraft.tags.EntityTypeTags.UNDEAD) || Alchemy.vampire(e);
          if (unholy && e != p) {
            hurt(p, e, 8, Spellcraft.Element.HOLY);
            e.igniteForSeconds(4);
          } else if (!(e instanceof Monster)) e.heal(6);
        }
        ring(l, p.position(), 6, gold, 60);
        SpellKit.dust(l, ParticleTypes.SPLASH, p.getX(), p.getY() + 1, p.getZ(), 80, 2, .5, 2, .2);
        sound(p, "art.holy_beam");
      }
      case "adrenaline" -> {
        buff(p, SPEED, 200, 1);
        buff(p, HASTE, 200, 1);
        buff(p, STRENGTH, 200, 0);
        buff(p, REGENERATION, 200, 0);
        sound(p, "art.transform_hunter");
      }
      case "net_launcher" -> {
        var m = target(p, 20);
        if (m != null) net(p, m);
        else {
          var at = aim(p, 20);
          SpellCue.coloured(p, SpellCue.Style.BOLT, 0xe8eefc, p.getEyePosition().add(0, -.3, 0), at, .8);
          SpellKit.snare(p, at, 3.2f, 200, 0xe8eefc, x -> true, x -> net(p, x));
        }
        sound(p, "art.trap");
      }
      default -> {
        return false;
      }
    }
    sound(p,"skill."+a.id);
    PactFx.art(p, a);
    if(!a.id.equals("crimson_nova")) SpellCue.pact(p,a.pact,switch(a.kind){
      case BUFF,FORM -> SpellCue.Style.CROWN;
      case SUMMON -> SpellCue.Style.GATE;
      case ATTACK -> SpellCue.Style.WAVE;
      default -> SpellCue.Style.SIGIL;
    });
    return true;
  }

  static void puppet(ServerPlayer p, Monster mob) {
    var l = p.level();
    mob.getPersistentData().putLong("noctisPuppet", l.getGameTime() + 240);
    mob.getPersistentData().putString("noctisPuppetOwner", p.getStringUUID());
    buff(mob, GLOWING, 240, 0);
    var prey = l.getEntitiesOfClass(Monster.class, mob.getBoundingBox().inflate(16), x -> x != mob && x.isAlive());
    if (!prey.isEmpty()) mob.setTarget(prey.getFirst());
    SpellKit.dust(l, new DustParticleOptions(0xb0102a, 1.4f), mob.getX(), mob.getEyeY(), mob.getZ(), 30, .3, .4, .3, 0);
  }

  static void drain(ServerPlayer p, LivingEntity m) {
    data(p).putLong("drain", now(p) + 60);
    data(p).putInt("drainTarget", m.getId());
  }

  static void mark(ServerPlayer p, LivingEntity m) {
    SpellCue.coloured(p, SpellCue.Style.BEAM, 0xf5c542, p.getEyePosition().add(0, -.3, 0), m.getEyePosition(), .5);
    m.getPersistentData().putLong("noctisMarked", p.level().getGameTime() + 240);
    buff(m, GLOWING, 240, 0);
    SpellKit.dust(p.level(), new DustParticleOptions(0xf5c542, 1.2f), m.getX(), m.getEyeY() + .6, m.getZ(), 20, .2, .2, .2, 0);
  }

  static void net(ServerPlayer p, LivingEntity m) {
    var l = p.level();
    SpellCue.coloured(p, SpellCue.Style.BOLT, 0xe8eefc, p.getEyePosition().add(0, -.3, 0), m.getEyePosition(), .8);
    buff(m, SLOWNESS, 100, 9);
    buff(m, JUMP_BOOST, 100, 128);
    for (int i = 1; i <= 12; i++) {
      var v = p.getEyePosition().lerp(m.getEyePosition(), i / 12.);
      SpellKit.dust(l, ParticleTypes.WHITE_ASH, v.x, v.y, v.z, 2, .05, .05, .05, 0);
    }
    SpellKit.dust(l, ParticleTypes.WHITE_ASH, m.getX(), m.getY() + 1, m.getZ(), 30, .5, .5, .5, 0);
  }

  /** A bolt from the clouds: the jagged arc of the layered cue, with the visual-only vanilla bolt only where the cue could not be sent. */
  static void strike(ServerPlayer p, Vec3 at) {
    if (!SpellCue.coloured(p, SpellCue.Style.LIGHTNING, 0xbfe4ff, at.add(p.getRandom().nextDouble() * 3 - 1.5, 26, p.getRandom().nextDouble() * 3 - 1.5), at, 1)) bolt(p.level(), at);
    p.level().playSound(null, at.x, at.y, at.z, net.minecraft.sounds.SoundEvents.LIGHTNING_BOLT_THUNDER, SoundSource.PLAYERS, .6f, 1.1f);
    SpellKit.dust(p.level(), ParticleTypes.ELECTRIC_SPARK, at.x, at.y + .3, at.z, 14, .5, .3, .5, .3);
  }

  static void bolt(ServerLevel l, Vec3 at) {
    var bolt = EntityType.LIGHTNING_BOLT.create(l, EntitySpawnReason.TRIGGERED);
    if (bolt == null) return;
    bolt.snapTo(at.x, at.y, at.z);
    bolt.setVisualOnly(true);
    l.addFreshEntity(bolt);
  }

  static void sound(ServerPlayer p, String id) {
    p.level().playSound(null, p.blockPosition(), Sounds.get(id), SoundSource.PLAYERS, id.startsWith("skill.")?1.1f:.35f, .9f + p.getRandom().nextFloat() * .2f);
  }

  // ------------------------------------------------------------------ devices: traps and sentries

  static void device(ServerPlayer p, Vec3 at, String kind, int life) {
    var l = p.level();
    var stand = EntityType.ARMOR_STAND.create(l, EntitySpawnReason.TRIGGERED);
    if (stand == null) return;
    stand.snapTo(at.x, at.y, at.z, p.getYRot(), 0);
    stand.setInvisible(true);
    stand.setNoGravity(false);
    stand.setInvulnerable(true);
    stand.setSilent(true);
    stand.addTag("noctis_device");
    stand.addTag("noctis_" + kind);
    stand.getPersistentData().putString("owner", p.getStringUUID());
    stand.getPersistentData().putLong("expires", l.getGameTime() + life);
    l.addFreshEntity(stand);
    ArtFx.arm(stand, PactFx.device(p, at, kind, life));
  }

  static void devices(EntityTickEvent.Post e) {
    if (!(e.getEntity() instanceof ArmorStand a) || !a.entityTags().contains("noctis_device") || !(a.level() instanceof ServerLevel l)) return;
    if (l.getGameTime() > a.getPersistentData().getLongOr("expires", 0)) {
      ArtFx.disarm(a);
      a.discard();
      return;
    }
    var owner = l.getServer().getPlayerList().getPlayer(UUID.fromString(a.getPersistentData().getStringOr("owner", "00000000-0000-0000-0000-000000000000")));
    if (owner == null) return;
    var at = a.position();
    var gold = new DustParticleOptions(0xf5c542, 1);
    if (a.entityTags().contains("noctis_bear_trap") || a.entityTags().contains("noctis_silver_mine")) {
      if (a.tickCount % 10 == 0) SpellKit.dust(l, gold, at.x, at.y + .1, at.z, 2, .2, 0, .2, 0);
      var prey = around(owner, at, 1.2);
      if (prey.isEmpty()) return;
      boolean mine = a.entityTags().contains("noctis_silver_mine");
      for (var m : mine ? around(owner, at, 3.5) : prey.subList(0, 1)) {
        hurt(owner, m, mine ? (Bloodline.silverFoe(m) ? 16 : 12) : 10, mine ? Spellcraft.Element.SILVER : Spellcraft.Element.PHYS);
        if (!mine) buff(m, SLOWNESS, 80, 9);
      }
      SpellKit.dust(l, mine ? ParticleTypes.EXPLOSION : ParticleTypes.CRIT, at.x, at.y + .5, at.z, mine ? 3 : 20, .3, .3, .3, .2);
      l.playSound(null, a.blockPosition(), Sounds.get(mine ? "art.bomb" : "art.trap"), SoundSource.PLAYERS, 1.2f, 1);
      ArtFx.disarm(a);
      PactFx.trigger(owner, at, mine ? "silver_mine" : "bear_trap");
      a.discard();
    } else if (a.entityTags().contains("noctis_sentry")) {
      if (a.tickCount % 5 == 0) SpellKit.dust(l, gold, at.x, at.y + 1.2, at.z, 1, .05, .05, .05, 0);
      if (a.tickCount % 20 != 0) return;
      var near = around(owner, at, 16);
      near.sort(Comparator.comparingDouble(m -> m.distanceToSqr(at)));
      for (var m : near) {
        if (!a.hasLineOfSight(m)) continue;
        var bolt = new net.minecraft.world.entity.projectile.arrow.Arrow(l, owner, new net.minecraft.world.item.ItemStack(net.minecraft.world.item.Items.ARROW), null);
        bolt.setPos(at.x, at.y + 1.3, at.z);
        var dir = m.getEyePosition().subtract(at.add(0, 1.3, 0));
        bolt.shoot(dir.x, dir.y + dir.length() * .05, dir.z, 2.6f, 1);
        bolt.setBaseDamage(Spellcraft.scaled(owner, 3) / 2.6); // 2.6 is its speed: scaled once by the owner's spell power
        bolt.pickup = net.minecraft.world.entity.projectile.arrow.AbstractArrow.Pickup.DISALLOWED;
        l.addFreshEntity(bolt);
        PactFx.sentryShot(owner, l, at.add(0, 1.0, 0), dir.normalize());
        SpellCue.coloured(owner, SpellCue.Style.BOLT, 0xd8c690, at.add(0, 1.3, 0), m.getEyePosition(), .3);
        l.playSound(null, a.blockPosition(), net.minecraft.sounds.SoundEvents.CROSSBOW_SHOOT, SoundSource.PLAYERS, .8f, 1.2f);
        break;
      }
    } else if (a.entityTags().contains("noctis_witchfire")) {
      if (a.tickCount % 4 == 0) ring(l, at, 4, ParticleTypes.FLAME, 30);
      if (a.tickCount % 10 == 0) for (var m : around(owner, at, 4)) {
        hurtEvery(owner, m, 3, Spellcraft.Element.FIRE, "witchfire", 9);
        m.igniteForSeconds(3);
      }
    }
  }

  // ------------------------------------------------------------------ ongoing effects

  static void tick(PlayerTickEvent.Post e) {
    if (!(e.getEntity() instanceof ServerPlayer p)) return;
    var l = p.level();
    long now = now(p);
    // Bat form ends: take flight away from non-creative players.
    if (data(p).contains("batform") && !active(p, "batform")) {
      data(p).remove("batform");
      if (!p.isCreative() && !p.isSpectator()) {
        p.getAbilities().mayfly = false;
        p.getAbilities().flying = false;
        p.onUpdateAbilities();
        buff(p, SLOW_FALLING, 100, 0);
      }
    }
    if (active(p, "batform") && p.tickCount % 3 == 0)
      SpellKit.dust(l, ParticleTypes.SMOKE, p.getX(), p.getY() + .8, p.getZ(), 1, .4, .3, .4, .01);
    if (active(p, "mist")) p.invulnerableTime = Math.max(p.invulnerableTime, 10);
    else if (data(p).contains("mist")) {
      data(p).remove("mist");
      PactFx.form(p, "mist_form", false);
    }
    if (active(p, "drain") && p.tickCount % 20 == 0) {
      var m = l.getEntity(data(p).getIntOr("drainTarget", -1));
      if (m instanceof LivingEntity t && t.isAlive() && t.distanceToSqr(p) < 400) {
        hurtEvery(p, t, 4, Spellcraft.Element.BLOOD, "exsanguinate", 15);
        p.heal(4);
        for (int i = 1; i <= 10; i++) {
          var v = t.getEyePosition().lerp(p.getEyePosition(), i / 10.);
          SpellKit.dust(l, new DustParticleOptions(0xb0102a, 1.2f), v.x, v.y, v.z, 1, 0, 0, 0, 0);
        }
        PactFx.pulse(p, "exsanguinate", t.position(), t);
      }
    }
    if (active(p, "rain") && p.tickCount % 10 == 0) {
      var c = new Vec3(data(p).getDoubleOr("rainX", 0), data(p).getDoubleOr("rainY", 0), data(p).getDoubleOr("rainZ", 0));
      PactFx.pulse(p, "blood_rain", c, null);
      SpellKit.dust(l, ParticleTypes.DRIPPING_LAVA, c.x, c.y + 5, c.z, 14, 3, .5, 3, 0);
      SpellKit.dust(l, new DustParticleOptions(0x8a0018, 1.5f), c.x, c.y + 4, c.z, 30, 3, 1.5, 3, 0);
      for (var m : around(p, c, 4)) hurtEvery(p, m, 3, Spellcraft.Element.BLOOD, "blood_rain", 8);
    }
    if (active(p, "maul") && (data(p).getLongOr("maul", 0) - now) % 4 == 0) {
      var m = l.getEntity(data(p).getIntOr("maulTarget", -1));
      if (m instanceof LivingEntity t && t.isAlive() && t.distanceToSqr(p) < 25) {
        hurt(p, t, 5);
        SpellKit.dust(l, ParticleTypes.SWEEP_ATTACK, t.getX(), t.getEyeY(), t.getZ(), 1, 0, 0, 0, 0);
      }
    }
    if (active(p, "leap") && p.onGround() && data(p).getLongOr("leap", 0) - now < 34) {
      data(p).remove("leap");
      for (var m : around(p, p.position(), 4)) {
        hurt(p, m, 8);
        m.push(0, .5, 0);
      }
      SpellKit.dust(l, ParticleTypes.EXPLOSION, p.getX(), p.getY() + .2, p.getZ(), 1, 1.2, .1, 1.2, 0);
      l.playSound(null, p.blockPosition(), Sounds.get("boss.slam"), SoundSource.PLAYERS, 1, 1.3f);
      PactFx.land(p);
    }
    if (active(p, "moonwell") && p.tickCount % 20 == 0) {
      var c = new Vec3(data(p).getDoubleOr("wellX", 0), data(p).getDoubleOr("wellY", 0), data(p).getDoubleOr("wellZ", 0));
      ring(l, c, 5, new DustParticleOptions(0xdfe6ff, 1.2f), 16);
      PactFx.pulse(p, "moonwell", c, null);
      for (var pl : l.getEntitiesOfClass(net.minecraft.world.entity.player.Player.class, new AABB(c, c).inflate(5))) pl.heal(2);
    }
    // Scales of the great forms.
    double scale = active(p, "ancient") ? .6 : active(p, "primal") ? .7 : active(p, "wolfform") ? -.25 : 0;
    Bloodline.modifier(p, net.minecraft.world.entity.ai.attributes.Attributes.SCALE, "art_form", scale,
        net.minecraft.world.entity.ai.attributes.AttributeModifier.Operation.ADD_MULTIPLIED_TOTAL);
    if (active(p, "wolfform") && p.tickCount % 4 == 0)
      SpellKit.dust(l, ParticleTypes.SNOWFLAKE, p.getX(), p.getY() + .5, p.getZ(), 1, .2, .1, .2, 0);
  }

  /** Bleeding, marks, thorns and puppets; called from Noctis' damage hooks. */
  static void outgoing(net.neoforged.neoforge.event.entity.living.LivingIncomingDamageEvent e) {
    var t = e.getEntity();
    if (t.getPersistentData().getLongOr("noctisMarked", 0) > t.level().getGameTime()) e.setAmount(e.getAmount() * 1.3f);
    if (t instanceof ServerPlayer p && active(p, "barkward") && e.getSource().getEntity() instanceof LivingEntity a && a != p)
      a.hurtServer(p.level(), p.damageSources().thorns(p), Spellcraft.scaled(p, 3));
  }

  static void creature(EntityTickEvent.Post e) {
    if (!(e.getEntity() instanceof LivingEntity m) || !(m.level() instanceof ServerLevel l) || m.tickCount % 20 != 0) return;
    var data = m.getPersistentData();
    if (data.getLongOr("noctisBleed", 0) > l.getGameTime()) {
      m.invulnerableTime = 0;
      float tick = 3;
      var by = l.getServer().getPlayerList().getPlayer(java.util.UUID.fromString(data.getStringOr("noctisBleedBy", java.util.UUID.randomUUID().toString())));
      if (by != null) tick = Spellcraft.scaled(by, 3); // a bleed grows with the spell power of whoever opened the wound
      m.hurtServer(l, m.damageSources().magic(), tick);
      SpellKit.dust(l, new DustParticleOptions(0x8a0018, 1), m.getX(), m.getY() + 1, m.getZ(), 6, .2, .4, .2, 0);
    }
    long puppet = data.getLongOr("noctisPuppet", 0);
    if (puppet > 0 && m instanceof Mob mob) {
      if (l.getGameTime() > puppet) {
        if (mob.getCustomName() != null && mob.getCustomName().getString().contains("Thrall")) mob.discard();
        else data.remove("noctisPuppet");
      } else if (mob.getTarget() == null || mob.getTarget() instanceof net.minecraft.world.entity.player.Player) {
        var prey = l.getEntitiesOfClass(Monster.class, mob.getBoundingBox().inflate(16), x -> x != mob && x.isAlive() && x.getPersistentData().getLongOr("noctisPuppet", 0) == 0);
        mob.setTarget(prey.isEmpty() ? null : prey.getFirst());
      }
    }
  }

  /** Puppets and thralls never turn on players. */
  static void targets(net.neoforged.neoforge.event.entity.living.LivingChangeTargetEvent e) {
    var m = e.getEntity();
    if (m.getPersistentData().getLongOr("noctisPuppet", 0) > m.level().getGameTime() && e.getNewAboutToBeSetTarget() instanceof net.minecraft.world.entity.player.Player)
      e.setCanceled(true);
  }

  // ------------------------------------------------------------------ network

  record Sync(int[] loadout, int level, int line, int[] mods, int form, int[] mastery, int[] taught) implements CustomPacketPayload {
    static final Type<Sync> TYPE = new Type<>(Identifier.fromNamespaceAndPath("noctis", "arts"));
    static final StreamCodec<FriendlyByteBuf, Sync> CODEC =
        StreamCodec.of((b, s) -> {
          b.writeVarIntArray(s.loadout);
          b.writeVarInt(s.level);
          b.writeVarInt(s.line + 1);
          b.writeVarIntArray(s.mods);
          b.writeVarInt(s.form + 1);
          b.writeVarIntArray(s.mastery);
          b.writeVarIntArray(s.taught);
        }, b -> new Sync(b.readVarIntArray(), b.readVarInt(), b.readVarInt() - 1, b.readVarIntArray(), b.readVarInt() - 1, b.readVarIntArray(), b.readVarIntArray()));

    public Type<Sync> type() {
      return TYPE;
    }
  }

  static void sync(ServerPlayer p) {
    int[] slots = new int[5];
    for (int i = 0; i < 5; i++) slots[i] = slot(p, i);
    int[] mods = new int[ALL.size()];
    for (int i = 0; i < ALL.size(); i++) mods[i] = ALL.get(i).line < 0 ? -1 : data(p).getIntOr("mod." + ALL.get(i).id, -1);
    if (p.connection != null && p.connection.hasChannel(Sync.TYPE)) Perf.send(p, new Sync(slots, Web.level(p), Bloodline.line(p), mods, Forms.slot(p), Mastery.snapshot(p), Lessons.indices(p)));
  }
}
