package br.noctis;

import static br.noctis.Noctis.*;

import java.util.*;
import net.minecraft.ChatFormatting;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Holder;
import net.minecraft.core.particles.DustParticleOptions;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.Identifier;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.tags.EntityTypeTags;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.InteractionResult;
import net.minecraft.world.effect.MobEffects;
import net.minecraft.world.entity.*;
import net.minecraft.world.entity.ai.attributes.*;
import net.minecraft.world.entity.animal.wolf.Wolf;
import net.minecraft.world.entity.monster.Monster;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.*;
import net.minecraft.world.level.ClipContext;
import net.minecraft.world.level.Level;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.HitResult;
import net.minecraft.world.phys.Vec3;
import net.neoforged.neoforge.common.NeoForge;
import net.neoforged.neoforge.event.ItemAttributeModifierEvent;
import net.neoforged.neoforge.event.entity.living.LivingDamageEvent;
import net.neoforged.neoforge.event.entity.living.LivingIncomingDamageEvent;
import net.neoforged.neoforge.event.entity.player.ItemTooltipEvent;
import net.neoforged.neoforge.event.tick.EntityTickEvent;
import net.neoforged.neoforge.event.tick.PlayerTickEvent;

/**
 * The twelve bloodlines, four per pact. A pact decides the resource, the form and the skill tree;
 * a bloodline is sworn on top of it with an Oath and decides the passive kit, the armour set and
 * the signature weapon. The player stores {@code line} as index + 1, zero while unsworn.
 */
final class Bloodline {
  record Line(
      String id,
      String name,
      String motto,
      int hue,
      String weapon,
      String weaponName,
      String art,
      String artInfo,
      String passive,
      String bonus,
      String home) {
    private String v(String f) {
      return switch (f) {
        case "name" -> name;
        case "motto" -> motto;
        case "weaponName" -> weaponName;
        case "art" -> art;
        case "artInfo" -> artInfo;
        case "passive" -> passive;
        case "bonus" -> bonus;
        default -> home;
      };
    }

    /** One text of this bloodline as a Component (keys noctis.bl.&lt;id&gt;.&lt;field&gt;). */
    net.minecraft.network.chat.MutableComponent c(String f) {
      return T.k("noctis.bl." + id + "." + f, v(f));
    }

    /** The same text as a String in the client's language (screens only). */
    String s(String f) {
      return TC.k("noctis.bl." + id + "." + f, v(f));
    }

    net.minecraft.network.chat.MutableComponent title() {
      return c("name");
    }

    String label() {
      return s("name");
    }
  }

  static final Line[] LINES = {
    new Line("vesper", "House Vesper", "Blood is breeding.", 0xe0354f, "crimson_scythe", "Crimson Scythe", "Reap",
        "Sweep a 5-block arc for 6 damage, healing 1 HP per foe.",
        "Aristocrat • Melee hits steal 5% as health. Full set raises it.",
        "Full set: lifesteal grows with tier.", "Victorian manors of the Overworld and the Court of Thorns"),
    new Line("strigoi", "Strigoi Brood", "We were here first.", 0x8fae6a, "carrion_sickle", "Carrion Sickle", "Swarm",
        "Burst into bats: blind and wither everything ahead, then vanish for 4s.",
        "Nosferatu • Sneak in darkness to turn invisible. Hits wither. Immune to poison.",
        "Full set: longer invisibility and stronger wither.", "Swamps, catacombs and the Weeping Grove"),
    new Line("lilin", "Lilin Coven", "Every drop is a word.", 0xa76bff, "hemomancer_staff", "Hemomancer Staff", "Blood Bolt",
        "Hurl a bolt of blood for 9 damage that returns 3 health to you.",
        "Sorceress • +20 Blood capacity, arts cost 3 less, permanent night vision.",
        "Full set: arts restore 2 Blood.", "Mirror Lakes and coven towers in dark forests"),
    new Line("draugr", "Draugr Host", "Death did not take.", 0x9a2a2a, "grave_greatsword", "Grave Greatsword", "Grave Cleave",
        "Drive a shockwave 8 blocks ahead: 8 damage and a throw into the air.",
        "Revenant • +4 armor, +20% knockback resistance, half sun damage, 5% slower.",
        "Full set: armor rises with tier.", "Barrow fortresses and the Obsidian Spires"),
    new Line("frost", "Frostfang", "The winter remembers.", 0x7fd4ff, "moonclaw", "Moonclaw", "Lunge",
        "Dash forward. Your next hit within 3s deals 6 more damage.",
        "Warrior wolf • Hits slow the target. Immune to freezing.",
        "Full set: more damage while wounded.", "Taiga longhouses and the Glacier of Sorrow"),
    new Line("moonhowl", "Moonhowl Pack", "Never alone.", 0xbfd2f0, "moonhowl_glaive", "Moonhowl Glaive", "Spirit Pack",
        "Call two spirit wolves to fight beside you for 30s.",
        "Pack runner • 15% faster and higher jumps at night.",
        "Full set: spirit wolves last longer.", "Moonlit plains, standing stones and the Mirror Lakes"),
    new Line("bloodmaw", "Bloodmaw Ravagers", "Feed the hunger.", 0xc2452a, "ripper_cleaver", "Ripper Cleaver", "Bloodlust",
        "Rage for 6s: Strength II and 20% lifesteal, but take 20% more damage.",
        "Berserker • +3 damage below half health. Kills heal 2 HP.",
        "Full set: kills heal more.", "Badland camps, bone pits and the Salt of Ashes"),
    new Line("thornhide", "Thornhide Circle", "The root holds.", 0x6fae4a, "thornroot_staff", "Thornroot Staff", "Bramble Snare",
        "Root every monster within 6 blocks for 3s and heal yourself 4 HP.",
        "Druid • Regenerate on grass and moss. Hits entangle. Immune to poison.",
        "Full set: stronger regeneration.", "Old-growth groves and the Weeping Grove"),
    new Line("dawn", "Dawn Order", "Light does not bargain.", 0xffd84a, "sunlance", "Sunlance", "Sunbolt",
        "Fire a ray of light for 7 damage that ignites and reveals.",
        "Knight • +3 damage to undead. Strike clan guards 15% harder.",
        "Full set: take less damage from monsters.", "Chapel fortresses and the Penitent Dunes"),
    new Line("gunwarden", "Gunwardens", "Silver speaks once.", 0xd9a441, "silver_flintlock", "Silver Flintlock", "Silver Shot",
        "Fire a silver ball for 12 damage, 18 against vampires and werewolves. Uses Silver Shot.",
        "Marksman • Projectiles deal 30% more damage. Crossbows reload faster.",
        "Full set: firearms reload faster.", "Watchtowers, frontier forts and the Salt of Ashes"),
    new Line("arcanum", "Arcanum", "Name it, and it kneels.", 0x3fc7c0, "sigil_tome", "Sigil Tome", "Arcane Volley",
        "Loose three seeking sigils at the nearest monsters for 6 damage each.",
        "Hermetic • Focus returns twice as fast. Area arts reach 2 blocks farther.",
        "Full set: arts cost less.", "Observatories, libraries and the Mirror Lakes"),
    new Line("nightblade", "Nightblades", "Unseen. Unheard. Done.", 0x8a8a9a, "twin_kukris", "Twin Kukris", "Shadowstep",
        "Step behind the creature you look at. Your next hit within 3s deals double damage.",
        "Assassin • Hits from behind deal 50% more. 5% faster.",
        "Full set: backstabs hit harder.", "Rooftop hideouts, sewers and the Obsidian Spires"),
      new Line("bjorn", "Bjornheim Hold", "The hall stands.", 0x2f6bb8, "skullsplitter", "Skullsplitter Greataxe", "Shieldwall",
        "Plant your feet: take less damage for 5s, gain a ward of 4 hearts and hurl everything within 5 blocks back.",
        "Jarl \u2022 +3 hearts, 25% knockback resistance, and you mend while no one has struck you for 8s. Hits above 80% health land 2 harder.",
        "Full set: more hearts and a faster mend.", "Fjord longhouses, rune-stone steadings and the Hallowed Pines"),
};
  static final int VESPER = 0, STRIGOI = 1, LILIN = 2, DRAUGR = 3, FROST = 4, MOONHOWL = 5,
      BLOODMAW = 6, THORNHIDE = 7, DAWN = 8, GUNWARDEN = 9, ARCANUM = 10, NIGHTBLADE = 11, BJORN = 12;
  /** The pact of every bloodline, in line order. The werewolves have five: the Bjornheim Hold comes last. */
  static final int[] PACT_OF = {1, 1, 1, 1, 2, 2, 2, 2, 3, 3, 3, 3, 2};
  /** The bloodlines of each pact (index 0 is unused), in the order the Hall of Oaths lays them out. */
  static final int[][] BY_PACT = {{}, {0, 1, 2, 3}, {4, 5, 6, 7, 12}, {8, 9, 10, 11}};
  /** Reagent each Oath and Initiate piece asks for, in line order. */
  static final String[] REAGENT = {
    "minecraft:wither_rose", "minecraft:rotten_flesh", "minecraft:amethyst_shard", "minecraft:iron_ingot",
    "minecraft:snowball", "noctis:spirit_pearl", "noctis:spirit_quartz", "noctis:silverbloom",
    "minecraft:gold_ingot", "minecraft:copper_ingot", "minecraft:lapis_lazuli", "minecraft:ink_sac",
    "minecraft:honeycomb"
  };
  static final int[] HUE = {0xc88cfb, 0xff6578, 0x72dafa, 0xffbe5b};
  static final String[] TIER_NAME = {T.n("Initiate"), T.n("Adept"), T.n("Ascendant"), T.n("Exalted"), T.n("Eternal")};

