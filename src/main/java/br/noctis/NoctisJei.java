package br.noctis;

import java.util.ArrayList;
import java.util.Arrays;
import java.util.List;
import mezz.jei.api.IModPlugin;
import mezz.jei.api.JeiPlugin;
import mezz.jei.api.gui.builder.IRecipeLayoutBuilder;
import mezz.jei.api.gui.ingredient.IRecipeSlotsView;
import mezz.jei.api.helpers.IGuiHelper;
import mezz.jei.api.recipe.IFocusGroup;
import mezz.jei.api.recipe.category.AbstractRecipeCategory;
import mezz.jei.api.recipe.types.IRecipeType;
import mezz.jei.api.registration.IRecipeCatalystRegistration;
import mezz.jei.api.registration.IRecipeCategoryRegistration;
import mezz.jei.api.registration.IRecipeRegistration;
import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.GuiGraphicsExtractor;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.Identifier;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;

/**
 * Just Enough Items: the Noctis crafts that happen in the world rather than in a grid. Alchemy at
 * its three stations, the Blood Press, and the rites of the Pact Altar each get a category, and
 * the items you cannot craft explain where they come from. Loaded only when JEI is installed.
 */
@JeiPlugin
public final class NoctisJei implements IModPlugin {
  /** One alchemy recipe: the station, what to drop on it, and what comes out. */
  record Brew(Alchemy.Station station, List<ItemStack> inputs, ItemStack output, String info) {}

  /** One rite: the offerings thrown on the altar, the candles it needs and what it does. */
  record Rite(String name, int candles, List<ItemStack> offerings, String info) {}

  record Press(ItemStack input, ItemStack output) {}

  static final IRecipeType<Brew> HEMOMANCY = IRecipeType.create("noctis", "hemomancy", Brew.class);
  static final IRecipeType<Brew> CAULDRON = IRecipeType.create("noctis", "druids_cauldron", Brew.class);
  static final IRecipeType<Brew> BENCH = IRecipeType.create("noctis", "alchemists_bench", Brew.class);
  static final IRecipeType<Rite> RITES = IRecipeType.create("noctis", "rites", Rite.class);
  static final IRecipeType<Press> PRESS = IRecipeType.create("noctis", "blood_press", Press.class);

  @Override
  public Identifier getPluginUid() {
    return Identifier.fromNamespaceAndPath("noctis", "jei");
  }

  static Item item(String id) {
    return BuiltInRegistries.ITEM.getValue(Identifier.parse(id.contains(":") ? id : "noctis:" + id));
  }

  static ItemStack stack(String id) {
    return new ItemStack(item(id));
  }

  static IRecipeType<Brew> type(Alchemy.Station s) {
    return s == Alchemy.Station.HEMOMANCY ? HEMOMANCY : s == Alchemy.Station.CAULDRON ? CAULDRON : BENCH;
  }

  @Override
  public void registerCategories(IRecipeCategoryRegistration r) {
    var gui = r.getJeiHelpers().getGuiHelper();
    r.addRecipeCategories(
        new BrewCategory(HEMOMANCY, T.tr("Hemomancy Table"), gui, "hemomancy_table"),
        new BrewCategory(CAULDRON, T.tr("Druid's Cauldron"), gui, "druids_cauldron"),
        new BrewCategory(BENCH, T.tr("Alchemist's Bench"), gui, "alchemists_bench"),
        new RiteCategory(gui),
        new PressCategory(gui));
  }

  @Override
  public void registerRecipes(IRecipeRegistration r) {
    for (var s : Alchemy.Station.values()) {
      var list = new ArrayList<Brew>();
      for (var rec : Alchemy.RECIPES)
        if (rec.station() == s) {
          var in = Arrays.stream(rec.ingredients()).map(NoctisJei::stack).toList();
          var out = stack(rec.result());
          out.setCount(rec.count());
          list.add(new Brew(s, in, out, rec.info()));
        }
      r.addRecipes(type(s), list);
    }
    var rites = new ArrayList<Rite>();
    for (var rite : Rites.ALL)
      rites.add(new Rite(rite.name(), rite.candles(), Arrays.stream(rite.offerings()).map(NoctisJei::stack).toList(), rite.info()));
    r.addRecipes(RITES, rites);
    r.addRecipes(PRESS, List.of(new Press(stack("blood_vial"), stack("ichor"))));
    // Items that come from the world rather than a recipe.
    info(r, "blood_vial", T.n("Bite a living creature with a pact of blood, or find vials in crypts. Monsters slain by a vampire sometimes leave one."));
    info(r, "pilgrim_key", T.n("Attune it with Vharn's Cinder Heart in the Nether and Nyx's Void Eye in the End, then use it on a frame of Profane Obsidian to open the Crimson Gate to Gehena."));
    info(r, "hellfire_bucket", T.n("Gehena's lava. Scoop it from the deep lakes and caverns of Gehena."));
    info(r, "blood_bucket", T.n("Gehena's only water. Scoop it from the blood lakes and streams of Gehena. Vampires drink it with an empty hand, and a Glass Bottle fills a Blood Vial from it without using it up."));
    PolishJei.info(r);
    for (String id : new String[] {"vampire_fang", "beast_pelt", "grave_dust", "ectoplasm", "rime_heart", "cursed_bone", "ember_core", "zealot_sigil"})
      info(r, id, T.n("Dropped by the monsters of the night when slain by someone bound to a pact. Used in alchemy, rites, contracts and amulets."));
  }

