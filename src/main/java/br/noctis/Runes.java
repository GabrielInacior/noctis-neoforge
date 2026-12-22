package br.noctis;

import static br.noctis.Noctis.*;

import com.mojang.serialization.Codec;
import java.util.*;
import java.util.function.Supplier;
import net.minecraft.ChatFormatting;
import net.minecraft.core.Holder;
import net.minecraft.core.component.DataComponentType;
import net.minecraft.core.component.DataComponents;
import net.minecraft.core.particles.DustParticleOptions;
import net.minecraft.core.registries.Registries;
import net.minecraft.network.chat.Component;
import net.minecraft.network.codec.ByteBufCodecs;
import net.minecraft.resources.Identifier;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.damagesource.DamageTypes;
import net.minecraft.world.effect.MobEffects;
import net.minecraft.world.entity.*;
import net.minecraft.world.entity.ai.attributes.*;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.*;
import net.minecraft.world.item.component.CustomModelData;
import net.minecraft.world.level.block.Blocks;
import net.neoforged.bus.api.IEventBus;
import net.neoforged.neoforge.common.NeoForge;
import net.neoforged.neoforge.event.ItemAttributeModifierEvent;
import net.neoforged.neoforge.event.entity.living.LivingDamageEvent;
import net.neoforged.neoforge.event.entity.living.LivingIncomingDamageEvent;
import net.neoforged.neoforge.event.entity.player.ItemTooltipEvent;
import net.neoforged.neoforge.event.tick.PlayerTickEvent;
import net.neoforged.neoforge.registries.DeferredRegister;

/**
 * Runes and sockets. A socketed stack stores one entry per rune in {@code noctis:runes}: the rune
 * index plus 100 times its quality (0 Plain, 1 Flawless, 2 Radiant, 3 Cracked), so entries below
 * 100 are Plain runes. Attribute runes are applied through the attribute event, combat runes through
 * damage events, and the item model reads custom model data to draw one tinted gem per socket.
 * Thirty-three runes: fifteen of the first set, six new universal ones and twelve clan runes that
 * only work for their own bloodline. Quality scales every number: Cracked x0.5, Plain x1, Flawless
 * x1.5, Radiant x2. Sockets, merging and extraction happen at the Runeforge (see {@link Forge}).
 */
final class Runes {
  /** One rune. pact 0 means anyone; line >= 0 marks a clan rune. a and b feed the %s of the text. */
  record Def(String id, String name, int color, int pact, int line, String text, double a, double b) {}

  static Def d(String id, String name, int color, String text, double a, double b) {
    return new Def(id, name, color, 0, -1, text, a, b);
  }

  static Def pact(String id, String name, int color, int pact, String text, double a, double b) {
    return new Def(id, name, color, pact, -1, text, a, b);
  }

  static Def clan(String id, String name, int color, int line, String text, double a, double b) {
    return new Def(id, name, color, Bloodline.pact(line), line, text, a, b);
  }