  static int pact(int line) {
    return PACT_OF[line];
  }

  /** The bloodlines of a pact, in Hall order. */
  static int[] linesOf(int pact) {
    return BY_PACT[Math.clamp(pact, 0, 3)];
  }

  /** The first bloodline of a pact: the lead of its hall, and the face of an unsworn member. */
  static int first(int pact) {
    return pact >= 1 && pact <= 3 ? BY_PACT[pact][0] : 0;
  }

  /** Place of a bloodline inside its pact: 0..3, or 4 for the fifth werewolf line. */
  static int place(int line) {
    int[] all = BY_PACT[pact(line)];
    for (int i = 0; i < all.length; i++) if (all[i] == line) return i;
    return 0;
  }

  /** The bloodline a player has sworn, or -1. */
  static int line(Player p) {
    int l = get(p, "line") - 1;
    return l >= 0 && pact(l) == get(p, "path") ? l : -1;
  }

  static boolean is(Player p, int line) {
    return line(p) == line;
  }

  static void init() {
    for (int i = 0; i < LINES.length; i++) {
      int line = i;
      var l = LINES[i];
      Foundry.items.put(
          "oath_" + l.id, ITEMS.registerItem("oath_" + l.id, p -> new Oath(p.stacksTo(1).rarity(Rarity.UNCOMMON), line)));
      var holder =
          ITEMS.registerItem(
              l.weapon,
              p -> {
                p = p.rarity(Rarity.RARE).fireResistant();
                return switch (line) {
                  case GUNWARDEN, ARCANUM -> new Signature(p.stacksTo(1).durability(600), line);
                  case LILIN, THORNHIDE -> new Signature(p.sword(ToolMaterial.NETHERITE, 1, -2.4f), line);
                  case DRAUGR -> new Signature(p.sword(ToolMaterial.NETHERITE, 6, -3.1f), line);
                  case VESPER -> new Signature(p.sword(ToolMaterial.NETHERITE, 3, -2.8f), line);
                  case BLOODMAW -> new Signature(p.sword(ToolMaterial.NETHERITE, 5, -3f), line);
                  case BJORN -> new Signature(p.sword(ToolMaterial.NETHERITE, 7, -3.2f), line);
                  case FROST, NIGHTBLADE -> new Signature(p.sword(ToolMaterial.NETHERITE, 0, -1.6f), line);
                  case STRIGOI, MOONHOWL -> new Signature(p.sword(ToolMaterial.NETHERITE, 1.5f, -2.2f), line);
                  default -> new Signature(p.sword(ToolMaterial.NETHERITE, 2, -2.6f), line);
                };
              });
      Foundry.items.put(l.weapon, holder);
      Runes.SOCKETS.put(l.weapon, 3);
    }
    Foundry.items.put("silver_shot", ITEMS.registerSimpleItem("silver_shot", p -> p.stacksTo(64)));
    Foundry.items.put(
        "blunderbuss",
        ITEMS.registerItem("blunderbuss", p -> new Signature(p.stacksTo(1).durability(400), -2)));
    var bus = NeoForge.EVENT_BUS;
    bus.addListener(net.neoforged.neoforge.event.tick.PlayerTickEvent.Post.class, Perf.w("Bloodline.tick", Bloodline::tick));
    bus.addListener(Bloodline::reach);
    bus.addListener(Bloodline::outgoing);
    bus.addListener(Bloodline::incoming);
    bus.addListener(Bloodline::dealt);
    bus.addListener(Bloodline::tooltip);
    bus.addListener(net.neoforged.neoforge.event.tick.EntityTickEvent.Post.class, Perf.w("Bloodline.spirits", Bloodline::spirits));
  }

