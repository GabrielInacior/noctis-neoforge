package br.noctis;

import java.util.ArrayList;
import java.util.List;
import net.minecraft.client.Minecraft;
import net.minecraft.server.level.ServerPlayer;

/**
 * The discovery title of a named place (docs/PLACE_NAMES.md): the player is walked into a castle of the night courts, a
 * hamlet, a barrow of the dead and a pack camp, each named by the registry from the world seed, and the title is photographed
 * a moment after it appears, in English and in Brazilian Portuguese. -PnoctisShowcase=places. Every shot is
 * run/screenshots/showcase_places_*.png. Never shipped.
 */
final class PlacesShowcase {
  private record Step(int delay, Runnable run) {}

  private static final List<Step> STEPS = new ArrayList<>();
  private static int at = 0, idle = 0;
  private static boolean built;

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

  private static void shot(Minecraft mc, int wait, String id) {
    after(wait, () -> {
      System.out.println("NOCTIS PLACES " + id);
      Showcase.shot(mc, "places_" + id);
    });
  }

  private static void language(Minecraft mc, int wait, String code) {
    after(wait, () -> {
      mc.getLanguageManager().setSelected(code);
      mc.options.languageCode = code;
      mc.reloadResourcePacks();
    });
  }

  /** A named place at an offset from where the player stands; the player walks to its edge and the registry's discovery runs. */
  private static void visit(Minecraft mc, int wait, String sid, int index, int radius, String id) {
    server(mc, wait, p -> {
      var server = p.level().getServer();
      var reg = PlaceNames.get(server);
      int x = 400 * (index + 1), z = 60 * index;
      var place = reg.register(server.overworld().getSeed(), p.level().dimension().identifier().toString(), sid, x >> 4, z >> 4, x, (int) p.getY(), z, radius);
      System.out.println("NOCTIS PLACES " + id + " = " + place.full().getString() + " | " + place.subtitle().getString() + " | " + place.founding().getString());
      p.teleportTo(x + radius * 0.5, p.getY(), z + radius * 0.5);
      PlaceNames.discover(p);
    });
    after(36, () -> {});
    shot(mc, 1, id);
  }

  private static void build(Minecraft mc) {
    server(mc, 1, p -> {
      var s = p.level().getServer();
      s.getCommands().performPrefixedCommand(s.createCommandSourceStack(), "time set noon");
      s.getCommands().performPrefixedCommand(s.createCommandSourceStack(), "gamerule advance_time false");
      p.setXRot(8);
    });
    visit(mc, 20, "noctis:vesper_castle", 0, 40, "castle");
    visit(mc, 30, "noctis:hunter_village", 1, 30, "hamlet");
    visit(mc, 30, "noctis:strigoi_crypt", 2, 20, "crypt");
    visit(mc, 30, "noctis:pack_camp", 3, 20, "camp");
    language(mc, 30, "pt_br");
    after(120, () -> {});
    visit(mc, 20, "noctis:capela", 4, 20, "capela_pt");
    visit(mc, 30, "noctis:vesper_city", 5, 60, "city_pt");
  }
}