  static final Def[] ALL = {
    d("vitae", T.n("Vitae"), 0xe0354f, T.n("+%s Max Health"), 2, 0),
    d("fang", T.n("Fang"), 0xd9d2c0, T.n("+%s Attack Damage"), 1, 0),
    d("aegis", T.n("Aegis"), 0x8fa3b8, T.n("+%s Armor"), 1.5, 0),
    d("gale", T.n("Gale"), 0x9fe8c8, T.n("+%s%% Speed"), 3, 0),
    d("leech", T.n("Leech"), 0xa01a5c, T.n("Weapon: heal %s%% of damage dealt. Armor: +%s HP per kill"), 8, 1),
    d("ember", T.n("Ember"), 0xff8a1e, T.n("Weapon: ignite for %ss. Armor: burn attackers for %ss"), 3, 2),
    d("rime", T.n("Rime"), 0x7fd4ff, T.n("Weapon: slow for %ss. Armor: chill attackers for %ss"), 2, 2),
    d("thorn", T.n("Thorn"), 0x4fae4a, T.n("Weapon: wither for %ss. Armor: reflect %s%% damage"), 3, 15),
    d("umbra", T.n("Umbra"), 0x8f58e8, T.n("+%s energy capacity"), 8, 0),
    d("haste", T.n("Haste"), 0xffd84a, T.n("+%s%% Attack Speed"), 6, 0),
    d("ward", T.n("Ward"), 0x5a78c8, T.n("+%s Armor Toughness, +%s%% Knockback Resistance"), 1, 5),
    d("fortune", T.n("Fortune"), 0x58e0a0, T.n("+%s Luck, more Blood Vials from kills"), 1, 0),
    pact("sanguis", T.n("Sanguis"), 0xff2c50, 1, T.n("Vampire only: +%s Blood per melee kill, +%s HP per hit"), 5, 1),
    pact("lupus", T.n("Lupus"), 0x9adfff, 2, T.n("Werewolf only: +%s damage in darkness"), 2, 0),
    pact("sol", T.n("Sol"), 0xffe27a, 3, T.n("Hunter only: +%s%% damage to monsters, sets them alight"), 25, 0),
    d("venom", T.n("Venom"), 0x9bd13a, T.n("Weapon: poison for %ss. Armor: %s%% less poison and wither damage"), 3, 30),
    d("stag", T.n("Stag"), 0xc68a4a, T.n("+%s%% Jump Strength, +%s Step Height"), 6, .2),
    d("tide", T.n("Tide"), 0x3a8fd0, T.n("Swim %s%% faster, +%s Breath"), 15, 1),
    d("feather", T.n("Feather"), 0xe8e4d8, T.n("+%s Safe Fall, %s%% less fall damage"), 1.5, 10),
    d("gloam", T.n("Gloam"), 0x6f5fb0, T.n("Weapon: +%s%% damage at night. Armor: night vision after dark"), 4, 0),
    d("brand", T.n("Brand"), 0xff5a3a, T.n("Weapon: marks foes for %ss and they take %s%% more damage from you"), 4, 5),
    clan("claret", T.n("Claret"), 0xc0182f, 0, T.n("House Vesper: hits heal %s%% of the damage; kills restore %s Blood"), 3, 3),
    clan("miasma", T.n("Miasma"), 0x6f9a3a, 1, T.n("Strigoi Brood: hits wither for %ss; %s%% less damage taken at night"), 2, 5),
    clan("hex", T.n("Hex"), 0x8a3ff0, 2, T.n("Lilin Coven: arts cost %s%% less; +%s Blood capacity"), 4, 6),
    clan("barrow", T.n("Barrow"), 0xa8321e, 3, T.n("Draugr Host: +%s Armor, +%s%% Knockback Resistance"), 1, 4),
    clan("hoarfrost", T.n("Hoarfrost"), 0x5fc6ff, 4, T.n("Frostfang: hits slow for %ss; +%s%% damage below half health"), 2, 8),
    clan("lunar", T.n("Lunar"), 0xb9c8ff, 5, T.n("Moonhowl Pack: +%s%% Speed and +%s%% Attack Speed at night"), 4, 3),
    clan("frenzy", T.n("Frenzy"), 0xd0561c, 6, T.n("Bloodmaw Ravagers: kills heal %s HP; +%s damage below half health"), 1, 1),
    clan("briar", T.n("Briar"), 0x4f9a2e, 7, T.n("Thornhide Circle: heal %s HP every 5s on grass or moss; hits slow for %ss"), 1, 2),
    clan("aurora", T.n("Aurora"), 0xf5c542, 8, T.n("Dawn Order: +%s damage to undead; +%s%% damage by day"), 1.5, 5),
    clan("powder", T.n("Powder"), 0xc98a3a, 9, T.n("Gunwardens: +%s%% projectile damage; reloads %s%% faster"), 6, 4),
    clan("sigil", T.n("Sigil"), 0x22c3b5, 10, T.n("Arcanum: arts cost %s%% less; +%s%% energy gain"), 3, 4),
    clan("shade", T.n("Shade"), 0x6a5cff, 11, T.n("Nightblades: +%s%% backstab damage; %s%% chance to slip a blow"), 10, 2),
  };

