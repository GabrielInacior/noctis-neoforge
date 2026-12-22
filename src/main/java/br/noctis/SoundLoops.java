package br.noctis;

import net.minecraft.client.Minecraft;
import net.minecraft.client.resources.sounds.AbstractTickableSoundInstance;
import net.minecraft.client.resources.sounds.SimpleSoundInstance;
import net.minecraft.client.resources.sounds.SoundInstance;
import net.minecraft.core.BlockPos;
import net.minecraft.sounds.Music;
import net.minecraft.sounds.SoundSource;
import net.minecraft.util.RandomSource;
import net.minecraft.world.level.Level;
import net.neoforged.neoforge.client.event.ClientTickEvent;
import net.neoforged.neoforge.client.event.SelectMusicEvent;
import net.neoforged.neoforge.common.NeoForge;

/**
 * The sounds only the listener can decide on (client side, loaded by NoctisClient): the heartbeat of a dying player, the inside of blood,
 * the Overworld night, the one-shots of Gehena and the music of the Limiar and a boss. The Hall has its own ({@link HallMusic}).
 * Ids and levels: docs/SOUND_HOOKS.md.
 */
final class SoundLoops {
  private SoundLoops() {}

  static final Loop LOW = new Loop("status.heartbeat.low", SoundSource.PLAYERS, 20);
  static final Loop CRITICAL = new Loop("status.heartbeat.critical", SoundSource.PLAYERS, 20);
  static final Loop UNDER = new Loop("blood.underwater", SoundSource.AMBIENT, 10);
  static final Loop NIGHT = new Loop("ambient.overworld_night", SoundSource.AMBIENT, 80);
  private static final Loop[] LOOPS = {LOW, CRITICAL, UNDER, NIGHT};

  private static boolean wasUnder, boss;
  static final MusicGate COMBAT = new MusicGate(40, 600), HUNTERS = new MusicGate(60, 200);
  private static int splashCool, oneShot = 400, clock;

  static void init() {
    NeoForge.EVENT_BUS.addListener(SoundLoops::tick);
    NeoForge.EVENT_BUS.addListener(SoundLoops::music);
    HallMusic.init();
  }

  static void tick(ClientTickEvent.Post e) {
    var mc = Minecraft.getInstance();
    var p = mc.player;
    var l = mc.level;
    if (p == null || l == null) {
      for (var loop : LOOPS) loop.want = 0;
      wasUnder = false;
      boss = false;
      COMBAT.reset();
      HUNTERS.reset();
      return;
    }
    if (mc.isPaused()) return;
    clock++;

    float health = p.getHealth() / Math.max(1, p.getMaxHealth());
    boolean mortal = p.isAlive() && !p.isCreative() && !p.isSpectator();
    LOW.want = mortal && health < .35f && health >= .15f ? .6f : 0;
    CRITICAL.want = mortal && health < .15f ? .8f : 0;

    boolean under = p.isEyeInFluidType(Blood.TYPE.get());
    UNDER.want = under ? .7f : 0;
    if (splashCool > 0) splashCool--;
    if (under && !wasUnder && splashCool == 0) {
      mc.getSoundManager().play(SimpleSoundInstance.forLocalAmbience(Sounds.get("blood.submerge"), .95f + l.getRandom().nextFloat() * .1f, .8f));
      splashCool = 20;
    }
    wasUnder = under;

    if (clock % 10 == 0) {
      NIGHT.want = l.dimension() == Level.OVERWORLD && !l.isBrightOutside() && !l.isRaining() && l.canSeeSky(p.blockPosition().above()) ? .35f : 0;
      boss = false;
      var type = Dread.BOSS.get();
      for (var ent : l.entitiesForRendering())
        if (ent.getType() == type && ent.isAlive() && ent.distanceToSqr(p) < 48 * 48) {
          boss = true;
          break;
        }
    }

    if (clock % 10 == 0) listen(mc);

    for (var loop : LOOPS) loop.ensure(mc);

    // The Limiar is the werewolves' country: every few minutes a pack howls somewhere out in the dark, far enough to be heard and not seen.
    if (l.dimension().identifier().toString().equals("noctis:limiar") && --oneShot <= 0) {
      var rng = l.getRandom();
      oneShot = 1500 + rng.nextInt(3000);
      double a = rng.nextDouble() * Math.PI * 2, d = 36 + rng.nextDouble() * 30;
      var at = BlockPos.containing(p.getX() + Math.cos(a) * d, p.getY() + 4, p.getZ() + Math.sin(a) * d);
      l.playLocalSound(at, Sounds.get("art.howl"), SoundSource.AMBIENT, 4.5f, .72f + rng.nextFloat() * .18f, false);
    }

    if (l.dimension().identifier().toString().equals("noctis:gehena") && --oneShot <= 0) {
      var rng = l.getRandom();
      oneShot = 400 + rng.nextInt(1000);
      String id = oneShotFor(l.getBiome(p.blockPosition()).unwrapKey().map(k -> k.identifier().getPath()).orElse(""), rng);
      if (id != null) {
        double a = rng.nextDouble() * Math.PI * 2, d = 10 + rng.nextDouble() * 18;
        var at = BlockPos.containing(p.getX() + Math.cos(a) * d, p.getY() + 2, p.getZ() + Math.sin(a) * d);
        l.playLocalSound(at, Sounds.get(id), SoundSource.AMBIENT, 1.5f, .9f + rng.nextFloat() * .15f, false);
      }
    }
  }

