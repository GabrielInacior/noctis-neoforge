package br.noctis;

import static br.noctis.Noctis.*;

import java.util.*;
import java.util.function.Supplier;
import net.minecraft.ChatFormatting;
import net.minecraft.commands.Commands;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.core.registries.Registries;
import net.minecraft.network.chat.Component;
import net.minecraft.network.codec.ByteBufCodecs;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.world.Container;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.InteractionResult;
import net.minecraft.world.SimpleContainer;
import net.minecraft.world.SimpleMenuProvider;
import net.minecraft.world.effect.MobEffects;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.ai.attributes.AttributeModifier;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.entity.monster.Monster;
import net.minecraft.world.entity.player.Inventory;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.inventory.AbstractContainerMenu;
import net.minecraft.world.inventory.MenuType;
import net.minecraft.world.inventory.Slot;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Rarity;
import net.minecraft.world.level.Level;
import net.neoforged.bus.api.IEventBus;
import net.neoforged.neoforge.attachment.AttachmentType;
import net.neoforged.neoforge.common.NeoForge;
import net.neoforged.neoforge.common.extensions.IMenuTypeExtension;
import net.neoforged.neoforge.event.RegisterCommandsEvent;
import net.neoforged.neoforge.event.entity.living.LivingDamageEvent;
import net.neoforged.neoforge.event.entity.living.LivingIncomingDamageEvent;
import net.neoforged.neoforge.event.entity.player.ItemTooltipEvent;
import net.neoforged.neoforge.event.entity.player.PlayerEvent;
import net.neoforged.neoforge.event.tick.PlayerTickEvent;
import net.neoforged.neoforge.registries.DeferredRegister;
import net.neoforged.neoforge.registries.NeoForgeRegistries;

/**
 * Accessories. Nine slots on the soul, not in the pack: two amulets, two rings, two charms, a
 * belt, a cloak pin and a relic. A piece goes in through the Accessories screen (key Y, or
 * {@code /noctis accessories}) or by using it, comes out again whole, and asks for a Blood Level.
 * The twelve amulets of the first pass keep their code in {@link Trinkets}; the twenty-seven pieces
 * here are table-driven: each carries stats, and sets of the same family add bonuses at two and
 * four pieces. A synced attachment tells other clients what to draw on the body.
 *
 * <p>Evidence on a Curios-style API: no stable Curios or Accessories build for NeoForge 26.1 was
 * found (checked Modrinth and CurseForge listings, July 2026 versions stop at 1.21.x), so this is an
 * own system. {@link #WORN} and the slot categories use plain item ids; tagged item groups
 * (data/noctis/tags/item/accessory) let a bridge add the Curios slot types later.
 */
final class Accessories {
  static final int AMULET = 0, RING = 1, CHARM = 2, BELT = 3, PIN = 4, RELIC = 5;
  static final String[] CAT_ID = {"amulet", "ring", "charm", "belt", "pin", "relic"};
  static final String[] CAT_NAME = {T.n("Amulet"), T.n("Ring"), T.n("Charm"), T.n("Belt"), T.n("Cloak Pin"), T.n("Relic")};
  /** Category of each of the nine slots. */
  static final int[] SLOT_CAT = {AMULET, AMULET, RING, RING, CHARM, CHARM, BELT, PIN, RELIC};

  /** An accessory. pact 0 means any bound soul; stats feed {@link #stat}. */
  record Piece(String id, String name, int cat, int level, int pact, int color, String info, Map<String, Double> stats, String set) {}

  static Map<String, Double> s(Object... kv) {
    var m = new LinkedHashMap<String, Double>();
    for (int i = 0; i < kv.length; i += 2) m.put((String) kv[i], ((Number) kv[i + 1]).doubleValue());
    return m;
  }

  /** The sets: members, display name, and the bonus at two and four pieces. */
  record Family(String id, String name, List<String> members, Map<String, Double> two, String twoText, Map<String, Double> four, String fourText) {}

  static final List<Piece> NEW = new ArrayList<>();
  static final List<Family> SETS = new ArrayList<>();
  static final Map<String, Piece> BY_ID = new LinkedHashMap<>();

  static void p(String id, String name, int cat, int level, int pact, int color, String set, String info, Map<String, Double> stats) {
    NEW.add(new Piece(id, name, cat, level, pact, color, info, stats, set));
  }