  static final String[] IDS = new String[ALL.length];
  static final String[] NAMES = new String[ALL.length];
  static final int[] COLOR = new int[ALL.length];

  static {
    for (int i = 0; i < ALL.length; i++) {
      IDS[i] = ALL[i].id;
      NAMES[i] = ALL[i].name;
      COLOR[i] = ALL[i].color;
    }
  }

  static final int VITAE = 0, FANG = 1, AEGIS = 2, GALE = 3, LEECH = 4, EMBER = 5, RIME = 6, THORN = 7, UMBRA = 8, HASTE = 9, WARD = 10,
      FORTUNE = 11, SANGUIS = 12, LUPUS = 13, SOL = 14, VENOM = 15, STAG = 16, TIDE = 17, FEATHER = 18, GLOAM = 19, BRAND = 20, CLARET = 21,
      MIASMA = 22, HEX = 23, BARROW = 24, HOARFROST = 25, LUNAR = 26, FRENZY = 27, BRIAR = 28, AURORA = 29, POWDER = 30, SIGIL = 31, SHADE = 32;

  // ------------------------------------------------------------------ quality
  static final int PLAIN = 0, FLAWLESS = 1, RADIANT = 2, CRACKED = 3;
  static final String[] QNAME = {T.n("Plain"), T.n("Flawless"), T.n("Radiant"), T.n("Cracked")};
  static final String[] QKEY = {"plain", "flawless", "radiant", "cracked"};
  static final double[] QSCALE = {1, 1.5, 2, .5};
  /** Cracked, Plain, Flawless, Radiant in the order a player reads them. */
  static final int[] QRANK = {1, 2, 3, 0};

  static int idOf(int entry) {
    return entry % 100;
  }

  static int qualityOf(int entry) {
    return entry / 100;
  }

  static int entry(int rune, int quality) {
    return rune + 100 * quality;
  }

  static double scale(int entry) {
    return QSCALE[Math.min(3, qualityOf(entry))];
  }

  static String fmt(double v) {
    return Math.abs(v - Math.round(v)) < .005 ? String.valueOf(Math.round(v)) : String.format(Locale.ROOT, "%.1f", v);
  }

  // ------------------------------------------------------------------ components
  static final DeferredRegister.DataComponents COMPONENTS =
      DeferredRegister.createDataComponents(Registries.DATA_COMPONENT_TYPE, "noctis");
  static final Supplier<DataComponentType<List<Integer>>> RUNES =
      COMPONENTS.registerComponentType(
          "runes",
          b ->
              b.persistent(Codec.INT.listOf())
                  .networkSynchronized(ByteBufCodecs.VAR_INT.apply(ByteBufCodecs.list())));
  /** Quality of a loose rune. Missing means Plain. */
  static final Supplier<DataComponentType<Integer>> QUALITY =
      COMPONENTS.registerComponentType("rune_quality", b -> b.persistent(Codec.INT).networkSynchronized(ByteBufCodecs.VAR_INT));
  /** Socket count by item id, filled by Foundry and Bloodline while they register gear. */
  static final Map<String, Integer> SOCKETS = new HashMap<>();

  static class RuneItem extends Item {
    final int rune;

    RuneItem(Properties p, int rune) {
      super(p);
      this.rune = rune;
    }

    @Override
    public Component getName(ItemStack stack) {
      return fullName(entry(rune, quality(stack)));
    }
  }

  static void init(IEventBus bus) {
    COMPONENTS.register(bus);
    Foundry.items.put("blank_rune", ITEMS.registerSimpleItem("blank_rune", p -> p));
    for (int i = 0; i < IDS.length; i++) {
      int rune = i;
      Foundry.items.put("rune_" + IDS[i], ITEMS.registerItem("rune_" + IDS[i], p -> new RuneItem(p.stacksTo(16), rune)));
    }
    var events = NeoForge.EVENT_BUS;
    events.addListener(Runes::attributes);
    events.addListener(Runes::strike);
    events.addListener(Runes::struck);
    events.addListener(Runes::incoming);
    events.addListener(net.neoforged.neoforge.event.tick.PlayerTickEvent.Post.class, Perf.w("Runes.tick", Runes::tick));
    events.addListener(Runes::tooltip);
  }

