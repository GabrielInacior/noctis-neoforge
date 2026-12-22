package br.noctis;

import br.noctis.NemesisData.Rec;
import java.util.ArrayList;
import java.util.List;
import java.util.Random;
import net.minecraft.client.CameraType;
import net.minecraft.client.Minecraft;
import net.minecraft.core.BlockPos;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.effect.MobEffects;
import net.minecraft.world.entity.Mob;

/**
 * Photographs the composed Nemesis bodies one by one beside what the game says of each (docs/NEMESIS.md section 13):
 * -PnoctisShowcase=looks. Shots are run/screenshots/showcase_look_*.png, the descriptions are printed as "NOCTIS LOOK id|..." lines;
 * {@code tools/nemesis_gallery.py} puts them together. Never shipped.
 */
final class LookShowcase {
  private record Step(int delay, Runnable run) {}

  private static final List<Step> STEPS = new ArrayList<>();
  private static int at = 0, idle = 0;
  private static boolean built;
  private static Mob body;
  private static Rec rec;

  static void tick(Minecraft mc, int time) {
    if (!built) {
      built = true;
      build(mc);
    }
    if (time < 40 || mc.getOverlay() != null) return;
    if (at >= STEPS.size()) {
      mc.stop();
      return;
    }
    if (++idle < STEPS.get(at).delay) return;
    idle = 0;
    STEPS.get(at++).run.run();
  }

  private static void after(int wait, Runnable run) {
    STEPS.add(new Step(wait, run));
  }

  private static void server(Minecraft mc, int wait, java.util.function.Consumer<ServerPlayer> task) {
    after(wait, () -> Showcase.run(mc, task));
  }

  private static void cmd(ServerPlayer p, String c) {
    var s = p.level().getServer();
    s.getCommands().performPrefixedCommand(s.createCommandSourceStack(), c);
  }

  private static void clear(ServerPlayer p) {
    if (body != null && !body.isRemoved()) {
      NemesisBody.LIVE.remove(body.getUUID());
      body.discard();
    }
    body = null;
  }

  /** One to photograph: its faction, rank, weapon and style, the scar sites, trophies, traits and epithet. */
  private record Case(String id, int faction, int rank, int weapon, int style, int scars, int trophies, int traits, int epithet, int kills, float yaw) {}

  private static void stand(ServerPlayer p, Case c) {
    clear(p);
    var l = p.level();
    var d = Nemesis.data(l.getServer());
    d.reset();
    var n = Nemesis.create(d, c.faction, c.rank, 0, new Random(c.id.hashCode() * 31L + 4));
    n.weapon = c.weapon;
    for (int i = 0; i < 600 && NemesisPersona.of(n).style() != c.style; i++) n.seed += 7919;
    n.scarMask = c.scars;
    n.scars = Integer.bitCount(c.scars);
    n.traits = c.traits;
    n.trophies.clear();
    for (int i = 0; i < c.trophies; i++) n.trophies.add("trophy " + i);
    n.epithet = NemesisData.Epithet.of(c.epithet);
    n.epithetArg = "Aldric";
    n.kills = c.kills;
    var m = NemesisBody.spawn(l, n, new BlockPos(0, -60, 5));
    if (m == null) return;
    m.setNoAi(true);
    m.setSilent(true);
    m.setCustomName(NemesisBody.title(n));
    m.snapTo(.5, -60, 5.2, c.yaw, 0);
    m.setYHeadRot(c.yaw);
    m.setYBodyRot(c.yaw);
    NemesisBody.live(m).parleyed = true;
    body = m;
    rec = n;
    var p2 = NemesisPersona.of(n);
    var look = NemesisLook.read(NemesisBody.look(m.getCustomName()));
    var pieces = new StringBuilder();
    for (var piece : NemesisLook.compose(look).pieces()) pieces.append(piece.part()).append(' ');
    System.out.println("NOCTIS PIECES " + c.id + " " + pieces);
    var marks = new StringBuilder();
    for (int i = 0; i < NemesisPersona.SITES; i++) if ((c.scars & 1 << i) != 0) marks.append(marks.length() > 0 ? ", " : "").append(NemesisPersona.SITE_TEXT[i]);
    var tr = new StringBuilder();
    for (int t : NemesisTraits.of(c.traits)) tr.append(tr.length() > 0 ? ", " : "").append(NemesisTraits.POOL[n.bloc()][t].name());
    System.out.println("NOCTIS LOOK " + c.id + "|" + NemesisTraits.RANKS[n.bloc()][c.rank - 1] + " " + n.name + " (" + Denizens.FACTIONS[c.faction].title().getString() + ", " + (look.female() ? "woman" : "man") + ")"
        + "|" + NemesisPersona.WEAPONS[n.bloc()][p2.weapon()]
        + "|" + NemesisPersona.STYLES[0][p2.style()] + ", " + NemesisArc.of(n).label
        + "|" + marks
        + "|" + (c.trophies > 0 ? c.trophies + " trophies" : "") + (c.kills > 0 ? ", brand" : "") + (c.epithet > 0 ? ", " + NemesisData.Epithet.of(c.epithet).name().toLowerCase() : "") + (tr.length() > 0 ? ", " + tr : ""));
  }