  static {
    // Vampire: Sanguine Regalia.
    p("sanguine_signet", T.n("Sanguine Signet"), RING, 8, 1, 0xc0182f, "sanguine", T.n("+3% lifesteal, +1 armor."), s("lifesteal", .03, "armor", 1, "hitEnergy", .4));
    p("crimson_cincture", T.n("Crimson Cincture"), BELT, 18, 1, 0x931c36, "sanguine", T.n("+2 hearts, +10% knockback resistance."), s("maxhp", 4, "kbres", .1, "regen", GearEnergy.pm(3)));
    p("bloodrose_clasp", T.n("Bloodrose Clasp"), PIN, 18, 1, 0xdc4a6c, "sanguine", T.n("+10% energy gain; Exposure rises 15% slower."), s("gain", .1, "exposure", .15, "hurtEnergy", .5));
    p("vein_charm", T.n("Vein Charm"), CHARM, 28, 1, 0xee6068, "sanguine", T.n("Kills restore 4 energy; +10 energy capacity."), s("killEnergy", 4, "cap", 10, "regen", GearEnergy.pm(2.5)));
    // Werewolf: Wildwood Fetters.
    p("howlers_band", T.n("Howler's Band"), RING, 8, 2, 0x4c96cc, "wildwood", T.n("+4% attack speed, +3% speed."), s("atkSpeed", .04, "speed", .03, "hitEnergy", .3));
    p("pelt_girdle", T.n("Pelt Girdle"), BELT, 18, 2, 0x8d6831, "wildwood", T.n("+2 armor, +15% knockback resistance."), s("armor", 2, "kbres", .15, "hurtEnergy", .6));
    p("moon_tooth_brooch", T.n("Moon-Tooth Brooch"), PIN, 18, 2, 0xe0f9ff, "wildwood", T.n("+8% damage and +5% speed at night."), s("nightDmg", .08, "nightSpeed", .05, "nightRegen", GearEnergy.pm(4)));
    p("packmate_charm", T.n("Packmate Charm"), CHARM, 28, 2, 0x88d0ee, "wildwood", T.n("Kills grant Speed for 3s; +1 heart."), s("killSpeed", 3, "maxhp", 2, "killEnergy", 3));
    // Hunter: Dawnwarden Kit.
    p("silver_seal_ring", T.n("Silver Seal Ring"), RING, 8, 3, 0xc2ccda, "warden", T.n("+8% damage to vampires and werewolves, +0.5 damage."), s("silver", .08, "dmg", .5, "hitEnergy", .3));
    p("bandolier_belt", T.n("Bandolier Belt"), BELT, 18, 3, 0xa05f3c, "warden", T.n("+8% projectile damage; arts cost 4% less."), s("ranged", .08, "artCost", .04, "hitEnergy", .25));
    p("sunburst_pin", T.n("Sunburst Pin"), PIN, 18, 3, 0xf9c84c, "warden", T.n("Take 8% less from the undead; fire resistance."), s("undeadDR", .08, "fireRes", 1, "dayRegen", GearEnergy.pm(4)));
    p("hunters_token", T.n("Hunter's Token"), CHARM, 28, 3, 0xe08d25, "warden", T.n("+1 luck; kills may drop a Blood Vial."), s("luck", 1, "vial", .06, "killEnergy", 3));
    // Overworld and Nether, any soul.
    p("garlic_charm", T.n("Garlic Charm"), CHARM, 8, 0, 0xf0ead0, "", T.n("Take 10% less from vampires; they burn when they strike you."), s("vampDR", .1, "garlicThorn", 1));
    p("wolfsbane_sachet", T.n("Wolfsbane Sachet"), CHARM, 8, 0, 0x6a8aff, "", T.n("Take 10% less from werewolves; your blows slow them."), s("wolfDR", .1, "slowS", 2));
    p("vermilion_band", T.n("Vermilion Band"), RING, 28, 0, 0xdc4a6c, "", T.n("+1 damage, fire resistance."), s("dmg", 1, "fireRes", 1, "regen", GearEnergy.pm(3.5)));
    p("blaze_sash", T.n("Blaze Sash"), BELT, 28, 0, 0xe08d25, "", T.n("+1 armor, your blows ignite, fire resistance."), s("armor", 1, "igniteS", 2, "fireRes", 1, "hurtEnergy", .5));
    p("wither_rose_pin", T.n("Wither Rose Pin"), PIN, 28, 0, 0x38294f, "", T.n("Take 10% less from the undead; your blows wither."), s("undeadDR", .1, "witherS", 2, "killEnergy", 2));
    p("cinder_charm", T.n("Cinder Charm"), CHARM, 40, 0, 0xff8a1e, "", T.n("Kills heal 2 HP; fire resistance."), s("killHeal", 2, "fireRes", 1, "regen", GearEnergy.pm(5)));
    p("eclipse_reliquary", T.n("Eclipse Reliquary"), RELIC, 50, 0, 0x8f58e8, "", T.n("Arts cost 10% less; +20 energy capacity, +10% energy gain."), s("artCost", .1, "cap", 20, "gain", .1, "regen", GearEnergy.pm(8)));
    p("nyx_tear", T.n("Nyx's Tear"), RELIC, 50, 0, 0x6a5cff, "", T.n("8% chance to slip a blow; night vision."), s("dodge", .08, "nightVision", 1, "nightRegen", GearEnergy.pm(8), "hurtEnergy", 1));
    // Gehena: house gems, any soul that reached the Gate.
    p("garnet_signet", T.n("Garnet Signet"), RING, 55, 0, 0xdc2c74, "gehena", T.n("+4% lifesteal, +2 hearts."), s("lifesteal", .04, "maxhp", 4, "hitEnergy", .6));
    p("veil_silver_ring", T.n("Veil Silver Ring"), RING, 55, 0, 0x7c9ee2, "gehena", T.n("6% chance to slip a blow, +4% speed."), s("dodge", .06, "speed", .04, "regen", GearEnergy.pm(6)));
    p("cinder_opal_band", T.n("Cinder Opal Band"), RING, 55, 0, 0xf47a1c, "gehena", T.n("+1.5 damage, your blows ignite, fire resistance."), s("dmg", 1.5, "igniteS", 3, "fireRes", 1, "hitEnergy", .5));
    p("iolite_ring", T.n("Iolite Ring"), RING, 55, 0, 0x88d0ee, "gehena", T.n("+1 armor, your blows chill, immune to freezing."), s("armor", 1, "slowS", 3, "freezeRes", 1, "regen", GearEnergy.pm(5)));
    p("gehenite_girdle", T.n("Gehenite Girdle"), BELT, 55, 0, 0x6c2fb4, "gehena", T.n("+4 armor, +2 toughness, +20% knockback resistance."), s("armor", 4, "tough", 2, "kbres", .2, "hurtEnergy", 1));
    p("umbral_quartz_clasp", T.n("Umbral Quartz Clasp"), PIN, 55, 0, 0x523d6e, "gehena", T.n("Arts cost 6% less, +8% energy gain."), s("artCost", .06, "gain", .08, "regen", GearEnergy.pm(7)));
    // Made of what monsters drop (docs/GEAR.md section 7): small pieces for the first levels, any soul.
    p("bone_ring", T.n("Bone Ring"), RING, 8, 0, 0xcfc3a0, "", T.n("+0.5 damage; take 5% less from monsters."), s("dmg", .5, "monsterDR", .05));
    p("wolfhide_belt", T.n("Wolfhide Belt"), BELT, 8, 0, 0xa07a56, "", T.n("+1 armor, +10% knockback resistance."), s("armor", 1, "kbres", .1));
    p("membrane_charm", T.n("Membrane Charm"), CHARM, 8, 0, 0x7a4668, "", T.n("3% chance to slip a blow; +4% speed at night."), s("dodge", .03, "nightSpeed", .04));
    p("shroud_pin", T.n("Shroud Pin"), PIN, 18, 0, 0x8aa0bc, "", T.n("Take 6% less from the undead; night vision in the dark."), s("undeadDR", .06, "nightVision", 1));
    p("chitin_clasp", T.n("Chitin Clasp"), PIN, 18, 0, 0x8e3a48, "", T.n("+1 armor, +1 toughness."), s("armor", 1, "tough", 1));
    p("kings_signet", T.n("King's Signet"), RING, 70, 0, 0xf7d257, "", T.n("+2 damage, +5% lifesteal, +3 hearts."), s("dmg", 2, "lifesteal", .05, "maxhp", 6, "regen", GearEnergy.pm(9), "hitEnergy", .5));

    SETS.add(new Family("sanguine", T.n("Sanguine Regalia"), List.of("sanguine_signet", "crimson_cincture", "bloodrose_clasp", "vein_charm"),
        s("lifesteal", .03), T.n("+3% lifesteal"), s("lowHpLifesteal", 1, "maxhp", 4), T.n("Below 30% health lifesteal doubles; +2 hearts")));
    SETS.add(new Family("wildwood", T.n("Wildwood Fetters"), List.of("howlers_band", "pelt_girdle", "moon_tooth_brooch", "packmate_charm"),
        s("armor", 1, "speed", .03), T.n("+1 armor, +3% speed"), s("nightDmg", .1, "dmg", 1), T.n("+10% damage at night, +1 damage")));
    SETS.add(new Family("warden", T.n("Dawnwarden Kit"), List.of("silver_seal_ring", "bandolier_belt", "sunburst_pin", "hunters_token"),
        s("ranged", .04), T.n("+4% projectile damage"), s("silver", .1, "luck", 1), T.n("+10% damage to vampires and werewolves, +1 luck")));
    SETS.add(new Family("gehena", T.n("Gehena Court"), List.of("garnet_signet", "veil_silver_ring", "cinder_opal_band", "iolite_ring", "gehenite_girdle", "umbral_quartz_clasp"),
        s("maxhp", 4), T.n("+2 hearts"), s("armor", 2, "dmg", 1), T.n("+2 armor, +1 damage")));

    // The first twelve amulets keep their code in Trinkets; here they only gain a category and a level.
    String[][] old = {
      {"fang_pendant", "0", "1"}, {"pelt_totem", "2", "1"}, {"grave_charm", "2", "8"}, {"ghostlight_locket", "0", "8"},
      {"rimeheart_amulet", "0", "18"}, {"bone_ward", "2", "18"}, {"ember_heart", "0", "18"}, {"zealots_seal", "1", "8"},
      {"blood_moon_pendant", "0", "28"}, {"wolfking_torc", "0", "40"}, {"inquisitor_rosary", "0", "28"}, {"seraph_feather", "5", "90"}
    };
    int[] colors = {0xc62f48, 0xb18a4b, 0x8d7b5c, 0x74ecd8, 0x88d0ee, 0xd6d6d6, 0xf47a1c, 0xf9c84c, 0xee6068, 0x6c6776, 0xf0ead0, 0xfff5b4};
    for (int i = 0; i < old.length; i++)
      for (var a : Trinkets.ALL)
        if (a.id().equals(old[i][0]))
          BY_ID.put(a.id(), new Piece(a.id(), a.name(), Integer.parseInt(old[i][1]), Integer.parseInt(old[i][2]), 0, colors[i], a.info(), GearEnergy.old(a.id()), ""));
    for (var piece : NEW) BY_ID.put(piece.id, piece);
  }

