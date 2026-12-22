package br.noctis;

import java.util.ArrayList;
import java.util.Comparator;
import java.util.List;
import java.util.Set;
import java.util.function.Supplier;
import java.util.regex.Pattern;
import net.minecraft.core.component.DataComponents;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.core.registries.Registries;
import net.minecraft.world.entity.EquipmentSlot;
import net.minecraft.world.item.BlockItem;
import net.minecraft.world.item.CreativeModeTab;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.ProjectileWeaponItem;
import net.minecraft.world.item.ShieldItem;
import net.neoforged.bus.api.IEventBus;
import net.neoforged.neoforge.registries.DeferredRegister;

/**
 * The creative inventory of Noctis, split by purpose. Every item of the mod is sorted into exactly one tab by
 * {@link #of(String, Item)}, so a new item can never be missing from the creative menu: anything that no rule claims lands
 * in the main tab. The spawn eggs keep their own tab (Eggs).
 */
final class CreativeTabs {
  private CreativeTabs() {}

  /** The four tabs of the creative menu (the spawn eggs have their own, see Eggs). */
  enum Tab {
    MAIN(T.n("Noctis"), "grimoire"),
    WAR(T.n("Noctis • Arsenal & Armor"), "vesper_blade"),
    BUILD(T.n("Noctis • Building"), "vesper_bricks"),
    DECOR(T.n("Noctis • Furniture & Light"), "vesper_armchair");

    final String title, icon;

    Tab(String title, String icon) {
      this.title = title;
      this.icon = icon;
    }
  }

  /** What an item is. Each kind belongs to one tab; a tab lists its kinds in this order. */
  enum Kind {
    MAIN(Tab.MAIN),
    ACCESSORIES(Tab.MAIN),
    RUNES(Tab.MAIN),
    ALCHEMY(Tab.MAIN),
    MATERIALS(Tab.MAIN),
    SCROLLS(Tab.MAIN),
    ARSENAL(Tab.WAR),
    ARMOR(Tab.WAR),
    BUILDING(Tab.BUILD),
    ROOFING(Tab.BUILD),
    TERRAIN(Tab.BUILD),
    FURNITURE(Tab.DECOR),
    LIGHTING(Tab.DECOR);

    final Tab tab;

    Kind(Tab tab) {
      this.tab = tab;
    }
  }