  private static net.minecraft.world.entity.Entity speaker;

  private static void voice(ServerPlayer p, String slug) {
    clear(p);
    if (speaker != null) speaker.discard();
    var l = p.level();
    var at = new BlockPos(0, -60, 5);
    String who;
    if (slug.equals("wenna")) {
      var m = net.minecraft.world.entity.EntityType.WANDERING_TRADER.spawn(l, at, net.minecraft.world.entity.EntitySpawnReason.COMMAND);
      m.setNoAi(true);
      m.setCustomName(T.tr("\u00a7eWenna Sallow, Lamp-Warden").copy().withStyle(s -> s.withInsertion(CastLook.INSERT + slug)));
      speaker = m;
      who = "Wenna Sallow";
    } else {
      int f = 0, role = 0;
      for (int i = 0; i < Denizens.FACTIONS.length; i++) {
        var row = Dialogue.RESIDENTS.get(Denizens.FACTIONS[i].id());
        for (int r = 0; row != null && r < row.length; r++)
          if (row[r].equals(slug)) {
            f = i;
            role = r;
          }
      }
      var d = Denizens.DENIZEN.get().spawn(l, at, net.minecraft.world.entity.EntitySpawnReason.COMMAND);
      d.setup(f, role, 2);
      d.setNoAi(true);
      Dialogue.cast(d, slug);
      speaker = d;
      who = Dialogue.characterName(slug).getString();
    }
    speaker.setSilent(true);
    speaker.snapTo(.5, -60, 5.2, 154, 0);
    speaker.setYHeadRot(154);
    speaker.setYBodyRot(154);
    System.out.println("NOCTIS VOICE " + slug + "|" + who);
  }

  private static void shot(Minecraft mc, int wait, String id) {
    after(Math.max(1, wait - 2), () -> mc.getToastManager().clear());
    after(2, () -> Showcase.shot(mc, "look_" + id));
  }

  private static void photo(Minecraft mc, Case c) {
    server(mc, 2, p -> stand(p, c));
    shot(mc, 16, c.id);
  }

  private static int bit(int... b) {
    int m = 0;
    for (int i : b) m |= 1 << i;
    return m;
  }