  static Piece of(ItemStack stack) {
    return stack.isEmpty() ? null : BY_ID.get(Runes.key(stack));
  }

  // ------------------------------------------------------------------ storage
  static final Supplier<AttachmentType<List<String>>> WORN;
  static final DeferredRegister<AttachmentType<?>> ATTACH = DeferredRegister.create(NeoForgeRegistries.ATTACHMENT_TYPES, "noctis");
  static final DeferredRegister<MenuType<?>> MENUS = DeferredRegister.create(Registries.MENU, "noctis");
  static final Supplier<MenuType<AccMenu>> MENU;

  static {
    WORN = ATTACH.register("worn", () -> AttachmentType.builder(() -> List.<String>of()).sync(ByteBufCodecs.STRING_UTF8.apply(ByteBufCodecs.list())).build());
    MENU = MENUS.register("accessories", () -> IMenuTypeExtension.create((id, inv, buf) -> new AccMenu(id, inv)));
  }

  static String[] slots(Player p) {
    var out = new String[9];
    for (int i = 0; i < 9; i++) out[i] = data(p).getStringOr("acc" + i, "");
    return out;
  }

  static List<String> worn(Player p) {
    var list = new ArrayList<String>();
    for (var id : slots(p)) if (!id.isEmpty()) list.add(id);
    return list;
  }