  // ------------------------------------------------------------------ gear identity

  /** Bloodline index of a gear piece or signature weapon, or -1. */
  static int lineOf(ItemStack stack) {
    if (stack.isEmpty()) return -1;
    String id = Runes.key(stack);
    for (int i = 0; i < LINES.length; i++) {
      if (id.equals(LINES[i].weapon)) return i;
      String set = LINES[i].id();
      String bare = id.startsWith(Foundry.TIERS[tier(id)]) ? id.substring(Foundry.TIERS[tier(id)].length()) : id;
      if (bare.startsWith(set + "_")) return i;
    }
    return -1;
  }

  /** Pact 1..3 of a gear piece, or -1. */
  static int clan(ItemStack stack) {
    int line = lineOf(stack);
    return line < 0 ? -1 : pact(line);
  }

  static boolean signature(ItemStack stack) {
    int line = lineOf(stack);
    return line >= 0 && Runes.key(stack).equals(LINES[line].weapon);
  }

  static int tier(String id) {
    for (int t = 0; t < Foundry.TIERS.length; t++)
      if (!Foundry.TIERS[t].isEmpty() && id.startsWith(Foundry.TIERS[t])) return t;
    return 1;
  }

  /** Lowest tier among four worn pieces of one bloodline, or -1 without a full set. */
  static int set(LivingEntity e, int line) {
    if (line < 0) return -1;
    int low = 9;
    for (var slot :
        new EquipmentSlot[] {
          EquipmentSlot.HEAD, EquipmentSlot.CHEST, EquipmentSlot.LEGS, EquipmentSlot.FEET
        }) {
      var stack = e.getItemBySlot(slot);
      if (lineOf(stack) != line || signature(stack)) return -1;
      low = Math.min(low, tier(Runes.key(stack)));
    }
    return low;
  }

  static int set(ServerPlayer p) {
    return set(p, line(p));
  }

  // ------------------------------------------------------------------ passives

  static void modifier(
      ServerPlayer p, Holder<Attribute> attribute, String id, double value, AttributeModifier.Operation op) {
    var a = p.getAttribute(attribute);
    if (a == null) return;
    var key = Identifier.fromNamespaceAndPath("noctis", id);
    var old = a.getModifier(key);
    if (old != null && old.amount() == value) return;
    a.removeModifier(key);
    if (value != 0) a.addTransientModifier(new AttributeModifier(key, value, op));
  }

  static boolean dark(ServerPlayer p) {
    return p.level().getMaxLocalRawBrightness(p.blockPosition()) < 8;
  }

  static void tick(PlayerTickEvent.Post e) {
    if (!(e.getEntity() instanceof ServerPlayer p) || p.tickCount % 20 != 3) return;
    int f = get(p, "path"), s = f == 0 ? 0 : stage(p), line = line(p), tier = set(p);
    var l = p.level();
    boolean night = !l.isBrightOutside();
    var add = AttributeModifier.Operation.ADD_VALUE;
    var mul = AttributeModifier.Operation.ADD_MULTIPLIED_BASE;
    float before = p.getMaxHealth();
    // The vampire's gift: sight in the dark, always on, without the swirl of particles.
    if (f == 1 && line >= 0) p.addEffect(new net.minecraft.world.effect.MobEffectInstance(net.minecraft.world.effect.MobEffects.NIGHT_VISION, 300, 0, true, false, true));
    // Pact growth: vampires gain vitality, werewolves strength, hunters discipline.
    modifier(p, Attributes.MAX_HEALTH, "blood_health",
        (f == 1 ? 2 * s : f == 2 && s == 3 ? 4 : 0) + (f == 0 ? 0 : 2 * get(p, "hearts")) + (line == BJORN ? 6 + 2 * Math.max(0, tier + 1) : 0), add);
    modifier(p, Attributes.ATTACK_DAMAGE, "blood_damage", f == 2 ? s : f == 1 && night ? 1 : 0, add);
    modifier(p, Attributes.ARMOR, "blood_armor",
        (f == 3 ? 1 + s : f == 2 && night ? 2 : 0) + (line == DRAUGR ? 4 + Math.max(0, tier) : 0), add);
    modifier(p, Attributes.ATTACK_SPEED, "blood_speed", f == 3 ? .05 * s : 0, mul);
    modifier(p, Attributes.MOVEMENT_SPEED, "blood_stride",
        (f == 1 && night ? .05 : 0) + (line == MOONHOWL && night ? .15 : 0) + (line == NIGHTBLADE ? .05 : 0)
            - (line == DRAUGR ? .05 : 0), mul);
    modifier(p, Attributes.JUMP_STRENGTH, "blood_leap", line == MOONHOWL && night ? .12 : 0, add);
    modifier(p, Attributes.KNOCKBACK_RESISTANCE, "blood_anchor", line == DRAUGR ? .2 : line == BJORN ? .25 : 0, add);
    modifier(p, Attributes.SAFE_FALL_DISTANCE, "blood_fall", f == 1 ? 3 : f == 2 ? 2 : 0, add);
    if (p.getMaxHealth() < before && p.getHealth() > p.getMaxHealth()) p.setHealth(p.getMaxHealth());
    switch (line) {
      case STRIGOI -> {
        p.removeEffect(MobEffects.POISON);
        if (p.isShiftKeyDown() && dark(p)) buff(p, MobEffects.INVISIBILITY, 30 + 10 * Math.max(0, tier + 1), 0);
      }
      case LILIN -> buff(p, MobEffects.NIGHT_VISION, 260, 0);
      case FROST -> p.setTicksFrozen(0);
      case BJORN -> {
        if (p.tickCount - p.getLastHurtByMobTimestamp() > 160 && p.tickCount % (tier >= 2 ? 40 : 80) == 3 && p.getHealth() < p.getMaxHealth()) p.heal(1);
      }
      case THORNHIDE -> {
        p.removeEffect(MobEffects.POISON);
        var floor = l.getBlockState(p.blockPosition().below());
        if ((floor.is(net.minecraft.world.level.block.Blocks.GRASS_BLOCK)
                || floor.is(net.minecraft.world.level.block.Blocks.MOSS_BLOCK)
                || floor.is(net.minecraft.world.level.block.Blocks.PODZOL))
            && p.tickCount % (tier >= 2 ? 40 : 80) == 3) p.heal(1);
      }
      default -> {}
    }
    if (line >= 0 && tier >= 0) Deeds.award(p, "full_set");
  }

