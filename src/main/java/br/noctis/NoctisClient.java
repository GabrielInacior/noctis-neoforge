package br.noctis;

import java.util.*;
import net.minecraft.client.KeyMapping;
import net.minecraft.client.Minecraft;
import net.minecraft.core.particles.*;
import net.minecraft.resources.Identifier;
import net.minecraft.world.entity.Entity;
import net.neoforged.api.distmarker.Dist;
import net.neoforged.bus.api.IEventBus;
import net.neoforged.fml.common.Mod;
import net.neoforged.neoforge.client.event.*;
import net.neoforged.neoforge.client.network.event.RegisterClientPayloadHandlersEvent;
import net.neoforged.neoforge.common.NeoForge;
import org.lwjgl.glfw.GLFW;

@Mod(value = "noctis", dist = Dist.CLIENT)
public class NoctisClient {
  static final Map<Entity, Mark> marks = new WeakHashMap<>();

  record Mark(int path, int start, int expire, int stage, boolean active, int line) {}

  record Cast(Entity e, int path, int slot, int start) {}

  static final List<Cast> casts = new ArrayList<>();
  static final KeyMapping.Category CATEGORY =
      KeyMapping.Category.register(Identifier.fromNamespaceAndPath("noctis", "grimoire"));
  static final KeyMapping BOOK = new KeyMapping("key.noctis.book", GLFW.GLFW_KEY_K, CATEGORY),
      FORM = new KeyMapping("key.noctis.form", GLFW.GLFW_KEY_V, CATEGORY),
      WHEEL = new KeyMapping("key.noctis.wheel", GLFW.GLFW_KEY_R, CATEGORY),
      WEB = new KeyMapping("key.noctis.web", GLFW.GLFW_KEY_J, CATEGORY),
      LIBRARY = new KeyMapping("key.noctis.arts", GLFW.GLFW_KEY_L, CATEGORY);

  public NoctisClient(IEventBus bus) {
    bus.addListener(this::keys);
    bus.addListener(this::hud);
    bus.addListener(Appearance::layers);
    bus.addListener(Appearance::modifiers);
    NeoForge.EVENT_BUS.addListener(Appearance::npc);
    bus.addListener(this::packets);
    bus.addListener(Handling::register);
    // Faction gear names its pact in the tooltip, red when it is not yours.
    net.neoforged.neoforge.common.NeoForge.EVENT_BUS.addListener((net.neoforged.neoforge.event.entity.player.ItemTooltipEvent e) -> {
      int pact = Exclusive.pactOf(e.getItemStack());
      if (pact == 0) return;
      var mine = current != null && current.path() == pact;
      e.getToolTip().add(1, net.minecraft.network.chat.Component.literal(Exclusive.NAMES[pact] + " pact only").withColor(mine ? 0x9cdeb2 : 0xe0354f));
    });
    // Hellfire flows with its own crimson-violet textures.
    bus.addListener((net.neoforged.neoforge.client.event.RegisterFluidModelsEvent e) ->
        e.register(new net.minecraft.client.renderer.block.FluidModel.Unbaked(
            new net.minecraft.client.resources.model.sprite.Material(Identifier.fromNamespaceAndPath("noctis", "block/hellfire_still")),
            new net.minecraft.client.resources.model.sprite.Material(Identifier.fromNamespaceAndPath("noctis", "block/hellfire_flow")), null, null),
            Hellfire.SOURCE, Hellfire.FLOWING));
    bus.addListener(
        (EntityRenderersEvent.RegisterRenderers e) ->
            {
              e.registerEntityRenderer(Dread.BOSS.get(), DreadRenderer::new);
              for (var h : Fiends.HOLDERS) e.registerEntityRenderer(h.get(), FiendRenderer::new);
              e.registerEntityRenderer(Denizens.DENIZEN.get(), DenizenRenderer::new);
              e.registerEntityRenderer(Hall.MANIFEST.get(), ManifestRenderer::new);
            });
    NeoForge.EVENT_BUS.addListener(this::fog);
    NeoForge.EVENT_BUS.addListener(this::tick);
    NeoForge.EVENT_BUS.addListener(Vitals::food);
    NeoForge.EVENT_BUS.addListener(PactModel::render);
  }

  static Ledger current;

