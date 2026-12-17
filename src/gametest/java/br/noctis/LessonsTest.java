package br.noctis;

import static br.noctis.Noctis.*;

import br.noctis.Denizens.Denizen;
import io.netty.buffer.Unpooled;
import java.util.ArrayList;
import java.util.List;
import net.minecraft.core.component.DataComponents;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.network.FriendlyByteBuf;
import net.minecraft.network.chat.Component;
import net.minecraft.network.chat.contents.TranslatableContents;
import net.minecraft.resources.Identifier;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.util.ProblemReporter;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.InteractionResult;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.storage.TagValueInput;
import net.minecraft.world.level.storage.TagValueOutput;
import net.neoforged.neoforge.common.NeoForge;
import net.neoforged.neoforge.event.entity.player.PlayerEvent;

/**
 * Foreign arts (Lessons.java): the scroll item, what a scholar offers and why not, reading a scroll, binding and casting the art
 * at its foreign price, that the lesson survives a save and the death copy, what a respec and the Elixir do to it, and that quests
 * pay the arts they promise.
 */
final class LessonsTest {
  private LessonsTest() {}

  static int checks;
  static final List<String> FAILED = new ArrayList<>();
  static final org.slf4j.Logger LOG = org.slf4j.LoggerFactory.getLogger("noctis");

  static void check(boolean ok, String message) {
    checks++;
    if (!ok) {
      FAILED.add(message);
      LOG.error("[LessonsTest] FAILED: {}", message);
    }
  }

  static Arts.Art art(String id) {
    return Arts.ALL.get(Arts.index(id));
  }

  /** A survival Vesper vampire with nothing learned, at the given Blood Level. */
  static ServerPlayer student(GameTestHelper test, int level) {
    var p = NpcBrainTest.survivor(test); // the plain mock player is always creative, and creative reads for free
    p.getAbilities().instabuild = false;
    p.getInventory().clearContent();
    p.getPersistentData().remove("noctis");
    put(p, "path", 1);
    put(p, "line", Bloodline.VESPER + 1);
    put(p, "blevel", level);
    return p;
  }

  /** Sets the standing of a player with a bloodline to an exact number. */
  static void standing(ServerPlayer p, int line, int value) {
    String key = "oath_" + Bloodline.LINES[line].id();
    put(p, key, 0);
    put(p, key, value - OathStanding.standing(p, line));
  }

  static String key(Component c) {
    return c == null ? "none" : c.getContents() instanceof TranslatableContents t ? t.getKey() : c.getString();
  }

  static boolean offered(Denizen d, ServerPlayer p, Arts.Art a) {
    return Lessons.offers(d, p).stream().anyMatch(o -> Lessons.art(o.getResult()) == a);
  }

  static InteractionResult read(ServerPlayer p, Arts.Art a) {
    p.setItemInHand(InteractionHand.MAIN_HAND, Lessons.scroll(a));
    return p.getMainHandItem().use(p.level(), p, InteractionHand.MAIN_HAND);
  }

  static int scrolls(ServerPlayer p, Arts.Art a) {
    int n = 0;
    for (int i = 0; i < p.getInventory().getContainerSize(); i++) if (Lessons.art(p.getInventory().getItem(i)) == a) n++;
    return n;
  }

  static void run(GameTestHelper test) {
    checks = 0;
    FAILED.clear();
    var bodies = new ArrayList<Denizen>();
    try {
      registration();
      offers(test, bodies);
      learning(test);
      casting(test);
      persistence(test);
      quests(test);
    } catch (RuntimeException e) {
      check(false, "The lessons test threw " + e);
      LOG.error("[LessonsTest] exception", e);
    } finally {
      for (var d : bodies) d.discard();
    }
    LOG.info("[LessonsTest] {} checks, {} failed", checks, FAILED.size());
    test.assertTrue(FAILED.isEmpty(), FAILED.size() + " lessons checks failed, first: " + (FAILED.isEmpty() ? "" : FAILED.getFirst()));
  }