  static void reach(ItemAttributeModifierEvent e) {
    if (Runes.key(e.getItemStack()).equals("sunlance") || Runes.key(e.getItemStack()).equals("moonhowl_glaive"))
      e.addModifier(
          Attributes.ENTITY_INTERACTION_RANGE,
          new AttributeModifier(Identifier.fromNamespaceAndPath("noctis", "lance_reach"), 1.5,
              AttributeModifier.Operation.ADD_VALUE),
          EquipmentSlotGroup.MAINHAND);
  }

  static boolean behind(LivingEntity attacker, LivingEntity target) {
    var facing = Vec3.directionFromRotation(0, target.getYRot());
    var to = attacker.position().subtract(target.position()).normalize();
    return facing.x * to.x + facing.z * to.z < -.3;
  }

  static void outgoing(LivingIncomingDamageEvent e) {
    var source = e.getSource();
    var target = e.getEntity();
    if (!(source.getEntity() instanceof ServerPlayer p)) return;
    int f = get(p, "path"), line = line(p), tier = set(p);
    if (f == 0) return;
    float amount = e.getAmount();
    boolean melee = source.getDirectEntity() == p;
    if (source.is(net.minecraft.tags.DamageTypeTags.IS_PROJECTILE) && line == GUNWARDEN) amount *= 1.3f;
    if (melee) {
      if (f == 2 && line == FROST && tier >= 0 && p.getHealth() < p.getMaxHealth() * .5f) amount += 1 + tier;
      if (line == BLOODMAW && p.getHealth() < p.getMaxHealth() * .5f) amount += 3;
      if (line == BJORN && p.getHealth() >= p.getMaxHealth() * .8f) amount += 2;
      if (line == DAWN && target.is(EntityTypeTags.UNDEAD)) amount += 3;
      if (line == STRIGOI) buff(target, MobEffects.WITHER, 40 + 20 * Math.max(0, tier), tier >= 3 ? 1 : 0);
      if (line == FROST) buff(target, MobEffects.SLOWNESS, 40, 0);
      if (line == THORNHIDE) buff(target, MobEffects.SLOWNESS, 30, 1);
      if (line == NIGHTBLADE && behind(p, target)) amount *= 1.5f + .1f * Math.max(0, tier + 1);
      if (active(p, "lunge")) {
        amount += 6;
        data(p).remove("lunge");
        p.level().sendParticles(ParticleTypes.CRIT, target.getX(), target.getEyeY(), target.getZ(), 14, .3, .3, .3, .4);
      }
      if (active(p, "ambush")) {
        amount *= 2;
        data(p).remove("ambush");
        p.level().sendParticles(ParticleTypes.SWEEP_ATTACK, target.getX(), target.getEyeY(), target.getZ(), 2, .2, .2, .2, 0);
      }
    }
    if (f == 3 && (Clans.faction(target) == 1 || Clans.faction(target) == 2)) amount *= 1.15f;
    e.setAmount(amount);
  }

  static void incoming(LivingIncomingDamageEvent e) {
    if (!(e.getEntity() instanceof ServerPlayer p)) return;
    int line = line(p), tier = set(p);
    float amount = e.getAmount();
    if (line == DAWN && tier >= 0 && e.getSource().getEntity() instanceof Monster) amount *= 1 - .05f * (tier + 1);
    if (active(p, "bloodlust")) amount *= 1.2f;
    e.setAmount(amount);
  }

  /** Guards the second blow of the Twin Kukris against answering itself. */
  private static boolean twinBlow;

  static void dealt(LivingDamageEvent.Post e) {
    if (!(e.getSource().getDirectEntity() instanceof ServerPlayer p) || e.getHealthDamage() <= 0) return;
    // Twin Kukris: two daggers, one per hand. While the off hand is empty every blow lands a second one.
    if (!twinBlow
        && e.getSource().is(net.minecraft.world.damagesource.DamageTypes.PLAYER_ATTACK)
        && Runes.key(p.getMainHandItem()).equals("twin_kukris")
        && p.getOffhandItem().isEmpty()
        && e.getEntity().isAlive()
        && p.level() instanceof net.minecraft.server.level.ServerLevel sl) {
      twinBlow = true;
      try {
        e.getEntity().invulnerableTime = 0;
        e.getEntity().hurtServer(sl, p.damageSources().playerAttack(p), e.getHealthDamage() * .45f);
        sl.sendParticles(ParticleTypes.CRIT, e.getEntity().getX(), e.getEntity().getY(0.6), e.getEntity().getZ(), 6, .25, .25, .25, .2);
      } finally {
        twinBlow = false;
      }
    }
    int line = line(p), tier = set(p);
    float steal = 0;
    if (line == VESPER) steal = .05f + (tier >= 0 ? .03f * (tier + 1) : 0);
    if (active(p, "bloodlust")) steal += .2f;
    if (steal > 0) p.heal(e.getHealthDamage() * steal);
  }

  /** Called by Noctis when a bound player kills a monster. */
  static void kill(ServerPlayer p) {
    if (is(p, BLOODMAW)) p.heal(2 + Math.max(0, set(p) + 1));
  }

  static int artDiscount(ServerPlayer p) {
    return is(p, LILIN) ? 3 : is(p, ARCANUM) && set(p) >= 0 ? 2 : 0;
  }

  static int artReach(ServerPlayer p) {
    return is(p, ARCANUM) ? 2 : 0;
  }

  static int capacity(Player p) {
    return line(p) == LILIN ? 20 : 0;
  }

