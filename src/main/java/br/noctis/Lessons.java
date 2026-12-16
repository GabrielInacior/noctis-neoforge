package br.noctis;

import static br.noctis.Noctis.*;

import java.util.ArrayList;
import java.util.LinkedHashSet;
import java.util.List;
import java.util.Optional;
import java.util.Set;
import java.util.function.Consumer;
import net.minecraft.network.chat.Component;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.sounds.SoundSource;
import net.minecraft.core.component.DataComponents;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.InteractionResult;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Rarity;
import net.minecraft.world.item.component.CustomData;
import net.minecraft.world.item.component.CustomModelData;
import net.minecraft.world.item.trading.ItemCost;
import net.minecraft.world.item.trading.MerchantOffer;
import net.minecraft.world.level.Level;

/**
 * Foreign arts. A player may learn arts of another bloodline, but never for free: a scholar of
 * that clan must teach it, the clan must think well of the student, the student must be strong
 * enough, and the higher the art's rank the more of each it takes. Lessons are sold as scrolls,
 * read once, and the art then joins the player's library and can be set on the quick wheel.
 * Only active arts are taught; the clan's great transformation never leaves its blood.
 */
final class Lessons {
  static final String SCROLL = "art_scroll";
  static final String[] PACT_KEY = {"", "vampire", "wolf", "hunter"};
  /** Standing with the art's own bloodline needed to be taught, by rank 1..5. */
  static final int[] STANDING = {10, 25, 40, 60, 80};
  /** Emeralds and Ichor a lesson costs, by rank 1..5. */
  static final int[] EMERALDS = {12, 32, 64, 112, 176};
  static final int[] ICHOR = {0, 2, 4, 8, 12};

  static void init() {
    Foundry.items.put(SCROLL, ITEMS.registerItem(SCROLL, p -> new Scroll(p.stacksTo(1).rarity(Rarity.RARE))));
  }

  // ------------------------------------------------------------------ rules

  /** The rank of an art, 1 to 5, from the Blood Level it asks. Higher ranks are harder to be taught. */
  static int rank(Arts.Art a) {
    int level = a.level();
    return level <= 6 ? 1 : level <= 14 ? 2 : level <= 26 ? 3 : level <= 40 ? 4 : 5;
  }

  /** Can this art be taught at all: an active art of a bloodline, not its great transformation. */
  static boolean teachable(Arts.Art a) {
    if (a.line() < 0) return false;
    var spell = Spellcraft.of(a.id());
    return spell == null || spell.shape() != Spellcraft.Shape.FORM;
  }

  /** An art of another bloodline than the player's own. */
  static boolean foreign(ServerPlayer p, Arts.Art a) {
    return a.line() >= 0 && a.line() != Bloodline.line(p);
  }

  /** Blood Level the student needs: foreign blood is slow to take. */
  static int levelNeeded(Arts.Art a) {
    return Math.min(Web.MAX_LEVEL, a.level() + 10);
  }

  static Set<String> taught(Player p) {
    var out = new LinkedHashSet<String>();
    String raw = data(p).getStringOr("taught", "");
    if (!raw.isEmpty()) for (String id : raw.split(",")) out.add(id);
    return out;
  }

  static boolean knows(Player p, Arts.Art a) {
    return a.line() >= 0 && taught(p).contains(a.id());
  }

  static void learn(ServerPlayer p, Arts.Art a) {
    var set = taught(p);
    set.add(a.id());
    data(p).putString("taught", String.join(",", set));
    Arts.sync(p);
  }

  /** Indices into Arts.ALL of every art the player has been taught (for the client). */
  static int[] indices(Player p) {
    return taught(p).stream().mapToInt(Arts::index).filter(i -> i >= 0).toArray();
  }

  /** What stands between this student and the art, or null if nothing. */
  static Component refusal(ServerPlayer p, Arts.Art a, int teacherRank) {
    if (Bloodline.line(p) < 0) return T.tr("§7Swear an Oath first: blood with no school cannot hold a foreign art.");
    if (!teachable(a)) return T.tr("§7That art is bound to its clan's blood and cannot be taught.");
    if (!foreign(p, a)) return T.tr("§7That is already your own art.");
    if (knows(p, a)) return T.tr("§7You already know %s.", a.title());
    int rank = rank(a);
    if (teacherRank >= 0 && teacherRank < rank) return T.tr("§7Your teacher is too junior for a rank %s art.", rank);
    int standing = OathStanding.standing(p, a.line());
    if (standing < STANDING[rank - 1]) return T.tr("§7%s does not trust you enough: standing %s of %s needed.", Bloodline.LINES[a.line()].title(), standing, STANDING[rank - 1]);
    if (Web.level(p) < levelNeeded(a)) return T.tr("§7Your blood is too young for it: Blood Level %s needed.", levelNeeded(a));
    return null;
  }