  static void registration() {
    var id = Identifier.fromNamespaceAndPath("noctis", Lessons.SCROLL);
    check(BuiltInRegistries.ITEM.containsKey(id), "noctis:art_scroll is registered");
    for (String path : new String[] {"items/art_scroll.json", "models/item/art_scroll.json", "textures/item/art_scroll.png",
        "textures/item/art_scroll_vampire.png", "textures/item/art_scroll_wolf.png", "textures/item/art_scroll_hunter.png"})
      check(Lessons.class.getResource("/assets/noctis/" + path) != null, "The scroll has " + path);
    int teachable = 0;
    for (var a : Arts.ALL) {
      if (!Lessons.teachable(a)) continue;
      teachable++;
      var s = Lessons.scroll(a);
      check(Lessons.art(s) == a, "A scroll remembers its art: " + a.id());
      check(Lessons.PACT_KEY[a.pact()].equals(s.get(DataComponents.CUSTOM_MODEL_DATA).getString(0)), "A scroll wears the icon of its art's pact: " + a.id());
      check(s.getMaxStackSize() == 1, "Scrolls do not stack");
      check(key(s.getHoverName()).equals(T.key("Scroll of %s")), "A scroll is named after its art");
    }
    check(teachable > 100, "Every bloodline has arts to teach: " + teachable);
    for (var spell : Spellcraft.ALL)
      if (spell.shape() == Spellcraft.Shape.FORM) check(!Lessons.teachable(art(spell.id())), "A great form is never taught: " + spell.id());
    check(!Lessons.teachable(art("crimson_nova")), "A pact's shared art is not sold as a scroll");
    var item = Foundry.item(Lessons.SCROLL);
    check(CreativeTabs.of(Lessons.SCROLL, item) == CreativeTabs.Kind.SCROLLS && CreativeTabs.Kind.SCROLLS.tab == CreativeTabs.Tab.MAIN, "Scrolls live in the main Noctis tab");
    var listed = CreativeTabs.stacks(CreativeTabs.Kind.SCROLLS);
    check(listed.size() == teachable && listed.stream().allMatch(s -> Lessons.art(s) != null), "The tab lists one scroll per teachable art: " + listed.size());
  }