  // ------------------------------------------------------------------ tooltips

  static void tooltip(ItemTooltipEvent e) {
    var stack = e.getItemStack();
    int line = lineOf(stack);
    if (line < 0) return;
    var tip = e.getToolTip();
    var l = LINES[line];
    String id = Runes.key(stack);
    boolean signature = id.equals(l.weapon);
    int at = Math.min(1, tip.size());
    tip.add(at, T.tr("%s • %s", signature ? T.tr("Signature") : T.tr(TIER_NAME[tier(id)]), l.title()).withColor(l.hue));
    if (signature) {
      tip.add(at + 1, T.tr("Use: %s", l.c("art")).withStyle(ChatFormatting.GOLD));
      tip.add(at + 2, l.c("artInfo").withStyle(ChatFormatting.GRAY));
      if (id.equals("twin_kukris"))
        tip.add(at + 3, T.tr("One dagger in each hand: with your off hand empty every blow lands a second strike for 45% damage.").withStyle(ChatFormatting.DARK_AQUA));
    } else if (!id.endsWith("_blade"))
      tip.add(at + 1, l.c("bonus").withStyle(ChatFormatting.DARK_GRAY));
    else
      tip.add(at + 1, T.tr("Restores %s energy per monster kill", 2 + 2 * tier(id)).withStyle(ChatFormatting.DARK_GRAY));
  }

  // ------------------------------------------------------------------ oaths

  static class Oath extends Item {
    final int line;

    Oath(Properties p, int line) {
      super(p);
      this.line = line;
    }

    @Override
    public InteractionResult use(Level level, Player user, InteractionHand hand) {
      if (!(user instanceof ServerPlayer p)) return InteractionResult.SUCCESS;
      if (!swear(p, line)) return InteractionResult.FAIL;
      Foundry.consume(p, p.getItemInHand(hand));

      return InteractionResult.SUCCESS;
    }
  }

  /**
   * Swears a player to a bloodline (from an Oath item or from the Hall of Oaths). Returns false,
   * with a message, when the pact does not match or an oath is already sworn.
   */
  static boolean swear(ServerPlayer p, int line) {
    var l = LINES[line];
    if (get(p, "path") != pact(line)) {
      say(p, T.tr("§7Only a %s can swear to %s.", T.tr(NAME_LC[pact(line)]), l.title()));
      return false;
    }
    if (line(p) >= 0) {
      say(p, T.tr("§7You are sworn to %s. The Elixir of Oblivion breaks an oath.", LINES[line(p)].title()));
      return false;
    }
    put(p, "line", line + 1);
    Web.grantInnate(p);
    Herald.queue(p,4+line);
    // The return may happen at noon. Never shorten a ritual shroud.
    if (pact(line) == 1 && data(p).getLongOr("shroud",0) < now(p)+600) {
      data(p).putLong("shroud",now(p)+600);
      say(p,T.tr("§6Oath shelter lasts 30 seconds. Find shade or equip a helmet."));
    }
    var lvl = p.level();
    lvl.sendParticles(new DustParticleOptions(l.hue, 1.6f), p.getX(), p.getY() + 1, p.getZ(), 60, .6, .9, .6, 0);
    lvl.playSound(null, p.blockPosition(), SoundEvents.RESPAWN_ANCHOR_SET_SPAWN, SoundSource.PLAYERS, 1, .8f);
    say(p, T.tr("§d✦ %s §7• %s", l.title(), l.c("motto")));
    say(p, T.tr("§7%s", l.c("passive")));
    Deeds.award(p, "oath");
    // The book, the web and the arts all change with the bloodline: tell the client now.
    Web.sync(p);
    Arts.sync(p);
    Ledger.screen(p, -3);
    return true;
  }

  // ------------------------------------------------------------------ signature arts

  static boolean foe(LivingEntity m, ServerPlayer p) {
    if (m == p || !m.isAlive() || m instanceof Player) return false;
    if (m instanceof TamableAnimal t && t.isOwnedBy(p)) return false;
    return Clans.faction(m) == 0 || !Clans.friendly(Clans.faction(m), p);
  }

  static List<LivingEntity> ahead(ServerPlayer p, double range, double cone) {
    var look = p.getLookAngle();
    var list = new ArrayList<LivingEntity>();
    for (var m : p.level().getEntitiesOfClass(LivingEntity.class, p.getBoundingBox().inflate(range))) {
      var to = m.position().subtract(p.position());
      if (foe(m, p) && to.lengthSqr() <= range * range && to.normalize().dot(look) >= cone) list.add(m);
    }
    return list;
  }

  /** Walks a ray and returns the first creature it meets, or null. Draws the trail. */
  static LivingEntity ray(ServerPlayer p, double range, net.minecraft.core.particles.ParticleOptions trail) {
    var l = p.level();
    var from = p.getEyePosition();
    var look = p.getLookAngle();
    var hit = l.clip(new ClipContext(from, from.add(look.scale(range)), ClipContext.Block.COLLIDER, ClipContext.Fluid.NONE, p));
    double reach = hit.getType() == HitResult.Type.MISS ? range : hit.getLocation().distanceTo(from);
    for (double d = 1; d <= reach; d += .5) {
      var v = from.add(look.scale(d));
      if (trail != null) l.sendParticles(trail, v.x, v.y, v.z, 1, .02, .02, .02, 0);
      for (var m : l.getEntitiesOfClass(LivingEntity.class, new AABB(v, v).inflate(.5), x -> foe(x, p)))
        return m;
    }
    return null;
  }

  static boolean silverFoe(LivingEntity m) {
    return m instanceof ServerPlayer t ? get(t, "path") == 1 || get(t, "path") == 2 : Clans.faction(m) == 1 || Clans.faction(m) == 2
        || m.getPersistentData().getIntOr("noctisHouse", 0) > 0;
  }

  static boolean ammo(ServerPlayer p) {
    if (p.isCreative()) return true;
    var inv = p.getInventory();
    for (int i = 0; i < inv.getContainerSize(); i++) {
      var s = inv.getItem(i);
      if (s.is(Foundry.item("silver_shot"))) {
        s.shrink(1);
        return true;
      }
    }
    return false;
  }

  static class Signature extends Item {
    /** Bloodline index, or -2 for the blunderbuss. */
    final int line;

    Signature(Properties p, int line) {
      super(p);
      this.line = line;
    }