  static void store(Player p, String[] ids) {
    for (int i = 0; i < 9; i++) {
      if (ids[i] == null || ids[i].isEmpty()) data(p).remove("acc" + i);
      else data(p).putString("acc" + i, ids[i]);
    }
    if (p instanceof ServerPlayer sp) {
      sp.setData(WORN.get(), List.copyOf(worn(p)));
      refresh(sp);
    }
  }

  /** Why a piece cannot be worn right now, or null if it can. */
  static Component refusal(Player p, Piece piece) {
    if (Polish.creative(p)) return null;
    if (get(p, "path") == 0) return T.tr("§7Only a bound soul can attune an accessory.");
    if (piece.pact != 0 && get(p, "path") != piece.pact) return T.tr("§c%s answers only to the %s pact.", T.tr(piece.name), T.tr(Exclusive.NAMES[piece.pact]));
    if (Web.level(p) < piece.level) return T.tr("§7%s needs Blood Level %s.", T.tr(piece.name), piece.level);
    return null;
  }

  static boolean fits(Player p, int slot, ItemStack stack) {
    var piece = of(stack);
    if (piece == null || piece.cat != SLOT_CAT[slot] || refusal(p, piece) != null) return false;
    var cur = slots(p);
    for (int i = 0; i < 9; i++) if (i != slot && piece.id.equals(cur[i])) return false;
    return true;
  }

