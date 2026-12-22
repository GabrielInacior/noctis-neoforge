package br.noctis;

import static br.noctis.Noctis.*;

import java.util.ArrayList;
import java.util.List;
import net.minecraft.ChatFormatting;
import net.minecraft.network.chat.Component;
import net.minecraft.network.protocol.game.ClientboundSetSubtitleTextPacket;
import net.minecraft.network.protocol.game.ClientboundSetTitleTextPacket;
import net.minecraft.network.protocol.game.ClientboundSetTitlesAnimationPacket;
import net.minecraft.resources.ResourceKey;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.entity.monster.Enemy;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.Items;
import net.minecraft.world.level.Level;
import net.neoforged.neoforge.common.NeoForge;
import net.neoforged.neoforge.event.entity.living.LivingDeathEvent;
import net.neoforged.neoforge.event.entity.player.PlayerEvent;
import net.neoforged.neoforge.event.tick.PlayerTickEvent;

/**
 * The Road of Realms (docs/PROGRESSION_REALMS.md): the one chain that joins Overworld, Nether, Limiar, End and Gehena. Each step has an
 * objective, a recommended Blood Level and a realm; the gates themselves stay where they were (rites, the Pilgrim Key, the Crimson Gate),
 * plus one new one in {@link Gehena#route}: the key is only attuned by someone who has felled a Sovereign of the Limiar. Exploring early
 * is never blocked, the player is only told what is still missing. Also here: the reward of a first crossing and the daily tithe of a realm.
 *
 * <p>Progress is read from what the game already saves ("trials", "wins", "gateStage", "royals"); the only new data is the {@code road}
 * bit field and one {@code tithe_*} number per realm.
 */
final class Road {
  private Road() {}

  /** Bits of the persistent "road" field. */
  static final int BIT_NETHER = 1, BIT_LIMIAR = 2, BIT_END = 4, BIT_GEHENA = 8, BIT_FIRE = 16, BIT_SERAPH = 32;

  record Step(String id, int level, String title, String goal) {}

  /** The chain, in order. */
  static final List<Step> STEPS = List.of(
      new Step("trial", Noctis.TRIALS, T.n("The First Blood"), T.n("Win the Trial of your pact at a Pact Altar.")),
      new Step("nether", Noctis.ELDERS, T.n("The Borrowed Fire"), T.n("Go to the Nether and bring back Blaze Rods: the Eyes of Ender that call a Sovereign are made of them.")),
      new Step("sovereign", Noctis.STAGE_3, T.n("The Country of Wolves"), T.n("Cross the Threshold Mirror into the Limiar and fell a Sovereign at its dais.")),
      new Step("vharn", Noctis.VHARN, T.n("The Cinder Heart"), T.n("Slay Vharn in the Nether and use the Pilgrim Key with his Cinder Heart in your offhand.")),
      new Step("nyx", Noctis.NYX, T.n("The Void Eye"), T.n("Slay Nyx in the End and use the Pilgrim Key with her Void Eye in your offhand.")),
      new Step("gate", Noctis.GEHENA, T.n("The Country of the Night"), T.n("Frame a Crimson Gate with Profane Obsidian, which drinks Mirror Silver from the Limiar, and step into Gehena.")),
      new Step("crown", Noctis.GEHENA_KINGS, T.n("A Broken Dynasty"), T.n("Defeat a King of Gehena at a Pact Altar with the gem of his house.")),
      new Step("seraph", Noctis.SERAPH, T.n("The Hollow Seraph"), T.n("Wake the Seraph in Gehena. The rite also asks for a Spirit Pearl from the Limiar.")));

  static final int TRIAL = 0, NETHER = 1, SOVEREIGN = 2, VHARN = 3, NYX = 4, GATE = 5, CROWN = 6, SERAPH = 7;

  static void init() {
    NeoForge.EVENT_BUS.addListener(PlayerEvent.PlayerChangedDimensionEvent.class, e -> {
      if (e.getEntity() instanceof ServerPlayer p) entered(p, e.getTo());
    });
    NeoForge.EVENT_BUS.addListener(PlayerTickEvent.Post.class, Perf.w("Road.tick", Road::tick));
    NeoForge.EVENT_BUS.addListener(LivingDeathEvent.class, Road::death);
  }

  static boolean bit(ServerPlayer p, int b) {
    return (get(p, "road") & b) != 0;
  }

  static void set(ServerPlayer p, int b) {
    put(p, "road", get(p, "road") | b);
  }

  static boolean done(ServerPlayer p, int step) {
    return switch (step) {
      case TRIAL -> get(p, "trials") != 0 || get(p, "gateStage") >= 2;
      case NETHER -> bit(p, BIT_FIRE) || get(p, "wins") != 0 || get(p, "gateStage") >= 2;
      case SOVEREIGN -> get(p, "wins") != 0 || get(p, "gateStage") >= 2;
      case VHARN -> get(p, "gateStage") >= 2;
      case NYX -> get(p, "gateStage") >= 3;
      case GATE -> bit(p, BIT_GEHENA);
      case CROWN -> get(p, "royals") != 0;
      case SERAPH -> bit(p, BIT_SERAPH);
      default -> true;
    };
  }