  static void info(IRecipeRegistration r, String id, String text) {
    var it = item(id);
    if (it != null && it != Items.AIR) r.addIngredientInfo(it, T.tr(text));
  }

  static mezz.jei.api.runtime.IJeiRuntime runtime;

  @Override
  public void onRuntimeAvailable(mezz.jei.api.runtime.IJeiRuntime r) {
    runtime = r;
  }

  /** Opens one Noctis category in the JEI recipe screen (used by the capture client). */
  public static void show(String category) {
    if (runtime == null) return;
    var type = switch (category) {
      case "rites" -> RITES;
      case "press" -> PRESS;
      case "cauldron" -> CAULDRON;
      case "bench" -> BENCH;
      default -> HEMOMANCY;
    };
    runtime.getRecipesGui().showTypes(List.of(type));
  }

  @Override
  public void registerRecipeCatalysts(IRecipeCatalystRegistration r) {
    r.addCraftingStation(HEMOMANCY, item("hemomancy_table"));
    r.addCraftingStation(CAULDRON, item("druids_cauldron"));
    r.addCraftingStation(BENCH, item("alchemists_bench"));
    r.addCraftingStation(RITES, item("pact_altar"));
    r.addCraftingStation(PRESS, item("blood_press"));
  }

  static void text(GuiGraphicsExtractor g, String s, int x, int y, int width, int color) {
    var font = Minecraft.getInstance().font;
    int yy = y;
    for (var line : font.split(Component.literal(TC.s(s)), width)) {
      g.text(font, line, x, yy, color, false);
      yy += 9;
    }
  }

  static final class BrewCategory extends AbstractRecipeCategory<Brew> {
    BrewCategory(IRecipeType<Brew> type, Component title, IGuiHelper gui, String station) {
      super(type, title, gui.createDrawableItemLike(item(station)), 160, 62);
    }

    @Override
    public void setRecipe(IRecipeLayoutBuilder b, Brew recipe, IFocusGroup focuses) {
      for (int i = 0; i < recipe.inputs().size(); i++) b.addInputSlot(1 + (i % 4) * 18, 1 + (i / 4) * 18).add(recipe.inputs().get(i));
      b.addOutputSlot(139, 10).add(recipe.output());
      b.setShapeless();
    }

    @Override
    public void draw(Brew recipe, IRecipeSlotsView slots, GuiGraphicsExtractor g, double mx, double my) {
      g.text(Minecraft.getInstance().font, "→", 100, 14, 0xff8a7a8a, false);
      text(g, "Drop the ingredients on the station, then use it.", 0, 38, 160, 0xff606060);
    }
  }

  static final class RiteCategory extends AbstractRecipeCategory<Rite> {
    RiteCategory(IGuiHelper gui) {
      super(RITES, T.tr("Rites of the Pact Altar"), gui.createDrawableItemLike(item("pact_altar")), 160, 74);
    }

    @Override
    public void setRecipe(IRecipeLayoutBuilder b, Rite rite, IFocusGroup focuses) {
      for (int i = 0; i < rite.offerings().size(); i++) b.addInputSlot(1 + i * 18, 14).add(rite.offerings().get(i));
      b.addInputSlot(142, 14).add(Items.CANDLE);
      b.setShapeless();
    }

    @Override
    public void draw(Rite rite, IRecipeSlotsView slots, GuiGraphicsExtractor g, double mx, double my) {
      var font = Minecraft.getInstance().font;
      g.text(font, TC.s(rite.name()), 0, 2, 0xff7a1020, false);
      g.text(font, "x" + rite.candles(), 128, 18, 0xff606060, false);
      text(g, TC.s(rite.info()) + " " + TC.s("Throw the offerings on the altar, light the candles around it and use your Noctis Atlas."), 0, 36, 160, 0xff404040);
    }
  }

  static final class PressCategory extends AbstractRecipeCategory<Press> {
    PressCategory(IGuiHelper gui) {
      super(PRESS, T.tr("Blood Press"), gui.createDrawableItemLike(item("blood_press")), 160, 46);
    }

    @Override
    public void setRecipe(IRecipeLayoutBuilder b, Press press, IFocusGroup focuses) {
      b.addInputSlot(20, 1).add(press.input());
      b.addOutputSlot(110, 1).add(press.output());
    }

    @Override
    public void draw(Press press, IRecipeSlotsView slots, GuiGraphicsExtractor g, double mx, double my) {
      g.text(Minecraft.getInstance().font, "→", 66, 5, 0xff8a7a8a, false);
      text(g, "Use a vial on a powered press, or let a Blood Basin feed it and pulse it with redstone.", 0, 22, 160, 0xff404040);
    }
  }
}