    @Override
    public InteractionResult use(Level level, Player user, InteractionHand hand) {
      if (!(user instanceof ServerPlayer p)) return InteractionResult.SUCCESS;
      var stack = p.getItemInHand(hand);
      if (p.getCooldowns().isOnCooldown(stack)) return InteractionResult.FAIL;
      var l = p.level();
      if (line == -2) return blunderbuss(p, stack, hand);
      var data = LINES[line];
      if (get(p, "path") != pact(line)) {
        say(p, T.tr("§7The %s answers only to a sworn %s.", data.c("weaponName"), T.tr(NAME_LC[pact(line)])));
        return InteractionResult.FAIL;
      }
      boolean gun = line == GUNWARDEN;
      int price = gun ? 3 : 8;
      if (get(p, "power") < price) {
        say(p, T.tr("§7Requires %s %s.", price, T.tr(ENERGY[pact(line)])));
        return InteractionResult.FAIL;
      }
      if (gun && !ammo(p)) {
        say(p, T.tr("§7Out of Silver Shot."));
        l.playSound(null, p.blockPosition(), SoundEvents.DISPENSER_FAIL, SoundSource.PLAYERS, 1, 1.4f);
        return InteractionResult.FAIL;
      }
      int tier = is(p, line) ? set(p) : -1;
      gain(p, -price);
      int cooldown = switch (line) {
        case GUNWARDEN -> tier >= 0 ? 24 : 34;
        case LILIN, ARCANUM -> 60;
        case MOONHOWL -> 600;
        case BLOODMAW, STRIGOI -> 300;
        case BJORN -> 360;
        case THORNHIDE -> 240;
        case DRAUGR -> 140;
        default -> 100;
      };
      p.getCooldowns().addCooldown(stack, cooldown);
      p.swing(hand, true);
      if (is(p, LILIN) && set(p) >= 0) gain(p, 2);
      Web.casting(p);
      art(p, line, tier);
      stack.hurtAndBreak(1, p, hand == InteractionHand.MAIN_HAND ? EquipmentSlot.MAINHAND : EquipmentSlot.OFFHAND);
      Deeds.award(p, "signature");
      return InteractionResult.SUCCESS;
    }
  }

  static InteractionResult blunderbuss(ServerPlayer p, ItemStack stack, InteractionHand hand) {
    var l = p.level();
    if (get(p, "path") != 3) {
      say(p, T.tr("§7Only a hunter knows how to load a blunderbuss."));
      return InteractionResult.FAIL;
    }
    if (!ammo(p)) {
      say(p, T.tr("§7Out of Silver Shot."));
      return InteractionResult.FAIL;
    }
    p.getCooldowns().addCooldown(stack, is(p, GUNWARDEN) ? 40 : 60);
    var look = p.getLookAngle();
    for (int i = 0; i < 7; i++) {
      var dir = look.add((p.getRandom().nextDouble() - .5) * .35, (p.getRandom().nextDouble() - .5) * .2, (p.getRandom().nextDouble() - .5) * .35).normalize();
      var from = p.getEyePosition();
      for (double d = 1; d <= 10; d += .5) {
        var v = from.add(dir.scale(d));
        if (!l.isEmptyBlock(BlockPos.containing(v))) break;
        if (d % 2 == 0) l.sendParticles(ParticleTypes.SMOKE, v.x, v.y, v.z, 1, 0, 0, 0, 0);
        var hit = l.getEntitiesOfClass(LivingEntity.class, new AABB(v, v).inflate(.4), x -> foe(x, p));
        if (!hit.isEmpty()) {
          var m = hit.getFirst();
          Spellcraft.legacyHit(p, m, BLUNDERBUSS_PELLET, GUNWARDEN); // silver x1.5 is the element's rule
          break;
        }
      }
    }
    p.push(-look.x * .5, .1, -look.z * .5);
    p.hurtMarked = true;
    l.sendParticles(ParticleTypes.EXPLOSION, p.getX() + look.x * 1.2, p.getEyeY() - .2 + look.y, p.getZ() + look.z * 1.2, 1, 0, 0, 0, 0);
    l.playSound(null, p.blockPosition(), SoundEvents.GENERIC_EXPLODE.value(), SoundSource.PLAYERS, .9f, 1.6f);
    stack.hurtAndBreak(1, p, hand == InteractionHand.MAIN_HAND ? EquipmentSlot.MAINHAND : EquipmentSlot.OFFHAND);
    return InteractionResult.SUCCESS;
  }

  /**
   * One pellet of the blunderbuss. Every damage number of a signature art is the <b>unscaled</b> base handed to
   * {@link Spellcraft#legacyHit}: the one place that multiplies by {@code Spellcraft.powerMult} (= {@code Might.spellMult}), applies the
   * element and combos, half the armour for physical shapes, the per-hit cap and the hit budget. Do not multiply a base here: it would
   * count twice (docs/POWERS.md 1.3). Seven pellets of 3 land because a discrete hit resets hit immunity (the old playerAttack hit
   * kept only the first pellet), so the total at x1.0 is 21 where it used to be about 4 to 6.
   */
  static final float BLUNDERBUSS_PELLET = 3f;