  /** The first step not yet done, or -1 at the end of the road (or with no pact). */
  static int current(ServerPlayer p) {
    if (get(p, "path") == 0) return -1;
    for (int i = 0; i < STEPS.size(); i++) if (!done(p, i)) return i;
    return -1;
  }

  /** The realm a step is played in, for the "where" of the guide: null is the Overworld. */
  static ResourceKey<Level> realm(int step) {
    return switch (step) {
      case NETHER, VHARN -> Level.NETHER;
      case SOVEREIGN -> Noctis.REALM;
      case NYX -> Level.END;
      case CROWN, SERAPH -> Gehena.KEY;
      default -> null;
    };
  }

  static Component place(ServerPlayer p, int step) {
    var r = realm(step);
    if (r != null && p.level().dimension() == r) return T.tr("Here");
    if (r == Level.NETHER) return T.tr("The Nether, through a portal of obsidian");
    if (r == Noctis.REALM) return T.tr("The Limiar, through the Mirror");
    if (r == Level.END) return T.tr("The End");
    if (r == Gehena.KEY) return T.tr("Gehena, beyond the Crimson Gate");
    return T.tr("The Overworld");
  }

  /** The line of the current step, with the level it waits for. */
  static Component goal(ServerPlayer p, int step) {
    var s = STEPS.get(step);
    return Web.level(p) < s.level() ? T.tr("%s (at Blood Level %s)", T.tr(s.goal()), s.level()) : T.tr(s.goal());
  }

  static Component title(int step) {
    return T.tr("The Road %s: %s", step + 1, T.tr(STEPS.get(step).title()));
  }

  // ------------------------------------------------------------------ the guide

  /** The road as a step of the guide, or null when there is none. */
  static Guidance.Next next(ServerPlayer p) {
    int i = current(p);
    if (i < 0) return null;
    return new Guidance.Next("road." + STEPS.get(i).id() + (Web.level(p) < STEPS.get(i).level() ? "@" : ""), title(i), goal(p, i), place(p, i), false, 0, 0);
  }

  /** The first chapter of the Journal: every step done, the one in front of the player and today's tithe. */
  static DialogueNet.Chapter chapter(ServerPlayer p) {
    if (get(p, "path") == 0) return null;
    int now = current(p);
    var lines = new ArrayList<Component>();
    lines.add(T.tr("One road joins the realms. Each step opens the next.").withStyle(ChatFormatting.ITALIC));
    for (int i = 0; i < STEPS.size(); i++) {
      if (done(p, i)) lines.add(Component.literal("✔ ").append(T.tr(STEPS.get(i).title())));
      else if (i == now) {
        lines.add(Component.literal("> ").append(goal(p, i)));
        lines.add(T.tr("Where: %s", place(p, i)).withStyle(ChatFormatting.GRAY));
      }
    }
    var realm = Tithe.of(p.level().dimension());
    if (realm != null) lines.add(T.tr("Today's tithe of this realm: %s of %s", Math.min(titheCount(p, realm), realm.goal()), realm.goal()).withStyle(ChatFormatting.GOLD));
    else lines.add(T.tr("Each day the Nether, the Limiar, the End and Gehena pay a tithe to whoever hunts there.").withStyle(ChatFormatting.GRAY));
    var state = now < 0 ? T.tr("The road is walked") : T.tr("Step %s of %s", now + 1, STEPS.size());
    return new DialogueNet.Chapter(0, now < 0 ? 5 : 4, 0, T.tr("The Road of Realms"), state, lines);
  }

  // ------------------------------------------------------------------ first crossings

  /** The bit, the silver and the words of a realm, or null for a dimension that is not on the road. */
  private record Crossing(int bit, String name, String reward, int count, String vampire, String werewolf, String hunter) {}

  private static Crossing crossing(ResourceKey<Level> dim) {
    if (dim == Level.NETHER)
      return new Crossing(BIT_NETHER, T.n("The Nether"), "silver_crown", 2,
          T.n("Fire is the one thing the night cannot make. Take it from them."),
          T.n("No moon here. Take the fire and go back to the pack."),
          T.n("The Order buys its powder here. Take the fire, keep your name."));
    if (dim == Noctis.REALM)
      return new Crossing(BIT_LIMIAR, T.n("The Limiar"), "silver_crown", 3,
          T.n("You are a guest in the wolves' country. The Sovereigns still owe your House an answer."),
          T.n("Home, or the nearest thing to it. The packs are watching what you will take."),
          T.n("The Order's oldest warrant is for the three Sovereigns. Their trophies are the proof."));
    if (dim == Level.END)
      return new Crossing(BIT_END, T.n("The End"), "silver_crown", 4,
          T.n("Nyx keeps what the night forgot. Her eye opens the last lock."),
          T.n("Nothing howls here. Nyx's eye opens the last lock."),
          T.n("Beyond every map of the Order. Nyx's eye opens the last lock."));
    if (dim == Gehena.KEY)
      return new Crossing(BIT_GEHENA, T.n("Gehena"), "silver_regal", 1,
          T.n("Your own country at last. A dynasty stands between you and the throne."),
          T.n("The vampires' own country. Every den here is a wound you can close."),
          T.n("The crusade the Order never dared. Break the dynasties."));
    return null;
  }