  static void offers(GameTestHelper test, List<Denizen> bodies) {
    var p = student(test, 12);
    var bolt = art("blood_bolt"); // Lilin, rank 1: standing 10, Blood Level 13
    int lilin = Bloodline.LILIN;
    var scholar = Denizens.spawn(test.getLevel(), p.blockPosition(), 3, 3, 1); // Court of Thorns, whose patron line is Lilin
    bodies.add(scholar);
    scholar.setNoAi(true);
    standing(p, lilin, 40);
    check(!offered(scholar, p, bolt), "Below the Blood Level nothing is offered");
    check(key(Lessons.refusal(p, bolt, 9)).equals(T.key("§7Your blood is too young for it: Blood Level %s needed.")), "The refusal names the Blood Level");
    var said = Lessons.explain(scholar, p, 0);
    check(said.size() == 2 && key(said.get(0)).equals(T.key("%s §7• “I will not teach you %s yet.”")) && key(said.get(1)).equals(T.key("§7Your blood is too young for it: Blood Level %s needed.")), "The scholar says which art and why: " + said);
    put(p, "blevel", 13);
    standing(p, lilin, 9);
    check(!offered(scholar, p, bolt), "One point of standing short, nothing is offered");
    said = Lessons.explain(scholar, p, 0);
    check(said.size() == 2 && key(said.get(1)).equals(T.key("§7%s does not trust you enough: standing %s of %s needed.")), "The scholar explains the standing: " + said);
    standing(p, lilin, 10);
    check(offered(scholar, p, bolt), "At the standing and the level the lesson is offered");
    check(Lessons.offers(scholar, p).stream().allMatch(o -> Bloodline.pact(Lessons.art(o.getResult()).line()) == 1 && Lessons.art(o.getResult()).line() == lilin), "A house with a patron line teaches that line only");

    // the teacher's rank: one above their own
    put(p, "blevel", 100);
    standing(p, lilin, 100);
    check(Lessons.offers(scholar, p).stream().allMatch(o -> Lessons.rank(Lessons.art(o.getResult())) <= 2), "A rank 1 scholar teaches up to rank 2");
    var senior = Denizens.spawn(test.getLevel(), p.blockPosition(), 3, 3, 4);
    bodies.add(senior);
    senior.setNoAi(true);
    var all = Lessons.offers(senior, p);
    check(all.stream().anyMatch(o -> Lessons.rank(Lessons.art(o.getResult())) == 5), "A rank 4 scholar teaches the highest rank");
    check(all.stream().noneMatch(o -> !Lessons.teachable(Lessons.art(o.getResult()))), "No scholar sells a great form");
    for (var o : all) {
      var cost = o.getCostA();
      check(cost.getCount() > 0 && cost.getCount() <= cost.getMaxStackSize() && o.getCostB().getCount() <= 64, "Every price fits in a payment slot: " + Lessons.art(o.getResult()).id() + " " + cost);
    }

    // other residents, the player's own house, a player with no school
    var smith = Denizens.spawn(test.getLevel(), p.blockPosition(), 3, 1, 4);
    bodies.add(smith);
    smith.setNoAi(true);
    check(Lessons.offers(smith, p).isEmpty(), "Only scholars teach");
    var own = Denizens.spawn(test.getLevel(), p.blockPosition(), 0, 3, 4);
    bodies.add(own);
    own.setNoAi(true);
    check(Lessons.offers(own, p).isEmpty(), "A scholar of the player's own house has nothing foreign to sell");
    said = Lessons.explain(own, p, 0);
    check(said.size() == 1 && key(said.get(0)).equals(T.key("%s §7• “My house teaches its own blood, and that blood is already yours. Seek a scholar of another house for foreign arts.”")), "and says so");
    put(p, "line", 0);
    check(Lessons.offers(senior, p).isEmpty() && key(Lessons.refusal(p, bolt, 9)).equals(T.key("§7Swear an Oath first: blood with no school cannot hold a foreign art.")), "Without an Oath nothing is taught");
    put(p, "line", Bloodline.VESPER + 1);

    // through the real trading path, then again for another customer of the same scholar
    scholar.trade(p);
    check(scholar.getTradingPlayer() == p, "The scholar trades with the student");
    var wares = scholar.getOffers();
    int here = Lessons.offers(scholar, p).size();
    check(here > 0 && wares.stream().filter(Lessons::isScroll).count() == here && Lessons.isScroll(wares.get(0)), "The lessons are at the top of the scholar's wares: " + here);
    scholar.setTradingPlayer(null);
    scholar.trade(p);
    check(scholar.getOffers().stream().filter(Lessons::isScroll).count() == here, "Opening the trade twice does not duplicate the lessons");
    scholar.setTradingPlayer(null);
    var other = student(test, 100);
    put(other, "line", lilin + 1);
    scholar.trade(other);
    check(scholar.getOffers().stream().noneMatch(Lessons::isScroll), "The next customer, who is Lilin, is not shown the last one's lessons");
    scholar.setTradingPlayer(null);

    // everything known
    for (var a : Arts.ALL) if (a.line() == lilin && Lessons.teachable(a)) Lessons.learn(p, a);
    said = Lessons.explain(senior, p, 0);
    check(Lessons.offers(senior, p).isEmpty() && said.size() == 1 && key(said.get(0)).equals(T.key("%s §7• “There is no art of mine that you do not already know.”")), "A student who knows it all is told so");
  }