  static void art(ServerPlayer p, int line, int tier) {
    var l = p.level();
    var look = p.getLookAngle();
    int hue = LINES[line].hue;
    var dust = new DustParticleOptions(hue, 1.3f);
    switch (line) {
      case VESPER -> {
        int hits = 0;
        for (var m : ahead(p, 5, .35)) if (Spellcraft.legacyHit(p, m, 6, VESPER)) hits++;
        p.heal(hits);
        for (int i = -6; i <= 6; i++) {
          var v = look.yRot(i * .14f).scale(3.2);
          l.sendParticles(dust, p.getX() + v.x, p.getY() + 1.1, p.getZ() + v.z, 2, .1, .1, .1, 0);
        }
        l.playSound(null, p.blockPosition(), Sounds.get("art.scythe"), SoundSource.PLAYERS, 1, 1);
      }
      case STRIGOI -> {
        for (var m : ahead(p, 7, .5)) {
          buff(m, MobEffects.BLINDNESS, 80, 0);
          buff(m, MobEffects.WITHER, 100, 1);
          Spellcraft.legacyHit(p, m, 4, STRIGOI);
        }
        for (int i = 0; i < 40; i++) {
          var v = look.scale(1 + i * .15).add(p.getRandom().nextGaussian() * .4, p.getRandom().nextGaussian() * .3, p.getRandom().nextGaussian() * .4);
          l.sendParticles(ParticleTypes.SQUID_INK, p.getX() + v.x, p.getEyeY() + v.y, p.getZ() + v.z, 1, 0, 0, 0, .02);
        }
        buff(p, MobEffects.INVISIBILITY, 80, 0);
        buff(p, MobEffects.SPEED, 80, 1);
        l.playSound(null, p.blockPosition(), Sounds.get("art.bat_swarm"), SoundSource.PLAYERS, 1.5f, 1);
      }
      case LILIN -> {
        var m = ray(p, 20, dust);
        if (m != null) {
          Spellcraft.legacyHit(p, m, 9, LILIN);
          p.heal(3);
          l.sendParticles(ParticleTypes.DAMAGE_INDICATOR, m.getX(), m.getEyeY(), m.getZ(), 6, .3, .3, .3, .1);
        }
        l.playSound(null, p.blockPosition(), Sounds.get("art.blood_cast"), SoundSource.PLAYERS, 1, 1);
      }
      case DRAUGR -> {
        var flat = new Vec3(look.x, 0, look.z).normalize();
        var hit = new HashSet<LivingEntity>();
        for (double d = 1; d <= 8; d += .5) {
          var v = p.position().add(flat.scale(d));
          l.sendParticles(ParticleTypes.CAMPFIRE_COSY_SMOKE, v.x, v.y + .1, v.z, 1, .1, 0, .1, .01);
          if (((int) (d * 2)) % 2 == 0) l.sendParticles(dust, v.x, v.y + .2, v.z, 3, .4, .05, .4, 0);
          for (var m : l.getEntitiesOfClass(LivingEntity.class, new AABB(v, v).inflate(1, 1.5, 1), x -> foe(x, p)))
            if (hit.add(m) && Spellcraft.legacyHit(p, m, 8, DRAUGR)) {
              m.push(0, .7, 0);
              m.hurtMarked = true;
            }
        }
        l.playSound(null, p.blockPosition(), SoundEvents.GENERIC_EXPLODE.value(), SoundSource.PLAYERS, .8f, .6f);
      }
      case FROST -> {
        p.push(look.x * 1.5, .3, look.z * 1.5);
        p.hurtMarked = true;
        data(p).putLong("lunge", now(p) + 60);
        buff(p, MobEffects.SLOW_FALLING, 30, 0);
        l.sendParticles(ParticleTypes.SNOWFLAKE, p.getX(), p.getY() + .8, p.getZ(), 30, .3, .4, .3, .12);
        l.playSound(null, p.blockPosition(), SoundEvents.RAVAGER_ROAR, SoundSource.PLAYERS, .6f, 1.3f);
      }
      case MOONHOWL -> {
        int life = 600 + Math.max(0, tier + 1) * 200;
        for (int i = 0; i < 2; i++) {
          var wolf = EntityType.WOLF.create(l, EntitySpawnReason.MOB_SUMMONED);
          if (wolf == null) continue;
          wolf.snapTo(p.getX() + (i * 2 - 1), p.getY(), p.getZ(), p.getYRot(), 0);
          wolf.tame(p);
          wolf.getPersistentData().putLong("noctisSpirit", l.getGameTime() + life);
          wolf.setCustomName(T.tr("§bSpirit Wolf"));
          wolf.getAttribute(Attributes.MAX_HEALTH).setBaseValue(30);
          wolf.setHealth(30);
          wolf.getAttribute(Attributes.ATTACK_DAMAGE).setBaseValue(6);
          buff(wolf, MobEffects.SPEED, life, 0);
          l.addFreshEntity(wolf);
          l.sendParticles(ParticleTypes.SOUL, wolf.getX(), wolf.getY() + .5, wolf.getZ(), 20, .3, .4, .3, .03);
        }
        l.playSound(null, p.blockPosition(), Sounds.get("art.howl"), SoundSource.PLAYERS, 2, 1);
      }
      case BJORN -> {
        buff(p, MobEffects.RESISTANCE, 100 + 20 * Math.max(0, tier + 1), 1);
        buff(p, MobEffects.ABSORPTION, 200, 1);
        for (var m : l.getEntitiesOfClass(LivingEntity.class, p.getBoundingBox().inflate(5), x -> foe(x, p))) {
          var away = m.position().subtract(p.position()).multiply(1, 0, 1).normalize();
          m.push(away.x * 1.6, .45, away.z * 1.6);
          m.hurtMarked = true;
          buff(m, MobEffects.SLOWNESS, 60, 1);
        }
        for (int i = 0; i < 48; i++) {
          double a = i * Math.PI / 24;
          l.sendParticles(dust, p.getX() + Math.cos(a) * 3.2, p.getY() + .15 + (i % 2) * .5, p.getZ() + Math.sin(a) * 3.2, 1, 0, .1, 0, 0);
        }
        l.sendParticles(ParticleTypes.CRIT, p.getX(), p.getY() + 1, p.getZ(), 30, 1.4, .5, 1.4, .3);
        l.playSound(null, p.blockPosition(), SoundEvents.SHIELD_BLOCK.value(), SoundSource.PLAYERS, 1.6f, .55f);
        l.playSound(null, p.blockPosition(), SoundEvents.RAVAGER_ROAR, SoundSource.PLAYERS, .8f, .7f);
      }
      case BLOODMAW -> {
        data(p).putLong("bloodlust", now(p) + 120);
        buff(p, MobEffects.STRENGTH, 120, 1);
        l.sendParticles(dust, p.getX(), p.getY() + 1, p.getZ(), 40, .5, .8, .5, 0);
        l.playSound(null, p.blockPosition(), SoundEvents.RAVAGER_ROAR, SoundSource.PLAYERS, 1, .9f);
      }
      case THORNHIDE -> {
        for (var m : l.getEntitiesOfClass(LivingEntity.class, p.getBoundingBox().inflate(6), x -> foe(x, p))) {
          buff(m, MobEffects.SLOWNESS, 60, 9);
          buff(m, MobEffects.POISON, 80, 0);
          l.sendParticles(ParticleTypes.COMPOSTER, m.getX(), m.getY() + .3, m.getZ(), 16, .4, .2, .4, 0);
        }
        p.heal(4);
        for (int i = 0; i < 36; i++) {
          double a = i * Math.PI / 18;
          l.sendParticles(dust, p.getX() + Math.cos(a) * 6, p.getY() + .2, p.getZ() + Math.sin(a) * 6, 1, 0, .1, 0, 0);
        }
        l.playSound(null, p.blockPosition(), Sounds.get("art.roots"), SoundSource.PLAYERS, 1.5f, 1);
      }
      case DAWN -> {
        var hit = new HashSet<LivingEntity>();
        var from = p.getEyePosition();
        var end = l.clip(new ClipContext(from, from.add(look.scale(18)), ClipContext.Block.COLLIDER, ClipContext.Fluid.NONE, p));
        double reach = end.getType() == HitResult.Type.MISS ? 18 : end.getLocation().distanceTo(from);
        for (double d = 1; d <= reach; d += .5) {
          var v = from.add(look.scale(d));
          l.sendParticles(ParticleTypes.END_ROD, v.x, v.y, v.z, 1, .02, .02, .02, 0);
          for (var m : l.getEntitiesOfClass(LivingEntity.class, new AABB(v, v).inflate(.6), x -> foe(x, p)))
            if (hit.add(m) && Spellcraft.legacyHit(p, m, 7, DAWN)) {
              m.igniteForSeconds(4);
              buff(m, MobEffects.GLOWING, 160, 0);
            }
        }
        l.playSound(null, p.blockPosition(), Sounds.get("art.holy_beam"), SoundSource.PLAYERS, 1, 1);
      }
      case GUNWARDEN -> {
        var m = ray(p, 32, null);
        var from = p.getEyePosition();
        var to = m == null ? from.add(look.scale(32)) : m.getEyePosition();
        for (double d = 1.2; d < from.distanceTo(to); d += 1.5) {
          var v = from.add(look.scale(d));
          l.sendParticles(ParticleTypes.SMOKE, v.x, v.y, v.z, 1, 0, 0, 0, 0);
        }
        if (m != null) {
          Spellcraft.legacyHit(p, m, 12, GUNWARDEN);
          l.sendParticles(ParticleTypes.CRIT, m.getX(), m.getEyeY(), m.getZ(), 12, .2, .2, .2, .3);
        }
        l.sendParticles(ParticleTypes.FLAME, p.getX() + look.x, p.getEyeY() - .1 + look.y, p.getZ() + look.z, 4, .05, .05, .05, .02);
        p.push(-look.x * .15, 0, -look.z * .15);
        p.hurtMarked = true;
        l.playSound(null, p.blockPosition(), Sounds.get("art.gunshot"), SoundSource.PLAYERS, 1, 1);
      }
      case ARCANUM -> {
        var near = new ArrayList<>(l.getEntitiesOfClass(LivingEntity.class, p.getBoundingBox().inflate(14), x -> foe(x, p) && p.hasLineOfSight(x)));
        near.sort(Comparator.comparingDouble(x -> x.distanceToSqr(p)));
        for (var m : near.subList(0, Math.min(3, near.size()))) {
          var from = p.getEyePosition();
          var to = m.getEyePosition();
          for (int i = 1; i <= 14; i++) {
            var v = from.lerp(to, i / 14.).add(0, Math.sin(i / 14. * Math.PI) * .8, 0);
            l.sendParticles(dust, v.x, v.y, v.z, 1, 0, 0, 0, 0);
          }
          Spellcraft.legacyHit(p, m, 6, ARCANUM);
          l.sendParticles(ParticleTypes.ENCHANT, m.getX(), m.getEyeY(), m.getZ(), 20, .3, .4, .3, .5);
        }
        l.playSound(null, p.blockPosition(), Sounds.get("art.arcane"), SoundSource.PLAYERS, 1, 1);
      }
      case NIGHTBLADE -> {
        var m = ray(p, 12, null);
        if (m == null) {
          // No target in sight: a dash strike forward that cuts whatever stands in the way (never a dead end).
          var flat = new Vec3(look.x, 0, look.z);
          flat = flat.lengthSqr() < 1e-4 ? Vec3.directionFromRotation(0, p.getYRot()) : flat.normalize();
          for (var cut : ahead(p, 6, .7)) Spellcraft.legacyHit(p, cut, 6, NIGHTBLADE);
          for (double d = .5; d <= 6; d += .5) l.sendParticles(ParticleTypes.LARGE_SMOKE, p.getX() + flat.x * d, p.getY() + 1, p.getZ() + flat.z * d, 1, .1, .3, .1, .01);
          p.push(flat.x * 1.8, .12, flat.z * 1.8);
          p.hurtMarked = true;
          data(p).putLong("ambush", now(p) + 60);
          l.playSound(null, p.blockPosition(), Sounds.get("art.shadowstep"), SoundSource.PLAYERS, 1, 1);
          break;
        }
        var back = Vec3.directionFromRotation(0, m.getYRot()).scale(-1.3);
        var spot = m.position().add(back.x, 0, back.z);
        l.sendParticles(ParticleTypes.LARGE_SMOKE, p.getX(), p.getY() + 1, p.getZ(), 20, .3, .5, .3, .02);
        p.teleportTo(spot.x, m.getY(), spot.z);
        p.setYRot(m.getYRot());
        data(p).putLong("ambush", now(p) + 60);
        l.sendParticles(ParticleTypes.LARGE_SMOKE, spot.x, m.getY() + 1, spot.z, 20, .3, .5, .3, .02);
        l.playSound(null, p.blockPosition(), Sounds.get("art.shadowstep"), SoundSource.PLAYERS, 1, 1);
      }
      default -> {}
    }
    l.playSound(null,p.blockPosition(),Sounds.get("signature."+line),SoundSource.PLAYERS,.85f,1);
  }

  /** Spirit wolves fade when their time is up. */
  static void spirits(EntityTickEvent.Post e) {
    if (!(e.getEntity() instanceof Wolf w) || w.tickCount % 20 != 0 || !(w.level() instanceof ServerLevel l)) return;
    long end = w.getPersistentData().getLongOr("noctisSpirit", 0);
    if (end > 0 && l.getGameTime() > end) {
      l.sendParticles(ParticleTypes.SOUL, w.getX(), w.getY() + .5, w.getZ(), 16, .3, .4, .3, .03);
      w.discard();
    }
  }
}