  void hud(RegisterGuiLayersEvent e) {
    e.registerAboveAll(
        Identifier.fromNamespaceAndPath("noctis", "vitality"),
        (g, delta) -> {
          var mc = Minecraft.getInstance();
          var a = current;
          if (a == null
              || mc.screen != null
              || mc.options.hideGui
              || mc.player == null
              || mc.player.isSpectator()
              || a.path() == 0) return;
          int f = a.path(), cap = a.cap();
          int c = Grimoire.HUE[f];
          if (UiKit.has("hud_" + f)) {
            // Frame 124x40 with the bar trough; the fill sprite sits at v=40, 100x6.
            UiKit.blit(g, "hud_" + f, 2, 2, 0, 0, 124, 40, 128, 48);
            UiKit.blit(g, "hud_" + f, 13, 21, 0, 40, 100 * a.energy() / cap, 6, 128, 48);
            String s0 = (a.rep() & (1 << 27)) != 0 ? Noctis.FORM[f] : a.cooldown() == 0 ? "Ready" : "Wait " + ((a.cooldown() + 19) / 20) + "s";
            g.text(mc.font, Noctis.ENERGY[f] + "  " + a.energy() + " / " + cap, 13, 10, 0xffffe5b4);
            g.text(mc.font, s0 + "  /  " + a.points() + " SP", 13, 29, c);
            return;
          }
          g.fill(6, 6, 120, 40, 0xc1100b19);
          g.fill(7, 7, 8, 39, c);
          g.text(mc.font, Noctis.ENERGY[f] + "  " + a.energy() + " / " + cap, 13, 10, 0xffffe5b4);
          g.fill(13, 21, 113, 25, 0xff4f3547);
          g.fill(13, 21, 13 + 100 * a.energy() / cap, 25, c);
          for (int j = 1; j < 10; j++) g.fill(13 + j * 10, 21, 14 + j * 10, 25, 0x900d0812);
          String s =
              (a.rep() & (1 << 27)) != 0
                  ? Noctis.FORM[f]
                  : a.cooldown() == 0 ? "Ready" : "Wait " + ((a.cooldown() + 19) / 20) + "s";
          g.text(mc.font, s + "  /  " + a.points() + " SP", 13, 29, c);
          if (a.exposure() > 0) {
            int ex = a.exposure();
            g.fill(6, 42, 120, 54, 0xc1100b19);
            g.fill(7, 43, 8, 53, ex >= 60 ? 0xffff5a3c : 0xffe3ad66);
            g.text(mc.font, "Exposure  " + ex, 13, 44, ex >= 60 ? 0xffff8a70 : 0xffd3c1bf);
          }
        });
  }

  /** The Blood Moon stains the horizon. */
  void fog(ViewportEvent.ComputeFogColor e) {
    if (current == null || !current.bloodMoon()) return;
    e.setRed(Math.min(1, e.getRed() * .6f + .34f));
    e.setGreen(e.getGreen() * .35f);
    e.setBlue(e.getBlue() * .4f);
  }

  void keys(RegisterKeyMappingsEvent e) {
    e.register(BOOK);
    e.register(FORM);
    e.register(WHEEL);
    e.register(WEB);
    e.register(LIBRARY);
  }

  void packets(RegisterClientPayloadHandlersEvent e) {
    e.register(SpellCue.TYPE, (msg, ctx) -> SpellLight.accept(msg));
    e.register(Ledger.TYPE, (msg, ctx) -> receive(msg));
    e.register(Web.Sync.TYPE, (msg, ctx) -> WebScreen.web = msg);
    e.register(Arts.Sync.TYPE, (msg, ctx) -> ArtScreen.sync = msg);
    e.register(Hall.Open.TYPE, (msg, ctx) -> Minecraft.getInstance().setScreen(new HallScreen(msg.line())));
  }

  static void receive(Ledger msg) {
    var mc = Minecraft.getInstance();
    if (mc.level == null) return;
    if (msg.entity() == -3) {
      current = msg;
      if (mc.screen instanceof Grimoire g && g.l.path() == msg.path()) {
        g.l = msg;
        g.ticks = 0;
      }
      return;
    }
    if (msg.entity() < 0) {
      if (mc.screen instanceof Grimoire book
          && msg.entity() == -1
          && book.l.path() == msg.path()
          && !book.wheel) book.update(msg);
      else mc.setScreen(new Grimoire(msg));
      return;
    }
    var p = mc.level.getEntity(msg.entity());
    if (p == null) return;
    if (msg.tree() > 0) {
      casts.add(new Cast(p, msg.path(), msg.tree() - 1, p.tickCount));
      return;
    }
    if (msg.path() == 0) {
      marks.remove(p);
      if (p == mc.player) current = null;
      return;
    }
    var old = mark(p.getId());
    boolean fresh = msg.energy() != 0 && (old == null || !old.active);
    if (fresh) casts.add(new Cast(p, msg.path(), 5, p.tickCount));
    marks.put(
        p,
        new Mark(
            msg.path(),
            fresh || old == null ? p.tickCount : old.start,
            p.tickCount + 35,
            msg.xp(),
            msg.energy() != 0,
            msg.seal() - 1));
  }