  static void learning(GameTestHelper test) {
    var p = student(test, 13);
    var bolt = art("blood_bolt");
    int lilin = Bloodline.LILIN, index = Arts.index("blood_bolt");
    check(!Arts.unlocked(p, bolt), "A foreign art is closed before the lesson");
    Arts.equip(p, 0, index);
    check(Arts.slot(p, 0) == -1, "and cannot be bound");

    standing(p, lilin, 9);
    check(read(p, bolt) == InteractionResult.FAIL && !Lessons.knows(p, bolt) && p.getMainHandItem().getCount() == 1, "Reading without the standing teaches nothing and keeps the scroll");
    standing(p, lilin, 10);
    put(p, "blevel", 12);
    check(read(p, bolt) == InteractionResult.FAIL && !Lessons.knows(p, bolt), "Reading without the Blood Level teaches nothing");
    put(p, "blevel", 13);
    check(read(p, bolt) instanceof InteractionResult.Success && Lessons.knows(p, bolt) && p.getMainHandItem().isEmpty(), "Reading teaches the art and uses up the scroll");
    check(read(p, bolt) == InteractionResult.FAIL && p.getMainHandItem().getCount() == 1, "An art already known is not read again");
    check(read(p, art("riposte")) == InteractionResult.FAIL, "An art of the player's own blood cannot be read as a foreign one");
    check(read(p, art("lilith_ascendant")) == InteractionResult.FAIL, "A great form cannot be read at all");

    check(Arts.unlocked(p, bolt), "The art is open after the lesson");
    Arts.equip(p, 2, index);
    check(Arts.slot(p, 2) == index, "and can be bound to a slot");
    Arts.modify(p, index, 1);
    check(data(p).getIntOr("mod.blood_bolt", -1) == 1, "and takes a modifier like any other");

    var buf = new FriendlyByteBuf(Unpooled.buffer());
    Arts.Sync.CODEC.encode(buf, new Arts.Sync(new int[] {index, -1, -1, -1, -1}, 13, 0, new int[0], -1, new int[0], Lessons.indices(p)));
    var back = Arts.Sync.CODEC.decode(buf);
    check(back.taught().length == 1 && back.taught()[0] == index && !buf.isReadable(), "The client is told which arts were taught");
    buf.release();

    // another pact's art works the same way
    var hide = art("ice_hide"); // Frostfang, rank 2
    put(p, "blevel", 100);
    standing(p, hide.line(), 25);
    check(read(p, hide) instanceof InteractionResult.Success && Arts.unlocked(p, hide), "A vampire can learn a werewolf art with that clan's trust");

    // a creative player reads without earning it, but still needs a school
    var c = test.makeMockServerPlayerInLevel();
    c.getPersistentData().remove("noctis");
    put(c, "path", 1);
    put(c, "line", Bloodline.VESPER + 1);
    check(read(c, art("vesper_guard")) == InteractionResult.FAIL, "Creative does not make an own art foreign");
    check(read(c, hide) instanceof InteractionResult.Success && Lessons.knows(c, hide), "Creative skips standing and Blood Level");
  }

  static void casting(GameTestHelper test) {
    var p = student(test, 100);
    var ward = art("sigil_ward"); // Lilin, cast on oneself: 14 energy, 20 seconds
    int index = Arts.index("sigil_ward");
    check(ward.cost() == 14 && ward.cooldown() == 20, "The numbers this test is written for");
    standing(p, Bloodline.LILIN, 100);
    Lessons.learn(p, ward);
    Arts.equip(p, 0, index);
    check(Arts.cost(p, ward) == 21, "A foreign art costs 50% more energy: " + Arts.cost(p, ward));
    check(Arts.cooldown(p, ward) == 27, "and takes 35% longer to recover: " + Arts.cooldown(p, ward));

    put(p, "power", 20);
    Powers.cast(p, 0);
    check(get(p, "power") == 20 && !active(p, "cast0"), "20 energy is enough for the art at home and not for a foreigner");
    put(p, "power", 60);
    Powers.cast(p, 0);
    check(get(p, "power") == 39, "The cast takes 21 energy, took " + (60 - get(p, "power")));
    long wait = data(p).getLongOr("cast0", 0) - now(p);
    check(wait == 540, "The slot waits 27 seconds, waits " + wait + " ticks");
    check(p.getAbsorptionAmount() >= 0 && Mastery.xp(p, "sigil_ward") == 1, "The art earns mastery like any other");

    var lilin = student(test, 100);
    put(lilin, "line", Bloodline.LILIN + 1);
    check(Arts.cost(lilin, ward) == 14 && Arts.cooldown(lilin, ward) == 20, "The same art costs its own bloodline the printed price");
    check(Arts.cost(p, art("crimson_nova")) == 18 && Arts.cooldown(p, art("crimson_nova")) == 12, "A shared pact art is not foreign");
    check(Arts.cost(p, art("riposte")) == 10, "The player's own bloodline art is not foreign");
  }