  static String key(ItemStack stack) {
    return stack.getItem().builtInRegistryHolder().key().identifier().getPath();
  }

  static int sockets(ItemStack stack) {
    return stack.isEmpty() ? 0 : SOCKETS.getOrDefault(key(stack), 0) + Temper.sockets(stack);
  }

  static List<Integer> runes(ItemStack stack) {
    var list = stack.isEmpty() ? null : stack.get(RUNES.get());
    return list == null ? List.of() : list;
  }

  /** The rune index of a loose rune stack, or -1. */
  static int rune(ItemStack stack) {
    String id = stack.isEmpty() ? "" : key(stack);
    if (!id.startsWith("rune_")) return -1;
    return Arrays.asList(IDS).indexOf(id.substring(5));
  }

  static int quality(ItemStack stack) {
    var q = stack.isEmpty() ? null : stack.get(QUALITY.get());
    return q == null ? PLAIN : Math.clamp(q, 0, 3);
  }

  /** A loose rune of the given quality. */
  static ItemStack stack(int rune, int quality) {
    var s = new ItemStack(Foundry.item("rune_" + IDS[rune]));
    if (quality != PLAIN) {
      s.set(QUALITY.get(), quality);
      s.set(DataComponents.CUSTOM_MODEL_DATA, new CustomModelData(List.of(), List.of(), List.of(QKEY[quality]), List.of()));
    }
    return s;
  }

  static net.minecraft.network.chat.MutableComponent fullName(int entry) {
    var name = T.tr(NAMES[idOf(entry)]);
    int q = qualityOf(entry);
    var c = q == PLAIN ? T.tr("Rune of %s", name) : T.tr("%s Rune of %s", T.tr(QNAME[q]), name);
    return c.withColor(COLOR[idOf(entry)]);
  }

  /** The effect of one entry at its quality, in words. */
  static net.minecraft.network.chat.MutableComponent effect(int entry) {
    var def = ALL[idOf(entry)];
    double s = scale(entry);
    return T.tr(def.text, fmt(def.a * s), fmt(def.b * s));
  }

  static int tint(int entry) {
    int c = COLOR[idOf(entry)];
    int r = c >> 16 & 255, g = c >> 8 & 255, b = c & 255;
    switch (qualityOf(entry)) {
      case FLAWLESS -> {
        r += (255 - r) / 4;
        g += (255 - g) / 4;
        b += (255 - b) / 4;
      }
      case RADIANT -> {
        r += (255 - r) / 2;
        g += (240 - g) / 2;
        b += (200 - b) / 2;
      }
      case CRACKED -> {
        r = r * 6 / 10;
        g = g * 6 / 10;
        b = b * 6 / 10;
      }
      default -> {}
    }
    return 0xff000000 | r << 16 | g << 8 | b;
  }

  static void set(ItemStack stack, List<Integer> list) {
    if (list.isEmpty()) {
      stack.remove(RUNES.get());
      stack.remove(DataComponents.CUSTOM_MODEL_DATA);
      stack.remove(DataComponents.ENCHANTMENT_GLINT_OVERRIDE);
      return;
    }
    stack.set(RUNES.get(), List.copyOf(list));
    var flags = new ArrayList<Boolean>();
    var colors = new ArrayList<Integer>();
    boolean radiant = false;
    for (int r : list) {
      flags.add(true);
      colors.add(tint(r));
      radiant |= qualityOf(r) == RADIANT;
    }
    stack.set(DataComponents.CUSTOM_MODEL_DATA, new CustomModelData(List.of(), flags, List.of(), colors));
    if (radiant) stack.set(DataComponents.ENCHANTMENT_GLINT_OVERRIDE, true);
    else stack.remove(DataComponents.ENCHANTMENT_GLINT_OVERRIDE);
  }

  // ------------------------------------------------------------------ strength over gear
  static final EquipmentSlot[] GEAR = {EquipmentSlot.MAINHAND, EquipmentSlot.HEAD, EquipmentSlot.CHEST, EquipmentSlot.LEGS, EquipmentSlot.FEET};