  /** Attunes by use: the first free slot of the category, or swaps out the oldest piece. */
  static boolean attune(ServerPlayer p, ItemStack stack) {
    var piece = of(stack);
    if (piece == null) return false;
    var why = refusal(p, piece);
    if (why != null) {
      say(p, why);
      return false;
    }
    var cur = slots(p);
    for (var id : cur)
      if (piece.id.equals(id)) {
        say(p, T.tr("§7You already wear a %s.", T.tr(piece.name)));
        return false;
      }
    int target = -1;
    for (int i = 0; i < 9 && target < 0; i++) if (SLOT_CAT[i] == piece.cat && cur[i].isEmpty()) target = i;
    if (target < 0) {
      for (int i = 0; i < 9 && target < 0; i++) if (SLOT_CAT[i] == piece.cat) target = i;
      var old = Foundry.item(cur[target]);
      Foundry.reward(p, old);
      say(p, T.tr("§7%s returns to your pack.", old.getDefaultInstance().getHoverName()));
    }
    cur[target] = piece.id;
    store(p, cur);
    Foundry.consume(p, stack);
    if (p.isCreative()) stack.shrink(1);
    p.level().playSound(null, p.blockPosition(), SoundEvents.AMETHYST_BLOCK_CHIME, SoundSource.PLAYERS, 1, .8f);
    p.level().sendParticles(ParticleTypes.ENCHANT, p.getX(), p.getY() + 1.2, p.getZ(), 30, .4, .5, .4, .5);
    say(p, T.tr("§6✦ %s attuned §7• %s", T.tr(piece.name), T.tr(piece.info)));
    Deeds.award(p, "amulet");
    if (worn(p).size() >= 6) Deeds.award(p, "regalia");
    for (var fam : SETS)
      if (!fam.id().equals("gehena") && setCount(fam, worn(p)) >= 4) Deeds.award(p, "set_" + fam.id());
    return true;
  }

  static boolean wears(Player p, String id) {
    return get(p, "path") != 0 && worn(p).contains(id);
  }

  // ------------------------------------------------------------------ the item
  static class Wear extends Item {
    final String id;

    Wear(Properties p, String id) {
      super(p);
      this.id = id;
    }

    @Override
    public InteractionResult use(Level level, Player user, InteractionHand hand) {
      if (!(user instanceof ServerPlayer p)) return InteractionResult.SUCCESS;
      if (p.isShiftKeyDown()) {
        open(p);
        return InteractionResult.SUCCESS;
      }
      return attune(p, p.getItemInHand(hand)) ? InteractionResult.SUCCESS : InteractionResult.FAIL;
    }
  }

  static void open(ServerPlayer p) {
    p.openMenu(new SimpleMenuProvider((id, inv, pl) -> new AccMenu(id, inv), T.tr("Accessories")));
  }