  static String oneShotFor(String biome, RandomSource rng) {
    String[] ids = switch (biome) {
      case "penitent_dunes" -> new String[] {"gehena.choir", "gehena.ash"};
      case "obsidian_spires" -> new String[] {"gehena.choir", "gehena.glass"};
      case "weeping_grove" -> new String[] {"gehena.choir", "gehena.whisper"};
      case "flesh_maw", "thornlands" -> new String[] {"gehena.creak"};
      case "vein_caverns" -> new String[] {"gehena.creak", "gehena.drip"};
      case "hollow_deeps" -> new String[] {"gehena.whisper", "gehena.drip"};
      case "mirror_lakes" -> new String[] {"gehena.whisper", "gehena.glass"};
      case "sanguine_sea" -> new String[] {"gehena.drip"};
      case "salt_of_ashes", "ember_fen" -> new String[] {"gehena.ash"};
      case "frozen_catacombs", "glacier_of_sorrow" -> new String[] {"gehena.ice"};
      case "charnel_fields", "ivory_wastes" -> new String[] {"gehena.bones"};
      default -> null;
    };
    return ids == null ? null : ids[rng.nextInt(ids.length)];
  }

  /**
   * Twice a second: is the player in a fight (a pack of angry monsters, or one that has just hurt them), and are they among hunters?
   * Both answers come from what the client already knows and go through a {@link MusicGate}, so neither track flaps.
   */
  private static void listen(Minecraft mc) {
    var p = mc.player;
    int threats = 0, hunters = 0;
    for (var e : mc.level.entitiesForRendering()) {
      if (!e.isAlive()) continue;
      if (e instanceof net.minecraft.world.entity.monster.Monster m) {
        if (m.isAggressive() && m.distanceToSqr(p) < 20 * 20) threats++;
      } else if (e instanceof Denizens.Denizen d && d.bloc() == 2 && d.distanceToSqr(p) < 48 * 48) hunters++;
    }
    boolean fight = p.isAlive() && !p.isCreative() && !p.isSpectator() && (threats >= 3 || threats >= 1 && (COMBAT.on() || p.hurtTime > 0));
    boolean was = COMBAT.on();
    if (!COMBAT.step(fight, 10) && was) stop(mc, "music.combat");
    was = HUNTERS.on();
    if (!HUNTERS.step(hunters >= (was ? 1 : 2), 10) && was) stop(mc, "music.hunters");
  }

  private static Music track(String id, int min, int max, boolean replace) {
    var holder = Sounds.ALL.get(id);
    return holder == null ? null : new Music(holder, min, max, replace);
  }

  private static void stop(Minecraft mc, String id) {
    var m = track(id, 0, 0, false);
    if (m != null) mc.getMusicManager().stopPlaying(m);
  }

  static void music(SelectMusicEvent e) {
    var l = Minecraft.getInstance().level;
    Music pick = null;
    if (l == null) {
      if (Config.SPEC.isLoaded() && Config.MENU_MUSIC.get()) pick = track("music.menu", 20, 600, true);
    } else if (HallMusic.here()) {
      e.setMusic(null); // the organ has the Hall to itself (HallMusic)
      return;
    } else if (boss) pick = track("music.boss", 0, 20, true);
    else if (COMBAT.on()) pick = track("music.combat", 0, 100, true);
    else
      pick = switch (l.dimension().identifier().toString()) {
        case "noctis:limiar" -> track("music.limiar", 100, 600, false);
        default -> HUNTERS.on() ? track("music.hunters", 100, 600, false) : null;
      };
    if (pick != null) e.setMusic(pick);
  }

  /** One seamless loop that fades towards {@code want} and lets go of its channel when it reaches silence. */
  static final class Loop {
    final String id;
    final SoundSource source;
    final int fade;
    float want;
    Instance live;

    Loop(String id, SoundSource source, int fade) {
      this.id = id;
      this.source = source;
      this.fade = fade;
    }

    void ensure(Minecraft mc) {
      if (want <= 0 || live != null && !live.isStopped() && mc.getSoundManager().isActive(live)) return;
      live = new Instance(this);
      mc.getSoundManager().play(live);
    }
  }

  static final class Instance extends AbstractTickableSoundInstance {
    private final Loop loop;
    private float peak = .5f;

    Instance(Loop loop) {
      super(Sounds.get(loop.id), loop.source, SoundInstance.createUnseededRandom());
      this.loop = loop;
      looping = true;
      delay = 0;
      relative = true;
      attenuation = SoundInstance.Attenuation.NONE;
      volume = .01f;
    }

    @Override
    public boolean canStartSilent() {
      return true;
    }

    @Override
    public void tick() {
      if (loop.live != this) {
        stop();
        return;
      }
      if (loop.want > 0) peak = loop.want;
      float step = peak / loop.fade;
      volume = loop.want > volume ? Math.min(loop.want, volume + step) : Math.max(loop.want, volume - step);
      if (loop.want <= 0 && volume <= .001f) {
        loop.live = null;
        stop();
      }
    }
  }
}