  /** A clan or pact rune only answers its own soul; the rest answer anyone. */
  static boolean answers(LivingEntity e, int rune) {
    var def = ALL[rune];
    if (def.line >= 0) return e instanceof Player p && Bloodline.is(p, def.line);
    if (def.pact > 0) return e instanceof Player p && get(p, "path") == def.pact;
    return true;
  }

  /** Counts one rune across the main hand and worn armor of an entity, whatever its quality. */
  static int count(LivingEntity e, int rune) {
    int n = 0;
    for (var slot : GEAR) for (int r : runes(e.getItemBySlot(slot))) if (idOf(r) == rune) n++;
    return n;
  }

  /** Quality-scaled strength of one rune over the hand and/or armor. */
  static double power(LivingEntity e, int rune, boolean hand, boolean armor) {
    if (!answers(e, rune)) return 0;
    double n = 0;
    for (var slot : GEAR) {
      if (slot == EquipmentSlot.MAINHAND ? !hand : !armor) continue;
      for (int r : runes(e.getItemBySlot(slot))) if (idOf(r) == rune) n += scale(r);
    }
    return n;
  }

  static double power(LivingEntity e, int rune) {
    return power(e, rune, true, true);
  }

  static double held(LivingEntity e, int rune) {
    return power(e, rune, true, false);
  }

  static double worn(LivingEntity e, int rune) {
    return power(e, rune, false, true);
  }

  static double a(int rune) {
    return ALL[rune].a;
  }

  static double b(int rune) {
    return ALL[rune].b;
  }

  // ------------------------------------------------------------------ attributes
  static void attributes(ItemAttributeModifierEvent e) {
    var stack = e.getItemStack();
    var list = runes(stack);
    if (list.isEmpty()) return;
    var equip = stack.get(DataComponents.EQUIPPABLE);
    var slot = equip == null ? EquipmentSlot.MAINHAND : equip.slot();
    var group = EquipmentSlotGroup.bySlot(slot);
    for (int i = 0; i < list.size(); i++) {
      int entry = list.get(i), r = idOf(entry);
      double s = scale(entry), a = a(r) * s, b = b(r) * s;
      String id = "rune_" + slot.getName() + "_" + i;
      switch (r) {
        case VITAE -> add(e, Attributes.MAX_HEALTH, id, a, group);
        case FANG -> add(e, Attributes.ATTACK_DAMAGE, id, a, group);
        case AEGIS -> add(e, Attributes.ARMOR, id, a, group);
        case GALE -> mult(e, Attributes.MOVEMENT_SPEED, id, a / 100, group);
        case HASTE -> mult(e, Attributes.ATTACK_SPEED, id, a / 100, group);
        case WARD -> {
          add(e, Attributes.ARMOR_TOUGHNESS, id, a, group);
          add(e, Attributes.KNOCKBACK_RESISTANCE, id + "k", b / 100, group);
        }
        case FORTUNE -> add(e, Attributes.LUCK, id, a, group);
        case STAG -> {
          mult(e, Attributes.JUMP_STRENGTH, id, a / 100, group);
          add(e, Attributes.STEP_HEIGHT, id + "k", b, group);
        }
        case TIDE -> {
          add(e, Attributes.WATER_MOVEMENT_EFFICIENCY, id, a / 100, group);
          add(e, Attributes.OXYGEN_BONUS, id + "k", b, group);
        }
        case FEATHER -> {
          add(e, Attributes.SAFE_FALL_DISTANCE, id, a, group);
          mult(e, Attributes.FALL_DAMAGE_MULTIPLIER, id + "k", -b / 100, group);
        }
        default -> {}
      }
    }
  }

  static void add(ItemAttributeModifierEvent e, Holder<Attribute> attribute, String id, double value, EquipmentSlotGroup group) {
    e.addModifier(attribute, new AttributeModifier(Identifier.fromNamespaceAndPath("noctis", id), value, AttributeModifier.Operation.ADD_VALUE), group);
  }