  static void init(IEventBus bus) {
    ATTACH.register(bus);
    MENUS.register(bus);
    for (var piece : NEW) {
      Foundry.items.put(piece.id, Noctis.ITEMS.registerItem(piece.id, p -> new Wear(p.stacksTo(1).rarity(piece.level >= 55 ? Rarity.RARE : piece.level >= 28 ? Rarity.UNCOMMON : Rarity.COMMON), piece.id)));
      Exclusive.EXTRA.put(piece.id, piece.pact);
    }
    var events = NeoForge.EVENT_BUS;
    events.addListener(net.neoforged.neoforge.event.tick.PlayerTickEvent.Post.class, Perf.w("Accessories.tick", Accessories::tick));
    events.addListener(Accessories::outgoing);
    events.addListener(Accessories::incoming);
    events.addListener(Accessories::dealt);
    events.addListener(Accessories::tooltip);
    events.addListener(Accessories::login);
    events.addListener(Accessories::respawn);
    events.addListener((RegisterCommandsEvent e) ->
        e.getDispatcher().register(Commands.literal("noctis").then(Commands.literal("accessories").executes(c -> {
          if (c.getSource().getEntity() instanceof ServerPlayer p) open(p);
          return 1;
        }))));
  }

  static void login(PlayerEvent.PlayerLoggedInEvent e) {
    if (e.getEntity() instanceof ServerPlayer p) p.setData(WORN.get(), List.copyOf(worn(p)));
  }

  static void respawn(PlayerEvent.PlayerRespawnEvent e) {
    if (e.getEntity() instanceof ServerPlayer p) p.setData(WORN.get(), List.copyOf(worn(p)));
  }

  // ------------------------------------------------------------------ stats
  static double stat(Player p, String key) {
    if (p.level().isClientSide()) return 0;
    var ids = worn(p);
    if (ids.isEmpty()) return 0;
    double v = 0;
    for (var id : ids) {
      var piece = BY_ID.get(id);
      if (piece != null) v += piece.stats.getOrDefault(key, 0.);
    }
    for (var fam : SETS) {
      int n = 0;
      for (var m : fam.members) if (ids.contains(m)) n++;
      if (n >= 2) v += fam.two.getOrDefault(key, 0.);
      if (n >= 4) v += fam.four.getOrDefault(key, 0.);
    }
    return v;
  }

  static int setCount(Family fam, List<String> ids) {
    int n = 0;
    for (var m : fam.members) if (ids.contains(m)) n++;
    return n;
  }

  /** Applies the standing stats of every worn piece. */
  static void refresh(ServerPlayer p) {
    var add = AttributeModifier.Operation.ADD_VALUE;
    var base = AttributeModifier.Operation.ADD_MULTIPLIED_BASE;
    boolean night = !p.level().isBrightOutside();
    Bloodline.modifier(p, Attributes.ARMOR, "acc_armor", stat(p, "armor"), add);
    Bloodline.modifier(p, Attributes.ARMOR_TOUGHNESS, "acc_tough", stat(p, "tough"), add);
    Bloodline.modifier(p, Attributes.KNOCKBACK_RESISTANCE, "acc_kb", stat(p, "kbres"), add);
    Bloodline.modifier(p, Attributes.ATTACK_DAMAGE, "acc_dmg", stat(p, "dmg"), add);
    Bloodline.modifier(p, Attributes.LUCK, "acc_luck", stat(p, "luck"), add);
    Bloodline.modifier(p, Attributes.MOVEMENT_SPEED, "acc_speed", stat(p, "speed") + (night ? stat(p, "nightSpeed") : 0), base);
    Bloodline.modifier(p, Attributes.ATTACK_SPEED, "acc_swing", stat(p, "atkSpeed"), base);
    float before = p.getMaxHealth();
    Bloodline.modifier(p, Attributes.MAX_HEALTH, "acc_hearts", stat(p, "maxhp"), add);
    if (p.getMaxHealth() < before && p.getHealth() > p.getMaxHealth()) p.setHealth(p.getMaxHealth());
    if (stat(p, "fireRes") > 0) buff(p, MobEffects.FIRE_RESISTANCE, 60, 0);
    if (stat(p, "freezeRes") > 0) p.setTicksFrozen(0);
    if (stat(p, "nightVision") > 0 && night) buff(p, MobEffects.NIGHT_VISION, 260, 0);
  }

  static void tick(PlayerTickEvent.Post e) {
    if (e.getEntity() instanceof ServerPlayer p && p.tickCount % 20 == 11 && !worn(p).isEmpty()) refresh(p);
  }