  private static final Pattern EGG = Pattern.compile(".*_egg$");
  private static final Pattern LIGHT = Pattern.compile(
      ".*(lantern|lamp|brazier|chandelier|candelabra|candlestick|candle|sconce|torch|stained_glass|gloomglass|mirror_glass|spirit_lamp|votives|glass).*");
  private static final Pattern ROOF = Pattern.compile(
      ".*(shingle|ridge_|tent_roof|tent_ridge|gutter|finial|pinnacle|weathervane|eave_|_crest$|bracket|_inlay$|roof_cross|_pole$|tent_pole).*");
  private static final Pattern TERRAIN = Pattern.compile(
      ".*(_ore$|^raw_.*_block$|_sod$|_loam$|_sand$|_gravel$|_mud$|_peat$|_turf$|_duff$|_moss$|_log$|_wood$|^stripped_|_leaves$|_sapling$"
          + "|glow_caps|mushroom|_vine$|vines|stalactite|stalagmite|_bloom$|_reed$|_roots?$|_fern$|_grass$|_lily$|_bush$|flower|_cluster$"
          + "|_crystal$|gravemire$|^bone_mass|_icicle|silverbloom|clotbloom|thorn_bramble|ghostroot|gravecap|void_orchid|veinkelp|lumen_stem"
          + "|rimeslate$|veinrock$|catacomb_slate$|cinderslate$|^cobbled_abyssal|abyssal_slate|ashen_basalt|rime_snow|rosestone$|ivorite$|hollowstone$"
          + "|dunesandstone$|saltstone$|spirestone$|mirrorstone$|nightstone$|gloamstone$|mirror_sand|veined_flesh|pustule_block|sinew_block|flesh_block"
          + "|bloodrime|frozen_blood|rust_sandstone$|packed_sorrow_ice|sorrow_ice|wailing_ice|marrow_block|vertebra_block|rib_bones|flesh_growth|eyestalk|marrowlight|frost_lichen).*");
  private static final Pattern FURNITURE = Pattern.compile(
      ".*(banner|altar|statue|rack|bookcase|carpet|rug_|_rug$|sign$|stall|table|desk|bench|armchair|hutch|lectern|curtain|plinth|pillar"
          + "|corbel|capital|cross|coffin|stand$|chair|throne|bed$|bedroll|pew_|totem|shelf|barrel|cage|bell|fountain|well$|monolith"
          + "|runner|valance|settle|tapestry|mirror|cabinet|wardrobe|piano|clock|vase|urn|sarcophag|gargoyle|harpsichord|gramophone"
          + "|globe|orrery|pike|skull|bones|bone_pile|ribcage|gibbet|torture|iron_maiden|meat_hook|stake|reliquary|confessional|kneeler"
          + "|cot$|drum|organ_pipes|crate|sack|signpost|notice_board|bounty_board|treasure|spoils|trunk|wares|screen|crucible|bellows"
          + "|anvil_stand|ingot_rack|hearth|fireplace|pyre|campfire|ritual_circle|dummy|cannon|ladder|ammunition|pallet|hide_tent|"
          + "greenhouse|trellis|planter|basin|pool|drip|splatter|trophy|pendant|library_wall|ossuary|tool_wall|slumped|remains|broken_column"
          + "|crucifix|font|ouroboros|ivory).*");
  private static final Set<String> STATIONS = Set.of(
      "blood_cauldron", "druids_cauldron", "frost_stew_cauldron", "alchemists_bench", "hemomancy_table", "library_alchemist_shelf",
      "blood_press", "runeforge", "sanguine_anvil", "cinder_forge_hearth", "alchemist_satchel", "garlic_braid");
  private static final Pattern HERB = Pattern.compile(".*(garlic|wolfsbane|nightshade|mandrake|moonpetal|feverfew|bloodrose|rosewater|holy_water).*");
  private static final Pattern BREW = Pattern.compile(
      ".*(decoction|draught|_tonic$|oil$|_flask$|_vial$|salve|tincture|vintage_|elixir|calice|antivenom|_sachet$|silver_dust_bomb|_bomb$).*");
  private static final Pattern MATERIAL = Pattern.compile(
      ".*(_ingot$|_nugget$|^raw_|_dust$|_powder$|_shard$|^cinnabar$|^saltpetre$|^ichor$|^hemolite$|^iolite$|^sunstone$|^moonsteel$|^bloodstone$|^royal_garnet$"
          + "|^spirit_quartz$|^umbral_quartz$|^ectoplasm$|^spirit_pearl$|^beast_pelt$|^cursed_bone$|^vampire_fang$|^rootstone$|^moon_dust$|^grave_dust$"
          + "|^mirror_silver$|^veil_silver$|_heart$|^void_eye$|^nyx_tear$|^primordial_core$|^ember_core$|^eclipse_shard$|^moon_tooth$|_opal$|^seraph_feather$"
          + "|_petal$|^moonsteel$|^pale_crystal$|^vein_crystal$|_gem$|template$"
          + "|^werewolf_hide$|^bat_membrane$|^wraith_shroud$|^ossified_plate$|^fiend_chitin$).*");
  private static final Set<String> AMMO = Set.of("silver_shot", "silver_dust_bomb");

  /** Which tab owns an item. Order of the rules matters: the most specific kind wins. */
  static Kind of(String path, Item item) {
    if (EGG.matcher(path).matches()) return null;
    var stack = item.getDefaultInstance();
    boolean block = item instanceof BlockItem;
    if (!block) {
      if (item instanceof Lessons.Scroll) return Kind.SCROLLS;
      if (Accessories.BY_ID.containsKey(path) || item instanceof Accessories.Wear) return Kind.ACCESSORIES;
      if (path.startsWith("rune_") || path.equals("blank_rune")) return Kind.RUNES;
      var eq = stack.get(DataComponents.EQUIPPABLE);
      if (eq != null && (eq.slot() == EquipmentSlot.HEAD || eq.slot() == EquipmentSlot.CHEST || eq.slot() == EquipmentSlot.LEGS
          || eq.slot() == EquipmentSlot.FEET) && !(item instanceof ShieldItem)) return Kind.ARMOR;
      if (Armory.BY_ID.containsKey(path) || item instanceof Bloodline.Signature || item instanceof ProjectileWeaponItem || item instanceof ShieldItem
          || item instanceof Armory.Gun || stack.has(DataComponents.WEAPON) || AMMO.contains(path) || path.endsWith("_shears")) return Kind.ARSENAL;
      if (item instanceof Alchemy.Draught || item instanceof Alchemy.Oil || item instanceof Alchemy.Bomb || item instanceof Alchemy.Charm
          || item instanceof Brews.Cure || item instanceof Brews.Flask || item instanceof Brews.Elder || item instanceof Brews.Satchel
          || BREW.matcher(path).matches() || path.endsWith("_seeds")) return Kind.ALCHEMY;
      var kit = GearKit.kind(path);
      if (kit != null) return kit;
      var craft = GearCraft.kind(path);
      if (craft != null) return craft;
      if (MATERIAL.matcher(path).matches()) return Kind.MATERIALS;
      if (HERB.matcher(path).matches()) return Kind.ALCHEMY;
      return Kind.MAIN;
    }
    if (STATIONS.contains(path)) return Kind.ALCHEMY;
    if (HERB.matcher(path).matches() && !path.contains("planks")) return Kind.ALCHEMY;
    if (ROOF.matcher(path).matches()) return Kind.ROOFING;
    if (LIGHT.matcher(path).matches() && !path.endsWith("_stairs") && !path.endsWith("_slab")) return Kind.LIGHTING;
    if (TERRAIN.matcher(path).matches() && !path.matches(".*(_brick|_tile|_bricks|_tiles).*")) return Kind.TERRAIN;
    if (FURNITURE.matcher(path).matches() && !path.matches(".*(_bricks?|_tiles?|_planks)(_slab|_stairs|_wall)?$")) return Kind.FURNITURE;
    return Kind.BUILDING;
  }

