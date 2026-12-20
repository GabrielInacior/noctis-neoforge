package br.noctis;

import static br.noctis.Noctis.*;

import java.util.ArrayList;
import java.util.Comparator;
import net.minecraft.client.Minecraft;
import net.minecraft.world.level.GameType;

/**
 * The Blood Web screen at several Blood Levels for one build, with a plausible walk (the pact core and a few favoured
 * spokes first). -PnoctisShowcase=webrpg (options.txt decides the language). Shots: run/screenshots/showcase_webrpg_*.png.
 * Never shipped.
 */
final class WebShowcase {
  static final int[] LEVELS = {1, 15, 40, 90};
  static final int STEP = 70;

  /** A walk that a person might make: talents, powers and arts first, then the favoured spokes by ring. */
  static void walk(net.minecraft.server.level.ServerPlayer p, int favourA, int favourB) {
    var ids = new ArrayList<Integer>();
    for (int i = 1; i < Web.NODES.size(); i++) ids.add(i);
    ids.sort(Comparator.comparingInt((Integer id) -> {
      var n = Web.NODES.get(id);
      boolean core = n.kind() == Web.Kind.TALENT || n.kind() == Web.Kind.ACTIVE || n.kind() == Web.Kind.ART;
      boolean fav = n.spoke() == favourA || n.spoke() == favourB;
      return (core ? 0 : fav ? 1000 : 5000) + (int) (n.ring() * 10) + (n.kind() == Web.Kind.NOTABLE ? -25 : 0);
    }).thenComparingInt(id -> id));
    boolean more = true;
    while (more && Web.points(p) > 0) {
      more = false;
      for (int id : ids)
        if (Web.take(p, id)) {
          more = true;
          break;
        }
    }
  }

  static void tick(Minecraft mc, int time) {
    mc.options.hideGui = false;
    int k = (time - 20) / STEP, at = (time - 20) % STEP;
    if (time < 20 || k >= LEVELS.length + 1) {
      if (time > 20 + STEP * (LEVELS.length + 1)) mc.stop();
      return;
    }
    if (k == LEVELS.length) {
      // a pact with no bloodline: nothing to show but the gate to it
      if (at == 0) Showcase.run(mc, p -> { put(p, "line", 0); Web.sync(p); });
      if (at == 12) mc.setScreen(new WebScreen());
      if (at == 40) Showcase.shot(mc, "webrpg_noline");
      if (at == 44) mc.setScreen(null);
      return;
    }
    int level = LEVELS[k];
    if (at == 0)
      Showcase.run(mc, p -> {
        p.setGameMode(GameType.CREATIVE);
        put(p, "path", 1);
        put(p, "line", 1);
        put(p, "blevel", level);
        data(p).remove("web");
        Web.reset(p);
        walk(p, 1, 4);
        Web.sync(p);
        Arts.sync(p);
      });
    if (at == 14) {
      var s = new WebScreen();
      mc.setScreen(s);
    }
    if (at == 16 && mc.screen instanceof WebScreen s) s.fitMap();
    if (at >= 14) mc.getToastManager().clear();
    if (at == 40) Showcase.shot(mc, "webrpg_L" + level);
    if (level == 15) {
      if (at == 42 && mc.screen instanceof WebScreen s) s.summary = true;
      if (at == 55) Showcase.shot(mc, "webrpg_L15_build");
      if (at == 56 && mc.screen instanceof WebScreen s) { s.summary = false; s.cycleFilter(1); s.cycleFilter(1); s.cycleFilter(1); }
      if (at == 66) Showcase.shot(mc, "webrpg_L15_filter");
    }
    if (level == 40 || level == 1) {
      if (at == 42 && mc.screen instanceof WebScreen s) { s.zoom = 1.6; s.press(2); }
      if (at == 60) Showcase.shot(mc, "webrpg_L" + level + "_close");
    }
    if (at == STEP - 2) mc.setScreen(null);
  }
}