  // ------------------------------------------------------------------ the scroll

  static ItemStack scroll(Arts.Art a) {
    var s = new ItemStack(Foundry.item(SCROLL));
    CustomData.update(DataComponents.CUSTOM_DATA, s, t -> t.putString("art", a.id()));
    s.set(DataComponents.CUSTOM_MODEL_DATA, new CustomModelData(List.of(), List.of(), List.of(PACT_KEY[a.pact()]), List.of()));
    return s;
  }

  static Arts.Art art(ItemStack s) {
    if (s.isEmpty() || !Foundry.item(SCROLL).equals(s.getItem())) return null;
    String id = s.getOrDefault(DataComponents.CUSTOM_DATA, CustomData.EMPTY).copyTag().getStringOr("art", "");
    int i = Arts.index(id);
    return i < 0 ? null : Arts.ALL.get(i);
  }

  static boolean isScroll(MerchantOffer o) {
    return art(o.getResult()) != null;
  }

  /** The lessons a scholar offers this student: arts of the scholar's own clan, within the scholar's rank. */
  static List<MerchantOffer> offers(Denizens.Denizen teacher, ServerPlayer p) {
    var out = new ArrayList<MerchantOffer>();
    if (Bloodline.line(p) < 0) return out;
    for (var a : Arts.ALL) {
      if (!teachable(a) || !foreign(p, a) || knows(p, a) || !teaches(teacher.faction(), a.line())) continue;
      int rank = rank(a);
      if (rank > teacher.rank() || OathStanding.standing(p, a.line()) < STANDING[rank - 1]) continue;
      var emeralds = new ItemCost(Denizens.it("minecraft:emerald"), EMERALDS[rank - 1]);
      Optional<ItemCost> ichor = ICHOR[rank - 1] == 0 ? Optional.empty() : Optional.of(new ItemCost(Denizens.it("ichor"), ICHOR[rank - 1]));
      out.add(new MerchantOffer(emeralds, ichor, scroll(a), 1, 8 * rank, 0f));
    }
    return out;
  }

  /** A clan's own bloodline is taught by its own scholars; a line with no house of its own, by any house of its pact. */
  static boolean teaches(int faction, int line) {
    if (OathStanding.PATRONS[faction] == line) return true;
    for (int patron : OathStanding.PATRONS) if (patron == line) return false;
    return Denizens.FACTIONS[faction].clan() == Bloodline.pact(line);
  }

  static final class Scroll extends Item {
    Scroll(Properties p) {
      super(p);
    }

    @Override
    public Component getName(ItemStack stack) {
      var a = art(stack);
      return a == null ? super.getName(stack) : T.tr("Scroll of %s", a.title());
    }

    @Override
    public InteractionResult use(Level level, Player player, InteractionHand hand) {
      if (!(player instanceof ServerPlayer p)) return InteractionResult.SUCCESS;
      var stack = p.getItemInHand(hand);
      var a = art(stack);
      if (a == null) return InteractionResult.FAIL;
      var why = refusal(p, a, -1);
      if (why != null) {
        say(p, why);
        return InteractionResult.FAIL;
      }
      learn(p, a);
      if (!p.isCreative()) stack.shrink(1);
      level.playSound(null, p.blockPosition(), Sounds.get("ui.art_equip"), SoundSource.PLAYERS, 1, .8f);
      say(p, T.tr("§d✦ %s §7learned • Equip it in the Art Library (L)", a.title()));
      return InteractionResult.SUCCESS;
    }

    @Override
    public void appendHoverText(ItemStack stack, Item.TooltipContext ctx, net.minecraft.world.item.component.TooltipDisplay display, Consumer<Component> out, net.minecraft.world.item.TooltipFlag flag) {
      var a = art(stack);
      if (a == null) return;
      int rank = rank(a);
      out.accept(T.tr("§7%s • rank %s", Bloodline.LINES[a.line()].title(), rank));
      out.accept(a.desc());
      out.accept(T.tr("§8Needs: Blood Level %s, standing %s with the clan", levelNeeded(a), STANDING[rank - 1]));
      out.accept(T.tr("§8Costs +50%% energy and a longer cooldown."));
      out.accept(T.tr("§7Use to learn."));
    }
  }
}