  static void mult(ItemAttributeModifierEvent e, Holder<Attribute> attribute, String id, double value, EquipmentSlotGroup group) {
    e.addModifier(attribute, new AttributeModifier(Identifier.fromNamespaceAndPath("noctis", id), value, AttributeModifier.Operation.ADD_MULTIPLIED_BASE), group);
  }

  // ------------------------------------------------------------------ combat
  static boolean projectile(net.minecraft.world.damagesource.DamageSource src) {
    return src.is(net.minecraft.tags.DamageTypeTags.IS_PROJECTILE);
  }

  /** Weapon runes of the attacker and clan runes that scale outgoing damage. */
  static void strike(LivingIncomingDamageEvent e) {
    if (e.getSource().getEntity() instanceof LivingEntity attacker && !attacker.level().isClientSide()) {
      var target = e.getEntity();
      var src = e.getSource();
      boolean direct = src.getDirectEntity() == attacker;
      int path = attacker instanceof ServerPlayer p ? get(p, "path") : 0;
      boolean night = !attacker.level().isBrightOutside();
      boolean wounded = attacker.getHealth() < attacker.getMaxHealth() / 2;
      float amount = e.getAmount();
      if (direct && !projectile(src)) {
        double ember = held(attacker, EMBER), rime = held(attacker, RIME), thorn = held(attacker, THORN), venom = held(attacker, VENOM), brand = held(attacker, BRAND);
        if (ember > 0) target.igniteForSeconds((float) (a(EMBER) * ember));
        if (rime > 0) buff(target, MobEffects.SLOWNESS, (int) (a(RIME) * rime * 20), 1);
        if (thorn > 0) buff(target, MobEffects.WITHER, (int) (a(THORN) * thorn * 20), 0);
        if (venom > 0) buff(target, MobEffects.POISON, (int) (a(VENOM) * venom * 20), 0);
        if (brand > 0) buff(target, MobEffects.GLOWING, (int) (a(BRAND) * brand * 20), 0);
        double miasma = held(attacker, MIASMA), frost = held(attacker, HOARFROST), briar = held(attacker, BRIAR);
        if (miasma > 0) buff(target, MobEffects.WITHER, (int) (a(MIASMA) * miasma * 20), 0);
        if (frost > 0) buff(target, MobEffects.SLOWNESS, (int) (a(HOARFROST) * frost * 20), 0);
        if (briar > 0) buff(target, MobEffects.SLOWNESS, (int) (b(BRIAR) * briar * 20), 0);
      }
      if (direct && held(attacker, BRAND) > 0 && target.hasEffect(MobEffects.GLOWING)) amount *= 1 + (float) (b(BRAND) * held(attacker, BRAND) / 100);
      double gloam = held(attacker, GLOAM);
      if (gloam > 0 && night) amount *= 1 + (float) (a(GLOAM) * gloam / 100);
      double lupus = power(attacker, LUPUS);
      if (lupus > 0 && night) amount += (float) (a(LUPUS) * lupus);
      double sol = power(attacker, SOL);
      if (sol > 0 && target instanceof net.minecraft.world.entity.monster.Monster) {
        amount *= 1 + (float) (a(SOL) * sol / 100);
        target.igniteForSeconds(2);
      }
      if (path == 1 && attacker instanceof ServerPlayer p) {
        double s = power(attacker, SANGUIS);
        if (s > 0) p.heal((float) (b(SANGUIS) * s));
      }
      double frostB = held(attacker, HOARFROST);
      if (frostB > 0 && wounded) amount *= 1 + (float) (b(HOARFROST) * frostB / 100);
      double frenzy = held(attacker, FRENZY);
      if (frenzy > 0 && wounded) amount += (float) (b(FRENZY) * frenzy);
      double aurora = power(attacker, AURORA);
      if (aurora > 0) {
        if (target.is(net.minecraft.tags.EntityTypeTags.UNDEAD)) amount += (float) (a(AURORA) * aurora);
        if (!night) amount *= 1 + (float) (b(AURORA) * aurora / 100);
      }
      double powder = power(attacker, POWDER);
      if (powder > 0 && projectile(src)) amount *= 1 + (float) (a(POWDER) * powder / 100);
      double shade = power(attacker, SHADE);
      if (shade > 0 && Enchants.behind(attacker, target)) amount *= 1 + (float) (a(SHADE) * shade / 100);
      e.setAmount(amount);
    }
  }