  static void outgoing(LivingIncomingDamageEvent e) {
    if (!(e.getSource().getEntity() instanceof ServerPlayer p) || worn(p).isEmpty()) return;
    var t = e.getEntity();
    float amt = e.getAmount();
    boolean direct = e.getSource().getDirectEntity() == p;
    if (!p.level().isBrightOutside()) amt *= 1 + (float) stat(p, "nightDmg");
    if (Alchemy.vampire(t) || Alchemy.werewolf(t)) amt *= 1 + (float) stat(p, "silver");
    if (e.getSource().is(net.minecraft.tags.DamageTypeTags.IS_PROJECTILE)) amt *= 1 + (float) stat(p, "ranged");
    if (direct && !e.getSource().is(net.minecraft.tags.DamageTypeTags.IS_PROJECTILE)) {
      double ig = stat(p, "igniteS"), sl = stat(p, "slowS"), wi = stat(p, "witherS");
      if (ig > 0) t.igniteForSeconds((float) ig);
      if (sl > 0) buff(t, MobEffects.SLOWNESS, (int) (sl * 20), 0);
      if (wi > 0) buff(t, MobEffects.WITHER, (int) (wi * 20), 0);
    }
    e.setAmount(amt);
  }

  static void incoming(LivingIncomingDamageEvent e) {
    if (!(e.getEntity() instanceof ServerPlayer p) || worn(p).isEmpty()) return;
    var src = e.getSource().getEntity();
    float amt = e.getAmount();
    double dodge = stat(p, "dodge");
    if (dodge > 0 && src != null && p.getRandom().nextFloat() < dodge) {
      p.level().sendParticles(ParticleTypes.CLOUD, p.getX(), p.getY() + 1, p.getZ(), 10, .3, .5, .3, .02);
      e.setCanceled(true);
      return;
    }
    if (src instanceof Monster) amt *= 1 - (float) Math.min(.6, stat(p, "monsterDR"));
    if (src instanceof LivingEntity a) {
      if (a.is(net.minecraft.tags.EntityTypeTags.UNDEAD)) amt *= 1 - (float) Math.min(.6, stat(p, "undeadDR"));
      if (Alchemy.vampire(a)) {
        amt *= 1 - (float) Math.min(.6, stat(p, "vampDR"));
        if (stat(p, "garlicThorn") > 0) Brews.afflict(a, Brews.GARLIC_BURN, 60, 0);
      }
      if (Alchemy.werewolf(a)) amt *= 1 - (float) Math.min(.6, stat(p, "wolfDR"));
    }
    e.setAmount(amt);
  }

  static void dealt(LivingDamageEvent.Post e) {
    if (!(e.getSource().getDirectEntity() instanceof ServerPlayer p) || e.getHealthDamage() <= 0 || worn(p).isEmpty()) return;
    double steal = stat(p, "lifesteal");
    if (steal > 0) {
      if (stat(p, "lowHpLifesteal") > 0 && p.getHealth() < p.getMaxHealth() * .3f) steal *= 2;
      p.heal((float) (e.getHealthDamage() * steal));
    }
  }

  /** Called from Trinkets.kill on a monster kill. */
  static void kill(ServerPlayer p) {
    if (worn(p).isEmpty()) return;
    int energy = (int) stat(p, "killEnergy");
    if (energy > 0) gain(p, energy);
    double heal = stat(p, "killHeal");
    if (heal > 0) p.heal((float) heal);
    double speed = stat(p, "killSpeed");
    if (speed > 0) buff(p, MobEffects.SPEED, (int) (speed * 20), 1);
    double vial = stat(p, "vial");
    if (vial > 0 && p.getRandom().nextFloat() < vial) Foundry.reward(p, Foundry.item("blood_vial"));
  }

  static int capacity(Player p) {
    return (int) stat(p, "cap");
  }

  static float energyGain(Player p) {
    return 1 + (float) stat(p, "gain");
  }

  static float artCost(Player p) {
    return 1 - (float) Math.min(.5, stat(p, "artCost"));
  }

  static int exposure(ServerPlayer p, int n) {
    double cut = stat(p, "exposure");
    return cut > 0 ? Math.max(1, Math.round(n * (1 - (float) Math.min(.6, cut)))) : n;
  }