  private static void build(Minecraft mc) {
    server(mc, 1, p -> {
      NemesisBody.encounters = false;
      NemesisLife.enabled = false;
      cmd(p, "gamerule advance_time false");
      cmd(p, "gamerule spawn_mobs false");
      cmd(p, "gamerule spawn_wandering_traders false");
      cmd(p, "time set 6000");
      cmd(p, "weather clear");
      cmd(p, "difficulty easy");
      cmd(p, "fill -8 -60 8 8 -52 8 minecraft:light_gray_concrete");
      cmd(p, "fill -8 -61 -2 8 -61 7 minecraft:polished_andesite");
      cmd(p, "kill @e[type=!player]");
      p.setGameMode(net.minecraft.world.level.GameType.SPECTATOR);
      p.teleportTo(p.level(), .5, -60.3, .0, java.util.Set.of(), 0, 3, true);
      p.addEffect(new MobEffectInstance(MobEffects.NIGHT_VISION, 100000, 0, false, false));
    });
    after(40, () -> {
      mc.options.setCameraType(CameraType.FIRST_PERSON);
      mc.options.hideGui = true;
      mc.options.fov().set(30);
    });
    int[][] factions = {{0, 3, 4, 5}, {1, 6, 8}, {2, 7}};
    int[] ranks = {1, 2, 3, 4, 5, 6, 2, 4, 3, 5};
    int[] styles = {0, 1, 2, 3, 4, 5, 0, 5, 1, 2};
    int[] scars = {0, bit(0), bit(1), bit(5), bit(6), bit(7), bit(4), bit(2, 3), 0, bit(1, 4)};
    int[] trophies = {0, 0, 2, 0, 3, 0, 4, 0, 0, 7};
    int[] epithets = {0, 0, 0, 3, 0, 4, 2, 5, 6, 0};
    int[][] traits = {
      {0, 0, bit(5), 0, 0, 0, 0, bit(11), 0, bit(0)},
      {0, bit(0), bit(2), bit(11), bit(3), bit(2), 0, bit(11), 0, bit(0)},
      {bit(0), bit(3), bit(7), bit(8), bit(9), bit(2), bit(1), bit(4), bit(11), bit(6)}
    };
    for (int b = 0; b < 3; b++)
      for (int w = 0; w < 10; w++)
        photo(mc, new Case("w" + b + "_" + w, factions[b][w % factions[b].length], ranks[w], w, styles[w], scars[w], trophies[w], traits[b][w], epithets[w], w == 6 ? 2 : 0, 154));
    // every mark at once, front and back
    for (int b = 0; b < 3; b++) {
      var all = new Case("all" + b, factions[b][0], 4, b == 2 ? 3 : 0, 0, 0xff, 7, b == 2 ? bit(8, 9) : b == 1 ? bit(11) : bit(5), 4, 3, 180);
      photo(mc, all);
      photo(mc, new Case("back" + b, factions[b][1], 6, b == 2 ? 4 : 3, 1, 0, 2, b == 2 ? bit(7) : bit(2), 5, 0, 20));
    }
    // the blows, caught half way, one of each grip
    int[][] swings = {{0, 0}, {0, 3}, {1, 0}, {1, 4}, {2, 2}, {0, 6}, {1, 7}, {2, 0}};
    for (var s : swings) {
      var c = new Case("hit" + s[0] + "_" + s[1], factions[s[0]][0], 3, s[1], 0, 0, 0, 0, 0, 0, 112);
      server(mc, 2, p -> stand(p, c));
      after(14, () -> {});
      server(mc, 1, p -> {
        if (body != null) body.swing(net.minecraft.world.InteractionHand.MAIN_HAND, true);
      });
      shot(mc, 4, c.id);
    }
    // the named voices of the story, each in the body the game gives it
    for (var slug : CastLook.voices()) {
      server(mc, 2, p -> voice(p, slug));
      shot(mc, 14, "voice_" + slug);
    }
    // the dossier portrait shows the same body
    server(mc, 5, p -> {
      if (speaker != null) speaker.discard();
      p.setGameMode(net.minecraft.world.level.GameType.CREATIVE);
      NemesisShowcase.history(p);
      for (var r : Nemesis.data(p.level().getServer()).fac[0]) Nemesis.know(r, p.getUUID(), 3);
    });
    after(10, () -> {
      mc.options.hideGui = false;
      mc.options.guiScale().set(3);
      mc.resizeGui();
    });
    after(10, () -> net.minecraft.client.KeyMapping.click(NemesisClient.CLANS.getKey()));
    shot(mc, 50, "screen_order");
    after(5, () -> {
      if (mc.screen instanceof ClansScreen s) s.show(1, true);
    });
    shot(mc, 40, "screen_file");
    server(mc, 5, LookShowcase::clear);
  }
}