  static void persistence(GameTestHelper test) {
    var l = test.getLevel();
    var p = student(test, 100);
    var bolt = art("blood_bolt");
    int index = Arts.index("blood_bolt");
    Lessons.learn(p, bolt);
    Lessons.learn(p, art("sigil_ward"));
    Arts.equip(p, 3, index);

    // relog: the player's own save data, read back into a new body
    var out = TagValueOutput.createWithContext(ProblemReporter.DISCARDING, l.registryAccess());
    p.saveWithoutId(out);
    var again = test.makeMockServerPlayerInLevel();
    again.getPersistentData().remove("noctis");
    again.load(TagValueInput.create(ProblemReporter.DISCARDING, l.registryAccess(), out.buildResult()));
    check(Lessons.taught(again).equals(java.util.Set.of("blood_bolt", "sigil_ward")), "The lessons survive a save and load: " + Lessons.taught(again));
    check(Arts.slot(again, 3) == index && Arts.unlocked(again, bolt), "and so does the slot it was bound to");

    // death: the clone event the game fires for the new body
    var reborn = test.makeMockServerPlayerInLevel();
    reborn.getPersistentData().remove("noctis");
    NeoForge.EVENT_BUS.post(new PlayerEvent.Clone(reborn, p, true));
    check(Lessons.taught(reborn).equals(java.util.Set.of("blood_bolt", "sigil_ward")), "The lessons survive death: " + Lessons.taught(reborn));
    check(Arts.slot(reborn, 3) == index, "and so does the binding");

    // a respec refunds the Blood Web and nothing else; the Elixir erases the pact and the lessons with it
    Web.reset(p);
    check(Lessons.knows(p, bolt) && Arts.slot(p, 3) == index, "A respec of the Blood Web keeps the lessons");
    var elixir = relics.get(4).get();
    p.setItemInHand(InteractionHand.MAIN_HAND, elixir.getDefaultInstance());
    p.setShiftKeyDown(true);
    elixir.use(l, p, InteractionHand.MAIN_HAND);
    p.setShiftKeyDown(false);
    check(get(p, "path") == 0 && Lessons.taught(p).isEmpty() && Arts.slot(p, 3) == -1, "The Elixir of Oblivion erases the lessons with the pact");
  }

  static void quests(GameTestHelper test) {
    var s = test.getLevel().getServer();
    var p = student(test, 5);
    var b = Quests.book(s, p);
    b.flags.clear();
    var chain = art("crimson_chain");
    standing(p, chain.line(), 0);
    Quests.teach(p, b, chain.id());
    check(!Lessons.knows(p, chain) && scrolls(p, chain) == 1, "A quest that owes a foreign art to a student who is not ready pays it as a scroll");
    check(b.flags.stream().noneMatch(f -> f.startsWith("art_owed:")), "and records no debt");

    p.getInventory().clearContent();
    put(p, "blevel", 100);
    standing(p, chain.line(), 100);
    Quests.teach(p, b, chain.id());
    check(Lessons.knows(p, chain) && scrolls(p, chain) == 0, "A student who is ready is taught on the spot");

    var own = art("masquerade");
    check(!Arts.unlocked(p, own), "An own art not yet taken in the Blood Web");
    Quests.teach(p, b, own.id());
    check(Lessons.knows(p, own) && Arts.unlocked(p, own) && scrolls(p, own) == 0 && Arts.cost(p, own) == own.cost(), "A lesson in an own art opens it at its normal price, and hands out no scroll");

    var horn = art("war_horn");
    put(p, "blevel", 1);
    b.flags.add("art_owed:war_horn");
    check(Quests.payOwed(p, b) == 1 && scrolls(p, horn) == 1 && !b.flags.contains("art_owed:war_horn"), "A debt recorded before scrolls existed is paid with the scroll");
    check(Quests.payOwed(p, b) == 0 && scrolls(p, horn) == 1, "and paid once");
    QuestData.of(s).books.remove(p.getUUID());
    p.getInventory().clearContent();
  }
}