  // ------------------------------------------------------------------ tooltips
  static void tooltip(ItemTooltipEvent e) {
    var piece = of(e.getItemStack());
    if (piece == null) return;
    var tip = e.getToolTip();
    tip.add(T.tr(CAT_NAME[piece.cat]).withColor(piece.color));
    tip.add(T.tr(piece.info).withStyle(ChatFormatting.GRAY));
    GearEnergy.pieceLines(tip, piece);
    if (piece.level > 1) tip.add(T.tr("Blood Level %s", piece.level).withColor(0x8f8a98));
    if (piece.pact != 0) tip.add(T.tr("Only for the %s pact", T.tr(Exclusive.NAMES[piece.pact])).withStyle(ChatFormatting.GOLD));
    for (var fam : SETS)
      if (fam.members.contains(piece.id)) {
        tip.add(T.tr(fam.name).withStyle(ChatFormatting.AQUA));
        tip.add(T.tr("  (2) %s", T.tr(fam.twoText)).withStyle(ChatFormatting.DARK_GRAY));
        tip.add(T.tr("  (4) %s", T.tr(fam.fourText)).withStyle(ChatFormatting.DARK_GRAY));
      }
    tip.add(T.tr("Use to attune • Sneak-use for the Accessories screen").withStyle(ChatFormatting.DARK_GRAY));
  }

  // ------------------------------------------------------------------ the menu
  static class AccSlot extends Slot {
    final AccMenu menu;
    final int index;

    AccSlot(AccMenu menu, Container c, int index, int x, int y) {
      super(c, index, x, y);
      this.menu = menu;
      this.index = index;
    }

    @Override
    public boolean mayPlace(ItemStack stack) {
      if (menu.player.level().isClientSide()) {
        var piece = of(stack);
        return piece != null && piece.cat == SLOT_CAT[index];
      }
      return fits(menu.player, index, stack);
    }

    @Override
    public int getMaxStackSize() {
      return 1;
    }
  }

  /** Slot positions inside the screen: three rows of three. */
  static int slotX(int i) {
    return 14 + (i % 3) * 24;
  }

  static int slotY(int i) {
    return 26 + (i / 3) * 24;
  }

  /** Grid order on screen: amulet, amulet, relic / ring, ring, belt / charm, charm, pin. */
  static final int[] GRID = {0, 1, 8, 2, 3, 6, 4, 5, 7};

  static class AccMenu extends AbstractContainerMenu {
    final Player player;
    final SimpleContainer acc;
    boolean loading = true;

    AccMenu(int id, Inventory inv) {
      super(MENU.get(), id);
      player = inv.player;
      acc = new SimpleContainer(9) {
        @Override
        public void setChanged() {
          super.setChanged();
          save();
        }
      };
      for (int g = 0; g < 9; g++) addSlot(new AccSlot(this, acc, GRID[g], slotX(g), slotY(g)));
      for (int r = 0; r < 3; r++) for (int c = 0; c < 9; c++) addSlot(new Slot(inv, c + r * 9 + 9, 36 + c * 18, 118 + r * 18));
      for (int c = 0; c < 9; c++) addSlot(new Slot(inv, c, 36 + c * 18, 176));
      if (!player.level().isClientSide()) {
        var cur = slots(player);
        for (int i = 0; i < 9; i++) if (!cur[i].isEmpty() && Foundry.items.containsKey(cur[i])) acc.setItem(i, Foundry.item(cur[i]).getDefaultInstance());
      }
      loading = false;
    }

    void save() {
      if (loading || player.level().isClientSide()) return;
      var ids = new String[9];
      for (int i = 0; i < 9; i++) {
        var piece = of(acc.getItem(i));
        ids[i] = piece == null ? "" : piece.id;
      }
      store(player, ids);
    }

    @Override
    public ItemStack quickMoveStack(Player p, int index) {
      var slot = slots.get(index);
      if (!slot.hasItem()) return ItemStack.EMPTY;
      var stack = slot.getItem();
      var copy = stack.copy();
      if (index < 9) {
        if (!moveItemStackTo(stack, 9, 45, true)) return ItemStack.EMPTY;
      } else if (!moveItemStackTo(stack, 0, 9, false)) return ItemStack.EMPTY;
      if (stack.isEmpty()) slot.setByPlayer(ItemStack.EMPTY);
      else slot.setChanged();
      return copy;
    }

    @Override
    public boolean stillValid(Player p) {
      return true;
    }
  }
}