  /** Base block first, then stairs, slab, wall, fence: a stone family reads as one block of a row. */
  private static int rank(String p) {
    if (p.endsWith("_stairs")) return 1;
    if (p.endsWith("_slab")) return 2;
    if (p.endsWith("_wall")) return 3;
    if (p.endsWith("_fence")) return 4;
    if (p.endsWith("_fence_gate")) return 5;
    if (p.endsWith("_door")) return 6;
    if (p.endsWith("_trapdoor")) return 7;
    if (p.endsWith("_button")) return 8;
    if (p.endsWith("_pressure_plate")) return 9;
    return 0;
  }

  private static String family(String p) {
    return p.replaceAll("(_brick|_tile|_shingle)(s)?(?=_(stairs|slab|wall)$)", "_$1s").replaceAll("_(stairs|slab|wall|fence_gate|fence|trapdoor|door|button|pressure_plate)$", "");
  }

  /** The stacks of one tab: its kinds in order, each in a readable order. */
  static List<ItemStack> stacks(Tab tab) {
    var out = new ArrayList<ItemStack>();
    for (var kind : Kind.values()) if (kind.tab == tab) out.addAll(stacks(kind));
    return out;
  }

  /** The stacks of one kind. Blocks are sorted so a stone family reads as one row; the rest keep registration order. */
  static List<ItemStack> stacks(Kind kind) {
    var rows = new ArrayList<Object[]>();
    int order = 0;
    for (var e : BuiltInRegistries.ITEM.entrySet()) {
      var key = e.getKey().identifier();
      if (!key.getNamespace().equals("noctis")) continue;
      String path = key.getPath();
      if (of(path, e.getValue()) != kind) continue;
      rows.add(new Object[] {path, e.getValue(), order++});
    }
    boolean sortByName = kind == Kind.BUILDING || kind == Kind.ROOFING || kind == Kind.FURNITURE || kind == Kind.LIGHTING || kind == Kind.TERRAIN;
    if (sortByName) {
      rows.sort(Comparator.<Object[], String>comparing(r -> family((String) r[0])).thenComparingInt(r -> rank((String) r[0])).thenComparing(r -> (String) r[0]));
    }
    var out = new ArrayList<ItemStack>();
    // A scroll is nothing without its art: list one for every art that can be taught, like enchanted books.
    if (kind == Kind.SCROLLS) {
      for (var a : Arts.ALL) if (Lessons.teachable(a)) out.add(Lessons.scroll(a));
      return out;
    }
    for (var r : rows) out.add(((Item) r[1]).getDefaultInstance());
    // Every rune quality, so testers need no give command.
    if (kind == Kind.RUNES) Polish.tab(out::add);
    return out;
  }

  /** Registers the tabs on the mod bus. Called once from the mod constructor. */
  static void init(IEventBus bus) {
    var tabs = DeferredRegister.create(Registries.CREATIVE_MODE_TAB, "noctis");
    for (var tab : Tab.values()) {
      Supplier<ItemStack> icon = () -> {
        var h = Foundry.items.get(tab.icon);
        return h != null ? h.get().getDefaultInstance() : Noctis.relics.getFirst().get().getDefaultInstance();
      };
      tabs.register(
          tab == Tab.MAIN ? "grimoire" : tab.name().toLowerCase(),
          () -> CreativeModeTab.builder()
              .title(T.tr(tab.title))
              .icon(icon)
              .displayItems((params, out) -> {
                // The relics are rituals in Noctis.relics; list them first in the main tab.
                if (tab == Tab.MAIN) Noctis.relics.forEach(r -> out.accept(r.get()));
                for (var s : stacks(tab)) {
                  if (tab == Tab.MAIN && Noctis.relics.stream().anyMatch(r -> s.is(r.get()))) continue;
                  out.accept(s);
                }
              })
              .build());
    }
    tabs.register(bus);
  }
}