  /** The victim's armor: night guards, poison skins and the Shade rune's dodge. */
  static void incoming(LivingIncomingDamageEvent e) {
    var victim = e.getEntity();
    if (victim.level().isClientSide()) return;
    float amount = e.getAmount();
    var src = e.getSource();
    double venom = worn(victim, VENOM);
    if (venom > 0 && (src.is(DamageTypes.MAGIC) || src.is(DamageTypes.WITHER) || src.is(DamageTypes.INDIRECT_MAGIC)))
      amount *= 1 - (float) Math.min(.8, b(VENOM) * venom / 100);
    double miasma = power(victim, MIASMA);
    if (miasma > 0 && !victim.level().isBrightOutside()) amount *= 1 - (float) Math.min(.5, b(MIASMA) * miasma / 100);
    double shade = power(victim, SHADE);
    if (shade > 0 && src.getEntity() != null && victim.getRandom().nextFloat() < b(SHADE) * shade / 100) {
      e.setCanceled(true);
      return;
    }
    e.setAmount(amount);
  }

  /** Lifesteal for the attacker and reactive armor runes for the victim. */
  static void struck(LivingDamageEvent.Post e) {
    var victim = e.getEntity();
    if (victim.level().isClientSide() || e.getHealthDamage() <= 0) return;
    if (e.getSource().getDirectEntity() instanceof LivingEntity attacker && attacker != victim) {
      double leech = held(attacker, LEECH), claret = held(attacker, CLARET);
      if (leech > 0) attacker.heal((float) (e.getHealthDamage() * a(LEECH) / 100 * leech));
      if (claret > 0) attacker.heal((float) (e.getHealthDamage() * a(CLARET) / 100 * claret));
      double ember = worn(victim, EMBER), rime = worn(victim, RIME), thorn = worn(victim, THORN);
      if (ember > 0) attacker.igniteForSeconds((float) (b(EMBER) * ember));
      if (rime > 0) buff(attacker, MobEffects.SLOWNESS, (int) (b(RIME) * rime * 20), 0);
      if (thorn > 0 && victim.level() instanceof ServerLevel l)
        attacker.hurtServer(l, victim.damageSources().thorns(victim), Math.max(1, (float) (e.getHealthDamage() * b(THORN) / 100 * thorn)));
    }
  }

  /** Called by Noctis when a bound player kills a monster. */
  static void kill(ServerPlayer p) {
    double leech = worn(p, LEECH);
    if (leech > 0) p.heal((float) (b(LEECH) * leech));
    double frenzy = power(p, FRENZY);
    if (frenzy > 0) p.heal((float) (a(FRENZY) * frenzy));
    if (get(p, "path") == 1) {
      gain(p, (int) Math.round(a(SANGUIS) * power(p, SANGUIS)));
      gain(p, (int) Math.round(b(CLARET) * power(p, CLARET)));
    }
    if (p.getRandom().nextFloat() < .05 * power(p, FORTUNE)) Foundry.reward(p, Foundry.item("blood_vial"));
  }

  /** Arts cost this much less for the rune-wearer (Hex, Sigil). */
  static float artCost(ServerPlayer p) {
    return 1 - (float) Math.min(.4, (a(HEX) * power(p, HEX) + a(SIGIL) * power(p, SIGIL)) / 100);
  }

  static float energyGain(ServerPlayer p) {
    return 1 + (float) (b(SIGIL) * power(p, SIGIL) / 100);
  }

  static int capacity(ServerPlayer p) {
    return (int) Math.round(b(HEX) * power(p, HEX) + 8 * (power(p, UMBRA) - count(p, UMBRA)));
  }

  /** Gun cooldown multiplier from the Powder rune. */
  static double reload(ServerPlayer p) {
    return 1 - Math.min(.4, b(POWDER) * power(p, POWDER) / 100);
  }

