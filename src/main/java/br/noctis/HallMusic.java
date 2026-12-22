package br.noctis;

import net.minecraft.client.Minecraft;
import net.minecraft.client.resources.sounds.AbstractTickableSoundInstance;
import net.minecraft.client.resources.sounds.SoundInstance;
import net.minecraft.sounds.SoundSource;
import net.neoforged.neoforge.client.event.ClientTickEvent;
import net.neoforged.neoforge.client.event.sound.PlaySoundEvent;
import net.neoforged.neoforge.common.NeoForge;

/**
 * The organ of the Hall of Oaths as the listener hears it (client side, started by {@link SoundLoops}). It takes the place of the
 * game's music inside the Hall, on the Music slider: the great piece in the nave and the rotunda, each pact's own theme in its wing
 * ({@link Hall#musicAt}), a hushed version while an Elder speaks, and silence under the swell of an oath and the arrival chord.
 * Every change is a cross-fade; the great piece goes on unheard behind the others, so walking back does not start it again.
 * Regions come from where the player stands, not from the blocks, so a redrawn Hall keeps its music. Music: tools/music_organ.py.
 */
final class HallMusic {
  private HallMusic() {}

  private static final int FADE = 80, RETRY = 100, ARRIVAL = 130, SWELL = 260;
  /** The great piece, the three wings in pact order, the hush. */
  private static final Layer[] LAYERS = {
    new Layer("music.hall", .8f), new Layer("music.hall_vampire", .75f), new Layer("music.hall_wolf", .75f),
    new Layer("music.hall_hunter", .75f), new Layer("music.hall_hush", .8f),
  };
  private static int place = -1, duck;

  static void init() {
    NeoForge.EVENT_BUS.addListener(HallMusic::tick);
    NeoForge.EVENT_BUS.addListener(HallMusic::played);
  }

  /** Is the listener in the Hall itself? Then the game's own music keeps quiet. */
  static boolean here() {
    var mc = Minecraft.getInstance();
    var p = mc.player;
    return p != null && mc.level != null && mc.level.dimension() == Hall.KEY && Hall.musicAt(p.getX(), p.getY(), p.getZ(), 0) >= 0;
  }

  /** The organ's great chords are played by the server; the music makes room for them. */
  private static void played(PlaySoundEvent e) {
    var sound = e.getSound();
    if (sound == null) return;
    var id = sound.getIdentifier();
    if (!id.getNamespace().equals("noctis")) return;
    if (id.getPath().equals("hall.organ_swell")) duck = Math.max(duck, SWELL);
    else if (id.getPath().equals("hall.organ_arrival")) duck = Math.max(duck, ARRIVAL);
  }

  private static void tick(ClientTickEvent.Post e) {
    var mc = Minecraft.getInstance();
    if (mc.isPaused()) return;
    if (mc.player == null || mc.level == null) {
      place = -1;
      duck = 0;
    } else {
      place = mc.level.dimension() == Hall.KEY ? Hall.musicAt(mc.player.getX(), mc.player.getY(), mc.player.getZ(), place) : -1;
      if (duck > 0) duck--;
    }
    int want = place < 0 || duck > 0 ? -1 : mc.screen instanceof DialogueScreen ? 4 : place;
    for (int i = 0; i < LAYERS.length; i++) LAYERS[i].step(mc, i == want, i == 0 && place >= 0);
  }

  private static final class Layer {
    final String id;
    final float level;
    Instance live;
    int wait;

    Layer(String id, float level) {
      this.id = id;
      this.level = level;
    }

    /** {@code heard}: the layer to listen to; {@code keep}: go on in silence when not heard. */
    void step(Minecraft mc, boolean heard, boolean keep) {
      if (wait > 0) wait--;
      if (live != null) {
        live.target = heard ? level : 0;
        live.keep = keep;
      }
      boolean playing = live != null && !live.isStopped() && mc.getSoundManager().isActive(live);
      if (heard && !playing && wait == 0) {
        live = new Instance(id);
        live.target = level;
        live.keep = keep;
        wait = RETRY;
        mc.getSoundManager().play(live);
      }
    }
  }

  private static final class Instance extends AbstractTickableSoundInstance {
    float target;
    boolean keep;

    Instance(String id) {
      super(Sounds.get(id), SoundSource.MUSIC, SoundInstance.createUnseededRandom());
      looping = true;
      delay = 0;
      relative = true;
      attenuation = SoundInstance.Attenuation.NONE;
      volume = .001f;
    }

    @Override
    public boolean canStartSilent() {
      return true;
    }

    @Override
    public void tick() {
      float step = 1f / FADE;
      volume = target > volume ? Math.min(target, volume + step) : Math.max(target, volume - step);
      if (target <= 0 && volume <= 0 && !keep) stop();
    }
  }
}