  static Mark mark(int id) {
    var l = Minecraft.getInstance().level;
    if (l == null) return null;
    var p = l.getEntity(id);
    if (p == null) return null;
    var m = marks.get(p);
    return m != null && p.tickCount < m.expire ? m : null;
  }

  static void command(String cmd) {
    var p = Minecraft.getInstance().player;
    if (p != null) p.connection.sendCommand("noctis" + (cmd.isEmpty() ? "" : " " + cmd));
  }

  void tick(ClientTickEvent.Post e) {
    SpellLight.tick(Minecraft.getInstance());
    var mc = Minecraft.getInstance();
    if (mc.player == null) {
      grading = null;
      casts.clear();
      marks.clear();
      current = null;
      return;
    }
    if (mc.screen == null) {
      if (BOOK.consumeClick()) command("");
      else if (WHEEL.consumeClick()) command("wheel");
      else if (FORM.consumeClick()) command("form");
      else if (WEB.consumeClick() && current != null && current.path() != 0) mc.setScreen(new WebScreen());
      else if (LIBRARY.consumeClick() && current != null && current.path() != 0) mc.setScreen(new ArtScreen(current.path()));
    }
    if (!mc.isPaused()) casts.removeIf(this::animate);
    if (mc.player.tickCount % 10 == 0) grade(mc);
  }

  static String grading;

  /** Colour grade by Gehena biome or the Blood Moon; leaves other post effects alone. */
  static void grade(Minecraft mc) {
    String want = null;
    var l = mc.level;
    if (l.dimension() == Gehena.KEY)
      want = l.getBiome(mc.gameRenderer.getMainCamera().blockPosition()).unwrapKey().map(k -> k.identifier().getPath()).orElse(null);
    else if (current != null && current.bloodMoon() && l.dimension() == net.minecraft.world.level.Level.OVERWORLD) want = "blood_moon";
    if (want != null && mc.getResourceManager().getResource(Identifier.fromNamespaceAndPath("noctis", "post_effect/grade_" + want + ".json")).isEmpty()) want = null;
    if (java.util.Objects.equals(want, grading)) return;
    if (want == null) {
      if (grading != null) mc.gameRenderer.clearPostEffect();
    } else mc.gameRenderer.setPostEffect(Identifier.fromNamespaceAndPath("noctis", "grade_" + want));
    grading = want;
  }

  boolean animate(Cast c) {
    var l = Minecraft.getInstance().level;
    var p = c.e;
    int t = p.tickCount - c.start;
    if (l != p.level() || p.isRemoved() || t >= 24) return true;
    int n = c.slot;
    var glow =
        new DustParticleOptions(c.path == 1 ? 0xff234d : c.path == 2 ? 0x65dcff : 0xffbb41, 1f);
    var spark =
        c.path == 1
            ? ParticleTypes.WITCH
            : c.path == 2 ? ParticleTypes.SOUL_FIRE_FLAME : ParticleTypes.END_ROD;
    int count = n == 1 ? 5 : n == 4 ? 36 : 18;
    for (int i = 0; i < count; i++) {
      double a = i * 2 * Math.PI / count + t * .18, r, y;
      switch (n) {
        case 0 -> {
          r = .5 + (t % 12) * .39;
          y = .15 + .24 * Math.sin(4 * a);
        }
        case 1 -> {
          r = .45;
          y = .2 + i * .32;
          a += t * .47;
        }
        case 2 -> {
          r = 1.5 + Math.sin(t * .26);
          y = 1.1 + Math.sin(a * 3 + t * .36);
        }
        case 3 -> {
          r = 1.1;
          y = .15 + ((i + t) % 18) * .11;
        }
        case 4 -> {
          r = 8 * (1 - t / 24.);
          y = .1 + Math.pow(Math.sin(a * 5), 8) * (24 - t) * .13;
        }
        default -> {
          r = 1.3 - t * .045;
          y = t * .105;
        }
      }
      l.addParticle(
          i % 6 == 0 ? spark : glow,
          p.getX() + r * Math.cos(a),
          p.getY() + y,
          p.getZ() + r * Math.sin(a),
          0,
          .01,
          0);
    }
    return false;
  }
}