  /** Called on every change of dimension: the reward of the first crossing, and what this realm wants of the player. */
  static void entered(ServerPlayer p, ResourceKey<Level> dim) {
    int pact = get(p, "path");
    var c = crossing(dim);
    if (pact < 1 || pact > 3 || c == null || Prologue.active(p)) return;
    boolean first = !bit(p, c.bit);
    if (first) {
      set(p, c.bit);
      var line = T.tr(pact == 1 ? c.vampire : pact == 2 ? c.werewolf : c.hunter);
      p.connection.send(new ClientboundSetTitlesAnimationPacket(12, 70, 24));
      p.connection.send(new ClientboundSetSubtitleTextPacket(line.copy().withColor(0xffe1bc)));
      p.connection.send(new ClientboundSetTitleTextPacket(T.tr(c.name).withColor(Bloodline.HUE[pact])));
      say(p, line.copy().withStyle(ChatFormatting.GOLD));
      var coin = Foundry.item(c.reward);
      for (int i = 0; i < c.count; i++) Foundry.reward(p, coin);
      Web.gainXp(p, Web.need(Web.level(p)) / 5);
      say(p, T.tr("§6First crossing • Blood XP and silver for the journey."));
    }
    int now = current(p);
    if (now < 0) return;
    var s = STEPS.get(now);
    if (realm(now) == dim) say(p, T.tr("§6☄ %s: §f%s", title(now), goal(p, now)));
    else if (first) {
      if (dim == Noctis.REALM && now < SOVEREIGN) say(p, T.tr("§7The Sovereigns ignore anyone below Blood Level %s. Explore, mine Mirror Silver and come back.", Noctis.STAGE_3));
      say(p, T.tr("§6☄ The road still asks: §f%s", goal(p, now)));
    }
    Journals.changed(p);
  }

  // ------------------------------------------------------------------ the tithe

  /** What a realm pays once a day to whoever kills enough of its monsters: the reason to go back. */
  record Tithe(String key, int goal, String... pay) {
    static final Tithe NETHER = new Tithe("nether", 12, "cinnabar", "cinnabar", "cinnabar", "cinnabar", "ichor");
    static final Tithe LIMIAR = new Tithe("limiar", 10, "mirror_silver", "mirror_silver", "spirit_quartz", "spirit_quartz", "spirit_pearl");
    static final Tithe END = new Tithe("end", 12, "eclipse_shard", "blank_rune");
    static final Tithe GEHENA = new Tithe("gehena", 12, "raw_gehenite", "raw_gehenite", "ichor", "ichor", "silver_crown");

    static Tithe of(ResourceKey<Level> dim) {
      return dim == Level.NETHER ? NETHER : dim == Noctis.REALM ? LIMIAR : dim == Level.END ? END : dim == Gehena.KEY ? GEHENA : null;
    }
  }

  /** Kills counted today; a paid tithe reads as the goal plus one. */
  static int titheCount(ServerPlayer p, Tithe t) {
    long today = p.level().getGameTime() / 24000;
    return data(p).getLongOr("tithe_day_" + t.key(), -1) == today ? get(p, "tithe_" + t.key()) : 0;
  }

  /** One monster of the realm the player stands in. */
  static void hunted(ServerPlayer p) {
    var t = Tithe.of(p.level().dimension());
    if (t == null || get(p, "path") == 0) return;
    int n = titheCount(p, t);
    if (n > t.goal()) return;
    n++;
    data(p).putLong("tithe_day_" + t.key(), p.level().getGameTime() / 24000);
    if (n >= t.goal()) {
      for (var id : t.pay()) {
        Item item = Foundry.item(id);
        if (item != Items.AIR) Foundry.reward(p, item);
      }
      n = t.goal() + 1;
      say(p, get(p, "path") == 3 ? T.tr("§6The Order pays the bounty of this realm. Come back tomorrow.") : T.tr("§6The realm pays its tithe. Come back tomorrow."));
    }
    put(p, "tithe_" + t.key(), n);
  }

  private static void death(LivingDeathEvent e) {
    if (e.getEntity() instanceof Enemy && e.getSource().getEntity() instanceof ServerPlayer p) hunted(p);
  }

  // ------------------------------------------------------------------ the tick

  private static void tick(PlayerTickEvent.Post e) {
    if (!(e.getEntity() instanceof ServerPlayer p) || p.tickCount % 40 != 0 || bit(p, BIT_FIRE) || get(p, "path") == 0) return;
    var inv = p.getInventory();
    for (int i = 0; i < inv.getContainerSize(); i++) {
      var s = inv.getItem(i);
      if (s.is(Items.BLAZE_ROD) || s.is(Items.BLAZE_POWDER) || s.is(Items.ENDER_EYE)) {
        set(p, BIT_FIRE);
        return;
      }
    }
  }

  /** The Seraph has fallen to this player (or beside them). */
  static void seraph(ServerPlayer p) {
    set(p, BIT_SERAPH);
  }
}