  // ------------------------------------------------------------------ worn: transient bonuses and glow
  static void tick(PlayerTickEvent.Post e) {
    if (!(e.getEntity() instanceof ServerPlayer p) || p.tickCount % 20 != 7) return;
    boolean night = !p.level().isBrightOutside();
    double barrow = power(p, BARROW), lunar = power(p, LUNAR);
    Bloodline.modifier(p, Attributes.ARMOR, "rune_barrow_armor", a(BARROW) * barrow, AttributeModifier.Operation.ADD_VALUE);
    Bloodline.modifier(p, Attributes.KNOCKBACK_RESISTANCE, "rune_barrow_kb", b(BARROW) * barrow / 100, AttributeModifier.Operation.ADD_VALUE);
    Bloodline.modifier(p, Attributes.MOVEMENT_SPEED, "rune_lunar_speed", night ? a(LUNAR) * lunar / 100 : 0, AttributeModifier.Operation.ADD_MULTIPLIED_BASE);
    Bloodline.modifier(p, Attributes.ATTACK_SPEED, "rune_lunar_swing", night ? b(LUNAR) * lunar / 100 : 0, AttributeModifier.Operation.ADD_MULTIPLIED_BASE);
    if (night && worn(p, GLOAM) > 0) buff(p, MobEffects.NIGHT_VISION, 260, 0);
    double briar = power(p, BRIAR);
    if (briar > 0 && p.tickCount % 100 == 7) {
      var floor = p.level().getBlockState(p.blockPosition().below());
      if (floor.is(Blocks.GRASS_BLOCK) || floor.is(Blocks.MOSS_BLOCK) || floor.is(Blocks.PODZOL)) p.heal((float) (a(BRIAR) * briar));
    }
    // A soft ring of motes for Flawless and Radiant runes on what is worn or held.
    if (p.tickCount % 40 == 7 && p.level() instanceof ServerLevel l)
      for (var slot : GEAR)
        for (int r : runes(p.getItemBySlot(slot)))
          if (qualityOf(r) == FLAWLESS || qualityOf(r) == RADIANT) {
            double ang = p.getRandom().nextDouble() * Math.PI * 2, rad = .5;
            l.sendParticles(new DustParticleOptions(tint(r) & 0xffffff, qualityOf(r) == RADIANT ? 1.1f : .8f), p.getX() + Math.cos(ang) * rad, p.getY() + .4 + p.getRandom().nextDouble() * 1.3,
                p.getZ() + Math.sin(ang) * rad, 1, 0, .02, 0, 0);
          }
  }

  // ------------------------------------------------------------------ tooltips
  static void tooltip(ItemTooltipEvent e) {
    var stack = e.getItemStack();
    var tip = e.getToolTip();
    int rune = rune(stack);
    if (rune >= 0) {
      int entry = entry(rune, quality(stack));
      var def = ALL[rune];
      tip.add(effect(entry).withColor(COLOR[rune]));
      tip.add(T.tr("%s • x%s strength", T.tr(QNAME[quality(stack)]), fmt(QSCALE[quality(stack)])).withColor(tint(entry) & 0xffffff));
      if (def.line >= 0) tip.add(T.tr("Only for %s", Bloodline.LINES[def.line].title()).withStyle(ChatFormatting.GOLD));
      else if (def.pact > 0) tip.add(T.tr("Only for the %s pact", T.tr(Exclusive.NAMES[def.pact])).withStyle(ChatFormatting.GOLD));
      tip.add(T.tr("Set at a Runeforge. Three of a kind merge into the next quality.").withStyle(ChatFormatting.DARK_GRAY));
      return;
    }
    int max = sockets(stack);
    if (max == 0) return;
    var list = runes(stack);
    for (int i = 0; i < max; i++) {
      if (i < list.size()) {
        int r = list.get(i);
        tip.add(Component.literal("◆ ").withColor(tint(r) & 0xffffff).append(fullName(r))
            .append(Component.literal("  ")).append(effect(r).withStyle(ChatFormatting.GRAY)));
      } else tip.add(T.tr("◇ Empty socket").withStyle(ChatFormatting.DARK_GRAY));
    }
  }

  static Player owner(LivingEntity e) {
    return e instanceof Player p ? p : null;
  }
}
