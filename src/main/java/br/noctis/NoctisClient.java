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

  record Mark(int path, int start, int expire, int stage, boolean active, int line, boolean solid) {}

  record Cast(Entity e, int path, int slot, int start) {}

  static final List<Cast> casts = new ArrayList<>();
  static final KeyMapping.Category CATEGORY =
      KeyMapping.Category.register(Identifier.fromNamespaceAndPath("noctis", "grimoire"));
  static final KeyMapping BOOK = new KeyMapping("key.noctis.book", GLFW.GLFW_KEY_K, CATEGORY),
      FORM = new KeyMapping("key.noctis.form", GLFW.GLFW_KEY_V, CATEGORY),
      CAST = new KeyMapping("key.noctis.wheel", GLFW.GLFW_KEY_R, CATEGORY),
      SCROLL = new KeyMapping("key.noctis.scroll", GLFW.GLFW_KEY_G, CATEGORY),
      WHEEL = new KeyMapping("key.noctis.radial", GLFW.GLFW_KEY_Z, CATEGORY),
      WEB = new KeyMapping("key.noctis.web", GLFW.GLFW_KEY_UNKNOWN, CATEGORY),
      LIBRARY = new KeyMapping("key.noctis.arts", GLFW.GLFW_KEY_UNKNOWN, CATEGORY),
      PATH = new KeyMapping("key.noctis.path", GLFW.GLFW_KEY_UNKNOWN, CATEGORY);
  // Keys that only work inside the mod's menus. They sit in the GUI conflict context, so they never
  // clash with movement or hotbar keys, and every one of them can be rebound in Controls.
  static final net.neoforged.neoforge.client.settings.IKeyConflictContext MENU = net.neoforged.neoforge.client.settings.KeyConflictContext.GUI;
  static final KeyMapping[] PICK = new KeyMapping[5];
  static final KeyMapping CYCLE = menu("key.noctis.cycle", GLFW.GLFW_KEY_TAB),
      PAGE_PREV = menu("key.noctis.page_prev", GLFW.GLFW_KEY_LEFT),
      PAGE_NEXT = menu("key.noctis.page_next", GLFW.GLFW_KEY_RIGHT),
      WEB_FIT = menu("key.noctis.web_fit", GLFW.GLFW_KEY_F),
      WEB_RECENTER = menu("key.noctis.web_recenter", GLFW.GLFW_KEY_R);

  static {
    for (int i = 0; i < 5; i++) PICK[i] = menu("key.noctis.pick" + (i + 1), GLFW.GLFW_KEY_1 + i);
  }

  static KeyMapping menu(String name, int key) {
    return new KeyMapping(name, MENU, com.mojang.blaze3d.platform.InputConstants.Type.KEYSYM, key, CATEGORY);
  }

  /** The slot (0..4) a menu key picks, or -1. */
  static int pick(net.minecraft.client.input.KeyEvent e) {
    for (int i = 0; i < 5; i++) if (PICK[i].matches(e)) return i;
    return -1;
  }

  public NoctisClient(IEventBus bus) {
    bus.addListener(this::keys);
    bus.addListener(this::hud);
    bus.addListener(DialogueClient::hud);
    bus.addListener(NemesisClient::hud);
    bus.addListener(MightClient::hud);
    MightClient.init();
    WalletHud.init();
    bus.addListener(NemesisClient::modifiers);
    NemesisClient.init();
    bus.addListener(Appearance::layers);
    bus.addListener((EntityRenderersEvent.AddLayers e) -> ArmourGlow.layers(e));
    bus.addListener(Appearance::modifiers);
    NeoForge.EVENT_BUS.addListener(Appearance::npc);
    NeoForge.EVENT_BUS.addListener(DuelClient::hand);
    NeoForge.EVENT_BUS.addListener(DuelClient::body);
    NeoForge.EVENT_BUS.addListener(CoffinClient::hide);
    bus.addListener(this::packets);
    bus.addListener(Handling::register);
    // Faction gear names its pact in the tooltip, red when it is not yours.
    net.neoforged.neoforge.common.NeoForge.EVENT_BUS.addListener((net.neoforged.neoforge.event.entity.player.ItemTooltipEvent e) -> {
      int pact = Exclusive.pactOf(e.getItemStack());
      if (pact == 0) return;
      var mine = current != null && current.path() == pact;
      e.getToolTip().add(1, net.minecraft.network.chat.Component.literal(TC.s("%s pact only", TC.s(Exclusive.NAMES[pact]))).withColor(mine ? 0x9cdeb2 : 0xe0354f));
      int need = Exclusive.levelOf(e.getItemStack());
      if (need > 1) e.getToolTip().add(2, net.minecraft.network.chat.Component.literal(TC.s("Wear or wield at Blood Level %s", need)).withColor(0x8f8a98));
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
              for (var h : Minions.HOLDERS) e.registerEntityRenderer(h.get(), MinionRenderer::new);
              e.registerEntityRenderer(Fx.TYPE.get(), FxRenderer::new);
              e.registerEntityRenderer(Denizens.DENIZEN.get(), DenizenRenderer::new);
              e.registerEntityRenderer(TownFolk.TYPE.get(), TownFolkRenderer::new);
              e.registerEntityRenderer(Hall.MANIFEST.get(), ManifestRenderer::new);
              e.registerEntityRenderer(Hall.DWELLER.get(), HallDwellerRenderer::new);
            });
    // the baked GUI panels are made from the sheets of the resource packs: made again after a reload
    bus.addListener((net.neoforged.neoforge.client.event.AddClientReloadListenersEvent e) -> e.addListener(Identifier.fromNamespaceAndPath("noctis", "panel_bake"),
        (net.minecraft.server.packs.resources.ResourceManagerReloadListener) rm -> {
          PanelBake.drop();
          UiKit.dropSplits();
        }));
    BloodClient.init(bus);
    NeoForge.EVENT_BUS.addListener(PactShortcuts::attach);
    NeoForge.EVENT_BUS.addListener((net.neoforged.neoforge.client.event.ClientPlayerNetworkEvent.LoggingOut e) -> {PlaceNet.clear(); ProgressNet.state = null;});
    NeoForge.EVENT_BUS.addListener(QuickCast::scroll);
    SkyClient.init();
    TitleScene.init(bus);
    SoundLoops.init();
    NeoForge.EVENT_BUS.addListener(this::fog);
    NeoForge.EVENT_BUS.addListener(SpellShake::camera);
    NeoForge.EVENT_BUS.addListener(SpellShake::fov);
    NeoForge.EVENT_BUS.addListener(FarglassClient::fov);
    bus.addListener(FarglassClient::hud);
    NeoForge.EVENT_BUS.addListener(this::tick);
    NeoForge.EVENT_BUS.addListener(Vitals::food);
    NeoForge.EVENT_BUS.addListener(QuietHud::health);
    NeoForge.EVENT_BUS.addListener(QuietHud::fitTitle);
    NeoForge.EVENT_BUS.addListener(QuietHud::fitTitleDone);
    bus.addListener(QuietHud::effects);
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
          if(mc.player.isAlive()) QuickCast.draw(g,mc,a);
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
    for (var key : PactShortcuts.SLOTS) e.register(key);
    e.register(BOOK);
    e.register(FORM);
    e.register(CAST);
    e.register(SCROLL);
    e.register(WHEEL);
    e.register(WEB);
    e.register(LIBRARY);
    e.register(PATH);
    e.register(DialogueClient.JOURNAL);
    e.register(NemesisClient.CLANS);
    e.register(CYCLE);
    e.register(PAGE_PREV);
    e.register(PAGE_NEXT);
    e.register(WEB_FIT);
    e.register(WEB_RECENTER);
    for (var key : PICK) e.register(key);
  }

  void packets(RegisterClientPayloadHandlersEvent e) {
    e.register(SpellCue.TYPE, (msg, ctx) -> SpellLight.accept(msg));
    e.register(Ledger.TYPE, (msg, ctx) -> receive(msg));
    e.register(Web.Sync.TYPE, (msg, ctx) -> WebScreen.web = msg);
    e.register(Arts.Sync.TYPE, (msg, ctx) -> ArtScreen.sync = msg);
    e.register(Forms.State.TYPE, (msg, ctx) -> QuickCast.form = msg);
    e.register(Guide.Sync.TYPE, (msg, ctx) -> Guide.progress = msg);
    e.register(ProgressNet.State.TYPE, (msg, ctx) -> ProgressNet.state = msg);
    DialogueClient.register(e);
    e.register(TradeNet.View.TYPE, (msg, ctx) -> ShopScreen.receive(msg));
    e.register(TradeNet.Wallet.TYPE, (msg, ctx) -> WalletHud.receive(msg));
    NemesisClient.register(e);
    MightClient.register(e);
  }

  static void receive(Ledger msg) {
    var mc = Minecraft.getInstance();
    if (mc.level == null) return;
    if(msg.entity()<0 && msg.path()==0){
      current=null;QuickCast.reset();
      if(mc.screen instanceof Grimoire || mc.screen instanceof WebScreen || mc.screen instanceof ArtScreen)mc.setScreen(null);
      return;
    }
    if (msg.entity() == -3) {
      var previous = current;
      current = msg;
      if (mc.screen instanceof Grimoire g) {
        if (g.l.path()!=msg.path() || g.l.line()!=msg.line()) {
          mc.setScreen(new Grimoire(msg));
        } else {
          g.l = msg;
          g.ticks = 0;
        }
      } else if (previous != null && (previous.path()!=msg.path() || previous.line()!=msg.line())
          && (mc.screen instanceof ArtScreen || mc.screen instanceof WebScreen)) {
        mc.setScreen(new Grimoire(msg));
      }
      return;
    }
    if (msg.entity() < 0) {
      current = msg;
      if (mc.screen instanceof Grimoire book
          && msg.entity() == -1
          && book.l.path() == msg.path() && book.l.line() == msg.line()
          && !book.wheel) book.update(msg);
      else mc.setScreen(new Grimoire(msg));
      return;
    }
    var p = mc.level.getEntity(msg.entity());
    if (p == null) return;
    if(msg.tree()==7||msg.tree()==8){if(msg.tree()==7)PactModel.bites.put(p,p.tickCount);else PactModel.bites.remove(p);return;}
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
            msg.seal() - 1,
            msg.delay() == 1));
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
    SpellShake.tick();
    var mc = Minecraft.getInstance();
    if (mc.player == null) {
      QuickCast.reset();
      grading = null;
      casts.clear();
      marks.clear();
      current = null;
      ArtScreen.sync=null;
      WebScreen.web=null;
      Guide.progress=null;
      DialogueClient.reset();
      return;
    }
    QuickCast.settle();
    if (mc.screen == null) {
      if(SCROLL.consumeClick())QuickCast.toggle();
      if(CAST.consumeClick())QuickCast.cast();
      for(int i=0;i<PactShortcuts.SLOTS.length;i++){
        if(PactShortcuts.SLOTS[i].consumeClick()){
          if(current==null || current.path()==0)command("");
          else {if(QuickCast.open(i))QuickCast.selected=i;command("cast"+(i+1));}
        }
      }
      if (BOOK.consumeClick()) command("");
      else if (WHEEL.consumeClick()) command("wheel");
      else if (FORM.consumeClick()) command("form");
      else if (WEB.consumeClick()) {if(current==null || current.line()<0) command(""); else mc.setScreen(new WebScreen());}
      else if (LIBRARY.consumeClick()) {if(current==null || current.line()<0) command(""); else mc.setScreen(new ArtScreen(current.path()));}
      else if (PATH.consumeClick()) {if(current==null || current.line()<0) command(""); else mc.setScreen(new ProgressScreen(current.path()));}
      else if (DialogueClient.JOURNAL.consumeClick()) DialogueClient.open();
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
