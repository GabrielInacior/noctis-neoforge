package br.noctis;

import static br.noctis.Noctis.*;

import net.minecraft.client.CameraType;
import net.minecraft.client.Minecraft;

/**
 * Casts every form through the same path as the form key and photographs the player in third person.
 * -PnoctisShowcase=formcheck. Prints one "NOCTIS FORM" line per form with what the client was told.
 */
final class FormShowcase {
  private static final int FIRST = 90, STEP = 64;

  static void tick(Minecraft mc, int time) {
    mc.options.hideGui = true;
    Showcase.setup(mc, time);
    int k = (time - FIRST) / STEP, t = (time - FIRST) % STEP;
    var forms = Arts.ALL.stream().filter(a -> a.kind() == Arts.Kind.FORM && !a.id().equals("mist_form")).toList();
    if (time < FIRST) return;
    if (k >= forms.size()) {
      mc.stop();
      return;
    }
    var art = forms.get(k);
    int line = art.line() >= 0 ? art.line() : art.pact() == 1 ? Bloodline.VESPER : art.pact() == 2 ? Bloodline.MOONHOWL : Bloodline.DAWN;
    if (t == 0) {
      mc.options.setCameraType(CameraType.THIRD_PERSON_FRONT);
      Showcase.run(mc, p -> {
        put(p, "path", Bloodline.pact(line));
        put(p, "line", line + 1);
        put(p, "blevel", 100);
        put(p, "wins", 7);
        put(p, "trials", 1);
        put(p, "power", 4000);
        for (int n = 1; n < Web.NODES.size(); n++) Web.grant(p, n);
        data(p).remove("cool");
        data(p).remove("lock");
        data(p).putInt("formslot", Arts.ALL.indexOf(art));
        p.setYRot(200);
        p.setXRot(0);
        Forms.cast(p);
      });
    }
    if (t == 46) {
      var m = NoctisClient.mark(mc.player.getId());
      System.out.println("NOCTIS FORM " + art.id() + " line=" + Bloodline.LINES[line].id() + " client="
          + (m == null ? "no mark" : "active=" + m.active() + " stage=" + m.stage() + " line=" + m.line())
          + " invisible=" + mc.player.isInvisible());
      Showcase.shot(mc, "formcheck_" + art.id());
    }
    if (t == 52)
      Showcase.run(mc, p -> {
        Forms.end(p);
        p.removeAllEffects();
      });
  }
}
