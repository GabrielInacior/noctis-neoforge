package br.noctis;

import static br.noctis.Noctis.*;

import java.util.*;
import net.minecraft.core.BlockPos;
import net.minecraft.core.particles.DustParticleOptions;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.core.registries.Registries;
import net.minecraft.network.chat.Component;
import net.minecraft.network.syncher.EntityDataAccessor;
import net.minecraft.network.syncher.EntityDataSerializers;
import net.minecraft.network.syncher.SynchedEntityData;
import net.minecraft.resources.Identifier;
import net.minecraft.resources.ResourceKey;
import net.minecraft.server.level.ServerBossEvent;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.world.BossEvent;
import net.minecraft.world.Difficulty;
import net.minecraft.world.damagesource.DamageSource;
import net.minecraft.world.effect.MobEffects;
import net.minecraft.world.entity.EntitySpawnReason;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.MobCategory;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.ai.goal.*;
import net.minecraft.world.entity.monster.Monster;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.levelgen.Heightmap;
import net.minecraft.world.phys.Vec3;
import net.neoforged.bus.api.IEventBus;
import net.neoforged.neoforge.common.NeoForge;
import net.neoforged.neoforge.event.entity.EntityAttributeCreationEvent;
import net.neoforged.neoforge.event.tick.PlayerTickEvent;
import net.neoforged.neoforge.registries.DeferredHolder;
import net.neoforged.neoforge.registries.DeferredRegister;

/**
 * Boss encounters. One entity type carries every custom boss: its kind selects the rig, the
 * numbers and the pool of attacks for each health phase. Every attack is telegraphed with
 * particles before it lands so a fight can be read and learned.
 *
 * <p>Kinds 4-6 are the Trials that gate stage II, kinds 1-3 are the clan elders that hunt a
 * player whose standing has collapsed, and kind 0 is the Hollow Seraph of Gehena.
 */
final class Dread {
  record Kind(
      String name, String rig, int hp, int armor, double speed, double scale, boolean flying,
      int hue, BossEvent.BossBarColor bar, int[][] pools) {
    net.minecraft.network.chat.MutableComponent title() {
      return T.tr(name);
    }
  }

  static final int LANCES = 1, RAIN = 2, ECLIPSE = 3, RING = 4, DIVE = 5, DRAIN = 6, SUMMON = 7,
      LEAP = 8, HOWL = 9, VOLLEY = 10,
      // Signature attacks: one per boss, each with its own mechanic and its own 3D prop (see Boss.plan).
      FEATHERS = 11, THORNS = 12, ICE_RUN = 13, CONSECRATE = 14, TENDRILS = 15, REND = 16, PYRE = 17,
      FISSURE = 18, RIFT = 19, AXE_HURL = 20,
      // The three Elders of Gehena (SeatKit): the cellar's roots, the sentence and the writ.
      ROOTS = 21, SENTENCE = 22, WRIT = 23,
      // The three wolf Elders without a House on the chart (WolfKit): the moon's dark, the scent and the briar.
      MOONFALL = 24, SCENT = 25, BRIAR = 26,
      // The three Elders of the hunters (HunterKit): the lock-on of a rifle, the sweeping rings of an examiner, the whistle before the knife.
      DEAD_EYE = 27, ORRERY = 28, WHISTLE = 29;
  /** The signature attack of each boss kind. It sits in every pool of every phase. */
  static final int[] SIGNATURE = {FEATHERS, THORNS, ICE_RUN, CONSECRATE, TENDRILS, REND, PYRE, FISSURE, RIFT, AXE_HURL, ROOTS, SENTENCE, WRIT, MOONFALL, SCENT, BRIAR, DEAD_EYE, ORRERY, WHISTLE};
  /** Overlay warning each signature attack shows its foes when it begins, indexed from FEATHERS. */
  static final String[] WARN = {
    T.n("§dFeathers • Step out of the fan before it falls."),
    T.n("§cThorns • Slip between the spiral arms."),
    T.n("§bFrost Run • Sidestep the charge, then the icicles."),
    T.n("§6Consecration • Stay out of the holy light."),
    T.n("§4Tendrils • Run from the ring or be dragged in."),
    T.n("§bRend • Dodge each lunge, there are three."),
    T.n("§6Pyre • Stand between the flames, not on them."),
    T.n("§6Fissure • Leave the line before the geysers reach you."),
    T.n("§5Void Rift • Break away before it closes."),
    T.n("§9Axe Hurl • Avoid the impact, then jump the shockwave."),
    T.n("§2Cellar Roots • Leave the marked boards before they split."),
    T.n("§dThe Sentence • Stand on the glyph that is not like the others."),
    T.n("§6The Writ • Break the chain: run until it goes slack."),
    T.n("§9Moonfall • Get into a ring of light."),
    T.n("§6Scent • He has picked one of you. Do not be that one for long."),
    T.n("§2Briar • Leave the ring of thorns before it closes."),
    T.n("§6Dead Eye • Break the line of sight before the shot."),
    T.n("§3Orrery • Stand in the gap of each ring."),
    T.n("§7The Whistle • Leave the ring before the knife comes out of it.")
  };
  /** Animation clip played for each attack, indexed by the attack constants. */
  static final String[] CLIPS = {
    "", "cast", "rain", "eclipse", "slam", "dash", "drain", "summon", "leap", "howl", "volley",
    "rain", "cast", "dash", "cast", "drain", "leap", "volley", "slam", "eclipse", "slam",
    "rain", "eclipse", "drain", "rain", "dash", "slam", "volley", "eclipse", "dash"
  };
  static final int[] LENGTH = {0, 50, 70, 60, 60, 40, 60, 40, 45, 40, 50, 50, 70, 50, 110, 56, 90, 90, 60, 70, 90, 80, 150, 90, 100, 90, 80, 90, 100, 80};
  static final Kind[] KINDS = {
    new Kind(T.n("The Hollow Seraph"), "boss_seraph", 58750, 18, .3, 1.7, true, 0x8f58e8, BossEvent.BossBarColor.PURPLE,
        new int[][] {{FEATHERS, LANCES}, {FEATHERS, LANCES, RING}, {FEATHERS, FEATHERS, LANCES, RING, DIVE}}),
    new Kind(T.n("Countess Maren, Elder of Vesper"), "boss_maren", 5900, 8, .30, 1.35, false, 0xe0354f, BossEvent.BossBarColor.RED,
        new int[][] {{THORNS, DRAIN}, {THORNS, DRAIN, DIVE}, {THORNS, THORNS, DRAIN, DIVE, SUMMON}}),
    new Kind(T.n("Hrodulf, Alpha of Frostfang"), "boss_hrodulf", 5800, 10, .34, 1.45, false, 0x7fd4ff, BossEvent.BossBarColor.BLUE,
        new int[][] {{ICE_RUN, HOWL}, {ICE_RUN, HOWL, LEAP}, {ICE_RUN, ICE_RUN, HOWL, LEAP, SUMMON}}),
    new Kind(T.n("Grandmaster Aldric"), "boss_aldric", 5700, 12, .28, 1.25, false, 0xffd84a, BossEvent.BossBarColor.YELLOW,
        new int[][] {{CONSECRATE, VOLLEY}, {CONSECRATE, VOLLEY, LANCES}, {CONSECRATE, CONSECRATE, VOLLEY, LANCES, RING}}),
    new Kind(T.n("The Gorged One"), "boss_gorged", 2450, 6, .22, 1.7, false, 0xa01a5c, BossEvent.BossBarColor.RED,
        new int[][] {{TENDRILS, DRAIN}, {TENDRILS, DRAIN, SUMMON}, {TENDRILS, TENDRILS, DRAIN, SUMMON, RING}}),
    new Kind(T.n("Fenrath the Feral"), "boss_fenrath", 2500, 4, .38, 1.35, false, 0x9adfff, BossEvent.BossBarColor.BLUE,
        new int[][] {{REND, LEAP}, {REND, LEAP, DIVE}, {REND, REND, LEAP, DIVE, HOWL}}),
    new Kind(T.n("Witchfinder Kael"), "boss_kael", 2400, 8, .30, 1.15, false, 0xff8a1e, BossEvent.BossBarColor.YELLOW,
        new int[][] {{PYRE, RAIN}, {PYRE, RAIN, SUMMON}, {PYRE, PYRE, RAIN, VOLLEY}}),
    new Kind(T.n("Vharn, the Cinder Tyrant"), "boss_vharn", 22050, 14, .30, 1.6, false, 0xff6a1e, BossEvent.BossBarColor.RED,
        new int[][] {{FISSURE, RAIN}, {FISSURE, RAIN, LEAP}, {FISSURE, FISSURE, RAIN, LEAP, RING}}),
    new Kind(T.n("Nyx, Shepherd of the Void"), "boss_nyx", 26950, 14, .32, 1.4, true, 0x9b7bff, BossEvent.BossBarColor.PURPLE,
        new int[][] {{RIFT, DIVE}, {RIFT, DIVE, DRAIN}, {RIFT, RIFT, DIVE, DRAIN, RAIN}}),
    // Kind 9: the Elder of the Bjornheim Hold, who wakes in the great mead hall (a lair boss; no hunt).
    new Kind(T.n("Jarl Bjarnulf, Elder of Bjornheim"), "boss_bjarnulf", 5700, 12, .30, 1.45, false, 0x3f7fd0, BossEvent.BossBarColor.BLUE,
        new int[][] {{AXE_HURL, LEAP}, {AXE_HURL, LEAP, HOWL}, {AXE_HURL, AXE_HURL, LEAP, RING, RAIN}}),
    // Kinds 10 to 12: the Elders of Gehena (docs/PLAN_NEMESIS_CORE.md, Phase 4). Their Seats are rooms (SeatArena), their wards are SeatKit's.
    new Kind(T.n("Baba Rada, Elder of the Strigoi"), "boss_rada", 19650, 10, .26, 1.3, false, 0x6b8a3a, BossEvent.BossBarColor.GREEN,
        new int[][] {{ROOTS, DRAIN}, {ROOTS, DRAIN, SUMMON}, {ROOTS, ROOTS, DRAIN, SUMMON, RING}}),
    new Kind(T.n("Mother Naamah, Elder of the Lilin"), "boss_naamah", 22700, 6, .30, 1.4, false, 0xb58cff, BossEvent.BossBarColor.PURPLE,
        new int[][] {{SENTENCE, RAIN}, {SENTENCE, RAIN, VOLLEY}, {SENTENCE, SENTENCE, RAIN, VOLLEY, DIVE}}),
    new Kind(T.n("Steinar Unpaid, Elder of the Draugr"), "boss_steinar", 25150, 16, .24, 1.5, false, 0x8a96a8, BossEvent.BossBarColor.WHITE,
        new int[][] {{WRIT, LEAP}, {WRIT, LEAP, SUMMON}, {WRIT, WRIT, LEAP, SUMMON, RING}}),
    // Kinds 13 to 15: the three Elders of the wolves who have no clan on the chart or none with a hall of its own (docs/PLAN_NEMESIS_CORE.md, Phase 5).
    new Kind(T.n("Oona Who Answers, Elder of the Moonhowl"), "boss_oona", 9700, 8, .30, 1.4, false, 0xbfd8ff, BossEvent.BossBarColor.BLUE,
        new int[][] {{MOONFALL, HOWL}, {MOONFALL, HOWL, LEAP}, {MOONFALL, MOONFALL, HOWL, LEAP, RING}}),
    new Kind(T.n("Dagan the Lean, Elder of the Bloodmaw"), "boss_dagan", 16550, 12, .36, 1.5, false, 0xd05a2a, BossEvent.BossBarColor.RED,
        new int[][] {{SCENT, LEAP}, {SCENT, LEAP, REND}, {SCENT, SCENT, LEAP, REND, HOWL}}),
    new Kind(T.n("Hesper Rootbound, Elder of the Thornhide"), "boss_hesper", 20750, 14, .24, 1.7, false, 0x4a9a3a, BossEvent.BossBarColor.GREEN,
        new int[][] {{BRIAR, DRAIN}, {BRIAR, DRAIN, SUMMON}, {BRIAR, BRIAR, DRAIN, SUMMON, RAIN}}),
    // Kinds 16 to 18: the three Elders of the hunters beyond Aldric (docs/PLAN_NEMESIS_CORE.md, Phase 6).
    new Kind(T.n("Marshal Dorcas Reed, Elder of the Gunwardens"), "boss_dorcas", 10600, 10, .30, 1.3, false, 0xd9a441, BossEvent.BossBarColor.YELLOW,
        new int[][] {{DEAD_EYE, VOLLEY}, {DEAD_EYE, VOLLEY, DIVE}, {DEAD_EYE, DEAD_EYE, VOLLEY, LEAP, RING}}),
    new Kind(T.n("Magister Quell, Elder of the Arcanum"), "boss_quell", 18950, 8, .26, 1.4, false, 0x3fc7c0, BossEvent.BossBarColor.GREEN,
        new int[][] {{ORRERY, RAIN}, {ORRERY, RAIN, LANCES}, {ORRERY, ORRERY, RAIN, LANCES, DRAIN}}),
    new Kind(T.n("Mister Lamb, Elder of the Nightblades"), "boss_lamb", 23350, 6, .38, 1.25, false, 0x8a8a9a, BossEvent.BossBarColor.WHITE,
        new int[][] {{WHISTLE, LEAP}, {WHISTLE, LEAP, REND}, {WHISTLE, WHISTLE, LEAP, REND, RAIN}}),
  };
  /** Damage multiplier of every attack, by kind. */
  /**
   * Level each boss is made for. Trials 8, Elders 18, Vharn 40, Nyx 50, the Seraph 90 (see the gates in
   * {@code Noctis}). Health and damage follow, so a boss is an even match at its own level.
   */
  static final int[] LEVEL = {90, 18, 18, 18, 8, 8, 8, 40, 50, 18, 55, 62, 70, 32, 45, 60, 35, 50, 65};
  /** Largest share of the target's maximum health one boss blow may take. */
  static final float HIT_CAP = .4f;
  /** The most one blow can take off a boss before its virtual health scales it down: the Might curve reaches blows near 200 at the cap. */
  static final float HURT_CAP = 600f;
  static final float[] DAMAGE = {1.21f, 0.75f, 0.75f, 0.75f, 0.75f, 0.75f, 0.75f, 0.75f, 0.82f, 0.75f, 1.29f, 1.37f, 1.5f, 1f, 1.16f, 1.33f, 1.02f, 1.22f, 1.42f};
  static final DeferredRegister<EntityType<?>> TYPES =
      DeferredRegister.create(Registries.ENTITY_TYPE, "noctis");
  static final DeferredHolder<EntityType<?>, EntityType<Boss>> BOSS =
      TYPES.register(
          "dread",
          () ->
              EntityType.Builder.of(Boss::new, MobCategory.MONSTER)
                  .sized(.9f, 2.4f)
                  .eyeHeight(2f)
                  .fireImmune()
                  .clientTrackingRange(12)
                  .build(
                      ResourceKey.create(
                          Registries.ENTITY_TYPE,
                          Identifier.fromNamespaceAndPath("noctis", "dread"))));

  /** The kind whose rig is {@code boss_<slug>}, or -1. */
  static int kindOfSlug(String slug) {
    for (int i = 0; i < KINDS.length; i++) if (KINDS[i].rig().equals("boss_" + slug)) return i;
    return -1;
  }

  /** A dialogue portrait that stands for a boss who has no body to show: the view's entity field carries this instead of an id. */
  static final int PORTRAIT_BASE = -1000;

  static void init(IEventBus bus) {
    TYPES.register(bus);
    Foundry.items.put("elder_heart", ITEMS.registerItem("elder_heart", p -> new Heart(p.stacksTo(1))));
    for (String id : new String[] {"cinder_heart", "void_eye"})
      Foundry.items.put(id, ITEMS.registerSimpleItem(id, p -> p.stacksTo(16).fireResistant()));
    bus.addListener(
        (EntityAttributeCreationEvent e) ->
            e.put(
                BOSS.get(),
                Monster.createMonsterAttributes()
                    .add(Attributes.MAX_HEALTH, 200)
                    .add(Attributes.ARMOR, 8)
                    .add(Attributes.ATTACK_DAMAGE, 9)
                    .add(Attributes.FOLLOW_RANGE, 64)
                    .add(Attributes.MOVEMENT_SPEED, .3)
                    .add(Attributes.STEP_HEIGHT, 1.1)
                    .add(Attributes.KNOCKBACK_RESISTANCE, .9)
                    .build()));
    NeoForge.EVENT_BUS.addListener(net.neoforged.neoforge.event.tick.PlayerTickEvent.Post.class, Perf.w("Dread.hunt", Dread::hunt));
    NeoForge.EVENT_BUS.addListener(net.neoforged.neoforge.event.tick.EntityTickEvent.Post.class, Perf.w("Dread.lair", Dread::lair));
  }

  /** Permanent vitality taken from a fallen elder. Each player can absorb three. */
  static class Heart extends net.minecraft.world.item.Item {
    Heart(Properties p) {
      super(p);
    }

    @Override
    public net.minecraft.world.InteractionResult use(
        Level l, net.minecraft.world.entity.player.Player user, net.minecraft.world.InteractionHand hand) {
      if (user instanceof ServerPlayer p) {
        if (get(p, "path") == 0 || get(p, "hearts") >= 3) {
          say(p, T.tr("§7A bound soul can absorb three Elder Hearts."));
          return net.minecraft.world.InteractionResult.FAIL;
        }
        put(p, "hearts", get(p, "hearts") + 1);
        Foundry.consume(p, p.getItemInHand(hand));
        p.heal(20);
        say(p, T.tr("§cElder Heart • +1 permanent heart (%s / 3)", get(p, "hearts")));
        p.level().sendParticles(ParticleTypes.HEART, p.getX(), p.getY() + 1.4, p.getZ(), 12, .4, .5, .4, 0);
      }
      return net.minecraft.world.InteractionResult.SUCCESS;
    }
  }

  static Boss spawn(ServerLevel l, BlockPos pos, int kind, LivingEntity target) {
    var boss = BOSS.get().create(l, EntitySpawnReason.EVENT);
    if (boss == null) return null;
    boss.setKind(kind);
    boss.home = pos;
    boss.snapTo(pos.getX() + .5, pos.getY() + (KINDS[kind].flying ? 4 : 0), pos.getZ() + .5, 0, 0);
    l.addFreshEntity(boss);
    boss.setTarget(target);
    l.playSound(null, pos, Sounds.get("lord."+kind+".spawn"), SoundSource.HOSTILE, 3, 1);
    l.sendParticles(new DustParticleOptions(KINDS[kind].hue, 1.6f), pos.getX() + .5, pos.getY() + 1.5, pos.getZ() + .5, 80, .8, 1.4, .8, 0);
    return boss;
  }

  static boolean summon(ServerPlayer p, BlockPos altar, int kind) {
    var l = p.level();
    if (l.getDifficulty() == Difficulty.PEACEFUL) {
      say(p, T.tr("§7Peaceful mode silences the altar."));
      return false;
    }
    if (!l.getEntitiesOfClass(Boss.class, p.getBoundingBox().inflate(96)).isEmpty()) {
      say(p, T.tr("§7Another terror is already awake."));
      return false;
    }
    if (spawn(l, altar.above(), kind, p) == null) return false;
    for (var other : l.players())
      if (other.distanceToSqr(altar.getCenter()) < 4096)
        say(other, T.tr("§5%s answers. Watch the ground and move before the light lands.", KINDS[kind].title()));
    return true;
  }

  static boolean summon(ServerPlayer p, BlockPos altar) {
    return summon(p, altar, 0);
  }

  /**
   * Boss lairs placed by structures: an invisible marker armour stand tagged {@code noctis_lair}
   * and {@code noctis_lair_<kind>} wakes its boss once a bound player comes within 14 blocks.
   */
  static void lair(net.neoforged.neoforge.event.tick.EntityTickEvent.Post e) {
    if (!(e.getEntity() instanceof net.minecraft.world.entity.decoration.ArmorStand a)
        || a.tickCount % 20 != 0
        || !a.entityTags().contains("noctis_lair")
        || !(a.level() instanceof ServerLevel l)
        || l.getDifficulty() == Difficulty.PEACEFUL) return;
    int kind = lairKind(a.entityTags());
    if (kind < 0) return;
    // Filter before picking the nearest player. An observer must never suppress another player's encounter.
    var visitors = l.getEntitiesOfClass(ServerPlayer.class,a.getBoundingBox().inflate(14),
        candidate -> candidate.isAlive() && !candidate.isCreative() && !candidate.isSpectator()
          && get(candidate,"path") != 0 && candidate.distanceToSqr(a)<=196);
    var state = a.getPersistentData();
    var seatOf = Seat.ofKind(kind);
    if (seatOf == null && BossGuard.busy(a, l)) return;
    if (seatOf != null && !visitors.isEmpty()) {
      // The Seat stirs only for those it can be taken from; for the rest it says why it is silent, once a second.
      var fit = visitors.stream().filter(v -> Seat.mayWake(v, seatOf)).toList();
      if (fit.isEmpty()) {
        if (l.getEntitiesOfClass(Boss.class, a.getBoundingBox().inflate(64)).isEmpty())
          for (var v : visitors) {
            var why = Seat.silence(v, seatOf);
            if (why != null) v.sendOverlayMessage(why);
          }
        visitors = List.of();
      } else visitors = fit;
    }
    if (visitors.isEmpty() || !l.getEntitiesOfClass(Boss.class, a.getBoundingBox().inflate(64)).isEmpty()) {
      wakePulse(state,l.getGameTime(),false);
      return;
    }
    var sp = visitors.stream().min(Comparator.comparingDouble(candidate -> candidate.distanceToSqr(a))).orElseThrow();
    int pulse = wakePulse(state,l.getGameTime(),true);
    if (pulse < 3) {

      for(var visitor:visitors) visitor.sendOverlayMessage(T.tr("§6%s  ·  %ss  ·  Withdraw to interrupt", KINDS[kind].title(), 3 - pulse));
      var dust=new DustParticleOptions(KINDS[kind].hue,1.4f);
      for(int i=0;i<24;i++){
        double angle=i*Math.PI/12;
        l.sendParticles(dust,a.getX()+Math.cos(angle)*(4-pulse),a.getY()+.25,a.getZ()+Math.sin(angle)*(4-pulse),1,0,.08,0,0);
      }
      return;
    }
    var boss = spawn(l, a.blockPosition(), kind, sp);
    if (boss == null) return;
    if (seatOf != null) {
      // Vesper Manor is a Seat: its marker stays, so that every vampire who lacks the Tessera finds the Countess at home.
      Seat.arrive(l, boss, sp);
      return;
    }
    for (var other : l.players())
      if (other.distanceToSqr(a) < 4096) say(other, T.tr("§5%s wakes in its lair.", KINDS[kind].title()));
    BossGuard.claim(a, boss);
  }

  // Sampled once per second. A gap after a chunk unload starts a fresh warning.
  static int wakePulse(net.minecraft.nbt.CompoundTag state,long now,boolean occupied) {
    if (!occupied) {
      state.remove("noctisWake");
      state.remove("noctisVisit");
      return -1;
    }
    long elapsed = now - state.getLongOr("noctisVisit",now-100);
    int pulse = elapsed == 20 ? state.getIntOr("noctisWake",0) : 0;
    state.putLong("noctisVisit",now);
    state.putInt("noctisWake",Math.min(pulse+1,3));
    return pulse;
  }

  static int lairKind(Set<String> tags) {
    for (String tag : tags) if (tag.startsWith("noctis_lair_")) {
      try {
        int id = Integer.parseInt(tag.substring("noctis_lair_".length()));
        if(id>=0 && id<KINDS.length)return id;
      } catch(NumberFormatException ignored) {
        // A malformed map marker must not interrupt the server tick.
      }
    }
    return -1;
  }

  /** A clan whose patience is spent sends its elder after the offender at night. */
  static void hunt(PlayerTickEvent.Post e) {
    if (!(e.getEntity() instanceof ServerPlayer p) || p.tickCount % 400 != 11) return;
    var l = p.level();
    if (get(p, "path") == 0
        || p.isCreative()
        || p.isSpectator()
        || l.getDifficulty() == Difficulty.PEACEFUL
        || l.isBrightOutside()
        || l.dimension() != Level.OVERWORLD && l.dimension() != REALM) return;
    if (l instanceof ServerLevel sl && Seat.hunt(p, sl)) return;
    for (int f = 1; f <= 3; f++) {
      if (OathStanding.worst(p,f)>-60 || active(p, "elder" + f) || Bloodline.line(p) == Elders.lineOfKind(f)) continue;
      if (!l.getEntitiesOfClass(Boss.class, p.getBoundingBox().inflate(96)).isEmpty()) return;
      var pos = Veil.near(l, p, 10, 6);
      if (pos == null) return;
      data(p).putLong("elder" + f, now(p) + 24000);
      var hunter = spawn(l, pos, f, p);
      if (hunter != null) hunter.getPersistentData().putInt(BossGuard.ROAM, 1);
      say(p, T.tr("%s §7has marked you for death. §f%s §7is here.", Clans.house(f), KINDS[f].title()));
      return;
    }
  }

  static class Boss extends Monster {
    static final EntityDataAccessor<Integer> ATTACK =
        SynchedEntityData.defineId(Boss.class, EntityDataSerializers.INT);
    static final EntityDataAccessor<Integer> KIND =
        SynchedEntityData.defineId(Boss.class, EntityDataSerializers.INT);
    static final EntityDataAccessor<Boolean> SHIELD =
        SynchedEntityData.defineId(Boss.class, EntityDataSerializers.BOOLEAN);
    ServerBossEvent bar;
    BlockPos home;
    int attack, clock, rest = 40, eclipses;
    double orbit;
    /** Ticks without anyone to fight, and ticks with nobody it can reach ({@link BossGuard}). */
    int idle, outOfReach;
    final List<Vec3> marks = new ArrayList<>();
    Vec3 dive = Vec3.ZERO;
    /** Horizontal heading of the running signature attack, fixed when it begins. */
    Vec3 dir = new Vec3(0, 0, 1);
    /** Client side: tick at which the current clip began. */
    int clipStart;

    Boss(EntityType<? extends Boss> type, Level level) {
      super(type, level);
      setPersistenceRequired();
      xpReward = 150;
    }

    @Override
    public int getCurrentSwingDuration() {
      return 12;
    }

    @Override
    protected void registerGoals() {
      goalSelector.addGoal(0, new FloatGoal(this));
      goalSelector.addGoal(2, new MeleeAttackGoal(this, 1, true));
      goalSelector.addGoal(6, new RandomLookAroundGoal(this));
    }

    @Override
    protected void defineSynchedData(SynchedEntityData.Builder b) {
      super.defineSynchedData(b);
      b.define(ATTACK, 0);
      b.define(KIND, 0);
      b.define(SHIELD, false);
    }

    @Override
    public void onSyncedDataUpdated(EntityDataAccessor<?> key) {
      super.onSyncedDataUpdated(key);
      if (ATTACK.equals(key)) clipStart = tickCount;
      if (KIND.equals(key)) refreshDimensions();
    }

    @Override
    protected net.minecraft.sounds.SoundEvent getHurtSound(DamageSource damage){
      return Sounds.get("lord."+kind()+".hurt");
    }
    @Override
    protected net.minecraft.sounds.SoundEvent getAmbientSound(){
      return Sounds.get("lord."+kind()+".ambient");
    }
    int kind() {
      return Math.clamp(entityData.get(KIND), 0, KINDS.length - 1);
    }

    /** Hitbox (width, height, eye height) before the kind's scale, fitted to each rig: the tall rigs would otherwise stand above their own hitbox. */
    static float[] box(int kind) {
      return switch (kind) {
        case 0 -> new float[] {1.2f, 4.1f, 3.6f};
        case 2 -> new float[] {1f, 2.9f, 2.5f};
        case 5 -> new float[] {.9f, 2.4f, 2f};
        case 9 -> new float[] {1.1f, 3.6f, 3.1f};
        case 10 -> new float[] {.9f, 2.5f, 2.1f};
        case 11 -> new float[] {.9f, 3.3f, 2.9f};
        case 12 -> new float[] {1.1f, 3.4f, 2.9f};
        case 13 -> new float[] {.9f, 3.1f, 2.7f};
        case 14 -> new float[] {1f, 3.2f, 2.7f};
        case 15 -> new float[] {1.2f, 3.9f, 3.3f};
        case 16 -> new float[] {.9f, 2.5f, 2.1f};
        case 17 -> new float[] {.9f, 2.9f, 2.5f};
        case 18 -> new float[] {.9f, 2.5f, 2.1f};
        default -> new float[] {.9f, 2.4f, 2f};
      };
    }

    @Override
    protected net.minecraft.world.entity.EntityDimensions getDefaultDimensions(net.minecraft.world.entity.Pose pose) {
      if (entityData == null) return super.getDefaultDimensions(pose);
      float[] b = box(kind());
      return net.minecraft.world.entity.EntityDimensions.scalable(b[0], b[1]).withEyeHeight(b[2]);
    }

    Kind kindData() {
      return KINDS[kind()];
    }

    void setKind(int kind) {
      entityData.set(KIND, kind);
      var k = KINDS[kind];
      // Max health caps at 1024; tougher bosses shrug off damage instead.
      getAttribute(Attributes.MAX_HEALTH).setBaseValue(Math.min(k.hp, 1024));
      getAttribute(Attributes.ARMOR).setBaseValue(k.armor);
      getAttribute(Attributes.MOVEMENT_SPEED).setBaseValue(k.speed);
      getAttribute(Attributes.SCALE).setBaseValue(k.scale);
      setHealth(Math.min(k.hp, 1024));
      setNoGravity(k.flying);
      setCustomName(k.title());
      xpReward = kind == 0 ? 400 : kind < 4 || kind == 9 || kind >= 10 ? 220 : 120;
    }

    @Override
    protected void addAdditionalSaveData(net.minecraft.world.level.storage.ValueOutput out) {
      super.addAdditionalSaveData(out);
      out.putInt("DreadKind", kind());
      if (home != null) out.putLong("DreadHome", home.asLong());
    }

    @Override
    protected void readAdditionalSaveData(net.minecraft.world.level.storage.ValueInput in) {
      super.readAdditionalSaveData(in);
      int kind = in.getIntOr("DreadKind", 0);
      in.getLong("DreadHome").ifPresent(at -> home = BlockPos.of(at));
      entityData.set(KIND, kind);
      setNoGravity(KINDS[kind].flying);
    }

    int clip() {
      return entityData.get(ATTACK);
    }

    boolean shielded() {
      return entityData.get(SHIELD);
    }

    int phase() {
      float hp = getHealth() / getMaxHealth();
      return hp > .66f ? 1 : hp > .33f ? 2 : 3;
    }

    ServerBossEvent bar() {
      if (bar == null)
        bar =
            new ServerBossEvent(
                UUID.randomUUID(),
                kindData().title(),
                kindData().bar,
                BossEvent.BossBarOverlay.NOTCHED_6);
      return bar;
    }

    @Override
    public boolean removeWhenFarAway(double d) {
      return false;
    }

    @Override
    public void checkDespawn() {}

    @Override
    public boolean canUsePortal(boolean ignorePassenger) {
      return false;
    }

    @Override
    public void startSeenByPlayer(ServerPlayer p) {
      super.startSeenByPlayer(p);
      bar().addPlayer(p);
    }

    @Override
    public void stopSeenByPlayer(ServerPlayer p) {
      super.stopSeenByPlayer(p);
      bar().removePlayer(p);
    }

    /** Hesper is bark: the one Elder fire can touch. The entity type is fire immune, which turned every fire source away before {@link WolfKit#ward} could double it. */
    @Override
    public boolean fireImmune() {
      return kind() != 15 && super.fireImmune();
    }

    @Override
    public boolean hurtServer(ServerLevel level, DamageSource source, float damage) {
      if (shielded() && !source.is(net.minecraft.world.damagesource.DamageTypes.GENERIC_KILL)) {
        level.sendParticles(ParticleTypes.ENCHANTED_HIT, getX(), getY() + 2, getZ(), 12, .6, 1, .6, .2);
        level.playSound(null, blockPosition(), SoundEvents.AMETHYST_BLOCK_RESONATE, SoundSource.HOSTILE, 1, .6f);
        return false;
      }
      boolean kill = source.is(net.minecraft.world.damagesource.DamageTypes.GENERIC_KILL);
      if (!kill && !BossGuard.allows(this, source)) return false;
      // Health past the game's limit is paid for with tougher skin, and a party takes a bigger bite out of it (Might.partyFactor).
      float resolve = (float) (Math.min(1, 1024f / kindData().hp()) / Might.partyFactor(this));
      return super.hurtServer(level, source, kill ? damage : Seat.ward(this, source, Math.min(damage, HURT_CAP) * resolve));
    }

    /** A Seat boss that is waiting can be spoken to: use her. */
    @Override
    public net.minecraft.world.InteractionResult mobInteract(net.minecraft.world.entity.player.Player player, net.minecraft.world.InteractionHand hand) {
      if (hand == net.minecraft.world.InteractionHand.MAIN_HAND && player instanceof ServerPlayer sp && Seat.waiting(this)) {
        Seat.use(sp, this);
        return net.minecraft.world.InteractionResult.SUCCESS;
      }
      return super.mobInteract(player, hand);
    }

    List<ServerPlayer> foes(ServerLevel l) {
      var list = new ArrayList<ServerPlayer>();
      for (var p : l.players())
        if (p.isAlive() && !p.isSpectator() && !p.isCreative() && p.distanceToSqr(this) < 3600) list.add(p);
      return list;
    }

    Vec3 ground(ServerLevel l, double x, double z, double near) {
      var pos = BlockPos.containing(x, near, z);
      for (int i = 0; i < 12 && l.isEmptyBlock(pos.below()); i++) pos = pos.below();
      for (int i = 0; i < 6 && !l.isEmptyBlock(pos); i++) pos = pos.above();
      return new Vec3(x, pos.getY() + .1, z);
    }

    void ring(ServerLevel l, Vec3 c, double r, int color, int points) {
      var dust = new DustParticleOptions(color, 1.4f);
      for (int i = 0; i < points; i++) {
        double a = i * Math.PI * 2 / points + tickCount * .05;
        l.sendParticles(dust, c.x + Math.cos(a) * r, c.y + .15, c.z + Math.sin(a) * r, 1, 0, 0, 0, 0);
      }
    }

    /** Places a 3D prop of the boss's palette. */
    void prop(ServerLevel l, Vec3 at, Fx.Shape shape, int life, float size) {
      Fx.spawn(l, at, shape, Fx.paletteOf(kindData().rig), life, size, getRandom().nextFloat() * 360);
    }

    void line(ServerLevel l, Vec3 from, Vec3 to, int color, int points) {
      var dust = new DustParticleOptions(color, 1.2f);
      for (int i = 1; i <= points; i++) {
        var v = from.lerp(to, i / (double) points);
        l.sendParticles(dust, v.x, v.y, v.z, 1, 0, 0, 0, 0);
      }
    }

    boolean strike(ServerLevel l, ServerPlayer p, float amount) {
      // Fixed difficulty per boss: trials are the first wall, the Seraph is the last.
      float scale = DAMAGE[kind()] * (phase() == 3 ? 1.2f : 1);
      // No single blow may take more than HIT_CAP of the target's health, so a thin build is never one-shot at its own level.
      boolean hit = p.hurtServer(l, damageSources().indirectMagic(this, this), Math.min(amount * scale, p.getMaxHealth() * HIT_CAP));
      if (hit) WolfKit.fed(this);
      return hit;
    }

    // ---- Signature attacks: one mechanic and one 3D prop for each boss ----

    /** Where an attack aims: the target, else a spot ahead of the boss. */
    Vec3 focus() {
      var t = getTarget();
      if (t != null) return t.position();
      double r = Math.toRadians(getYRot());
      return position().add(-Math.sin(r) * 8, 0, Math.cos(r) * 8);
    }

    /** Horizontal unit vector from the boss toward a point (its facing when the point is underfoot). */
    Vec3 heading(Vec3 at) {
      var d = new Vec3(at.x - getX(), 0, at.z - getZ());
      if (d.lengthSqr() > 1e-4) return d.normalize();
      double r = Math.toRadians(getYRot());
      return new Vec3(-Math.sin(r), 0, Math.cos(r));
    }

    void face(Vec3 d) {
      setYRot((float) Math.toDegrees(Math.atan2(d.z, d.x)) - 90);
      yBodyRot = getYRot();
    }

    /** Flat distance test with a vertical allowance of three blocks. */
    static boolean near(ServerPlayer p, Vec3 c, double r) {
      double dx = p.getX() - c.x, dz = p.getZ() - c.z;
      return dx * dx + dz * dz <= r * r && Math.abs(p.getY() - c.y) < 3;
    }

    /** Fixes the anchors of a signature attack and warns its foes. Dashing attacks plan as they run. */
    private void plan(ServerLevel l, List<ServerPlayer> foes) {
      var focus = focus();
      dir = heading(focus);
      double base = getRandom().nextDouble() * Math.PI * 2;
      switch (attack) {
        case FEATHERS, THORNS, FISSURE -> marks.add(ground(l, getX(), getZ(), getY()));
        case CONSECRATE -> {
          for (int k = 0; k < 3; k++) {
            double a = base + k * Math.PI * 2 / 3;
            marks.add(ground(l, focus.x + Math.cos(a) * 3.2, focus.z + Math.sin(a) * 3.2, focus.y));
          }
        }
        case TENDRILS -> ringOf(l, focus, 2.6, 4, base);
        case PYRE -> ringOf(l, focus, 6, 6, base);
        case RIFT -> marks.add(ground(l, focus.x + Math.cos(base) * 3.5, focus.z + Math.sin(base) * 3.5, focus.y));
        case AXE_HURL -> marks.add(ground(l, focus.x, focus.z, focus.y));
        case ROOTS, SENTENCE, WRIT -> SeatKit.plan(this, l, foes, focus);
        case MOONFALL, SCENT, BRIAR -> WolfKit.plan(this, l, foes, focus);
        case DEAD_EYE, ORRERY, WHISTLE -> HunterKit.plan(this, l, foes, focus);
        default -> {}
      }
      for (var p : foes) p.sendOverlayMessage(T.tr(WARN[attack - FEATHERS]));
    }

    /** Marks: the centre first, then {@code n} points on a circle around it. */
    private void ringOf(ServerLevel l, Vec3 focus, double radius, int n, double base) {
      marks.add(ground(l, focus.x, focus.z, focus.y));
      for (int k = 0; k < n; k++) {
        double a = base + k * Math.PI * 2 / n;
        marks.add(ground(l, focus.x + Math.cos(a) * radius, focus.z + Math.sin(a) * radius, focus.y));
      }
    }

    /** Seraph: a fan of seven lines; feathers fall along each, ring after ring, outward. */
    private Vec3 featherAt(ServerLevel l, int line, int step) {
      var o = marks.getFirst();
      var v = o.add(dir.yRot(line * .17f).scale(5 + 2.6 * step));
      return ground(l, v.x, v.z, o.y);
    }

    void feathers(ServerLevel l, List<ServerPlayer> foes) {
      var o = marks.getFirst().add(0, .2, 0);
      if (clock < 20) {
        if (clock == 1) l.playSound(null, blockPosition(), SoundEvents.AMETHYST_BLOCK_RESONATE, SoundSource.HOSTILE, 2, 1.4f);
        if (clock % 3 == 1) for (int i = -3; i <= 3; i++) line(l, o, o.add(dir.yRot(i * .17f).scale(19)), 0xe8d9ff, 18);
        return;
      }
      int s = (clock - 20) / 3;
      if ((clock - 20) % 3 == 0 && s < 6)
        for (int i = -3; i <= 3; i++) {
          var at = featherAt(l, i, s);
          prop(l, at, Fx.Shape.FEATHER, 14, 1f);
          l.sendParticles(ParticleTypes.END_ROD, at.x, at.y + 2.5, at.z, 2, .2, .6, .2, .01);
        }
      int h = (clock - 26) / 3;
      if (clock >= 26 && (clock - 26) % 3 == 0 && h < 6) {
        var spots = new Vec3[7];
        for (int i = -3; i <= 3; i++) {
          spots[i + 3] = featherAt(l, i, h);
          l.sendParticles(ParticleTypes.END_ROD, spots[i + 3].x, spots[i + 3].y + .3, spots[i + 3].z, 6, .4, .2, .4, .04);
        }
        for (var p : foes)
          for (var at : spots)
            if (near(p, at, 1.5)) {
              strike(l, p, 7);
              break;
            }
      }
    }

    /** Maren: three spiral arms of thorns sweep outward; a thorn that bites bleeds the foe and feeds her. */
    private Vec3 thornAt(ServerLevel l, int arm, int step) {
      var o = marks.getFirst();
      double a = Math.atan2(dir.z, dir.x) + arm * Math.PI * 2 / 3 + step * .2, r = 2.5 + 1.3 * step;
      return ground(l, o.x + Math.cos(a) * r, o.z + Math.sin(a) * r, o.y);
    }

    void thorns(ServerLevel l, List<ServerPlayer> foes) {
      if (clock < 24) {
        if (clock % 4 == 1) {
          var dust = new DustParticleOptions(kindData().hue, 1f);
          for (int arm = 0; arm < 3; arm++)
            for (int s = 0; s < 12; s++) {
              var v = thornAt(l, arm, s);
              l.sendParticles(dust, v.x, v.y + .2, v.z, 1, 0, 0, 0, 0);
            }
        }
        return;
      }
      int s = (clock - 24) / 3;
      if ((clock - 24) % 3 == 0 && s < 12) for (int arm = 0; arm < 3; arm++) prop(l, thornAt(l, arm, s), Fx.Shape.THORN, 16, 1f);
      int h = (clock - 28) / 3;
      if (clock >= 28 && (clock - 28) % 3 == 0 && h < 12)
        for (int arm = 0; arm < 3; arm++) {
          var v = thornAt(l, arm, h);
          l.sendParticles(ParticleTypes.CRIMSON_SPORE, v.x, v.y + .5, v.z, 8, .4, .3, .4, .02);
          for (var p : foes)
            if (near(p, v, 1.4) && strike(l, p, 6)) {
              buff(p, MobEffects.WITHER, 60, 0);
              Might.healBoss(this, 5);
              l.sendParticles(ParticleTypes.HEART, getX(), getY() + getBbHeight(), getZ(), 2, .3, .2, .3, 0);
            }
        }
    }

    /** Hrodulf: a straight charge that leaves icicles which erupt behind him and slow whatever they catch. */
    void iceRun(ServerLevel l, List<ServerPlayer> foes) {
      if (clock == 1) {
        dive = ground(l, getX() + dir.x * 16, getZ() + dir.z * 16, getY());
        prop(l, dive, Fx.Shape.SIGIL, 24, 1.2f);
      }
      if (clock < 14) {
        getNavigation().stop();
        face(dir);
        if (clock % 2 == 0) line(l, position().add(0, .3, 0), dive.add(0, .3, 0), 0x9fe8ff, 16);
      } else if (clock < 26) {
        face(dir);
        setDeltaMovement(dir.x * 1.3, getDeltaMovement().y, dir.z * 1.3);
        l.sendParticles(ParticleTypes.SNOWFLAKE, getX(), getY() + 1, getZ(), 8, .5, .6, .5, .02);
        if (clock % 2 == 0) {
          var m = ground(l, getX(), getZ(), getY());
          marks.add(m);
          ring(l, m, 1.5, 0x9fe8ff, 10);
        }
        for (var p : foes)
          if (p.distanceToSqr(position().add(0, 1, 0)) < 6 && strike(l, p, 8)) {
            var away = p.position().subtract(position()).normalize();
            p.push(away.x, .4, away.z);
            p.hurtMarked = true;
          }
      }
      for (int j = 0; j < marks.size(); j++) {
        var m = marks.get(j);
        if (clock == 22 + 2 * j) {
          prop(l, m, Fx.Shape.ICICLE, 18, .9f + .15f * (j % 3));
          l.sendParticles(ParticleTypes.SNOWFLAKE, m.x, m.y + .5, m.z, 12, .5, .5, .5, .05);
        }
        if (clock == 24 + 2 * j)
          for (var p : foes)
            if (near(p, m, 1.7) && strike(l, p, 6)) buff(p, MobEffects.SLOWNESS, 80, 1);
      }
    }

    /** Aldric: three zones of holy light are laid around the target and burn whoever stands in them. */
    void consecrate(ServerLevel l, List<ServerPlayer> foes) {
      if (clock == 1) for (var m : marks) prop(l, m, Fx.Shape.SIGIL, 100, 1.3f);
      if (clock == 20) {
        for (var m : marks) prop(l, m, Fx.Shape.SUNBLADE, 82, 1.2f);
        l.playSound(null, blockPosition(), SoundEvents.BEACON_ACTIVATE, SoundSource.HOSTILE, 1.5f, 1.4f);
      }
      if (clock < 20) {
        if (clock % 4 == 0) for (var m : marks) ring(l, m, 2.6, 0xfff0a0, 18);
      } else if (clock <= 100) {
        for (var m : marks) {
          if (clock % 4 == 0) l.sendParticles(ParticleTypes.END_ROD, m.x + getRandom().nextDouble() * 4 - 2, m.y + .2, m.z + getRandom().nextDouble() * 4 - 2, 1, 0, .3, 0, .02);
          if ((clock - 20) % 12 == 0) ring(l, m, 2.6, 0xfff0a0, 20);
        }
        if ((clock - 20) % 12 == 0)
          for (var p : foes)
            for (var m : marks)
              if (near(p, m, 2.6)) {
                // The light is worse for the cursed: vampires and werewolves burn.
                int path = Noctis.get(p, "path");
                boolean cursed = path == 1 || path == 2;
                strike(l, p, cursed ? 6 : 3.5f);
                if (cursed) p.igniteForSeconds(2);
                break;
              }
      }
    }

    /** The Gorged One: four tendrils erupt around the target, bite, and drag it toward the boss. */
    void tendrils(ServerLevel l, List<ServerPlayer> foes) {
      var c = marks.getFirst();
      if (clock == 1) for (int i = 1; i < marks.size(); i++) prop(l, marks.get(i), Fx.Shape.SIGIL, 36, .8f);
      if (clock < 36 && clock % 4 == 0) ring(l, c, 4.2, kindData().hue, 28);
      if (clock == 36) {
        for (int i = 1; i < marks.size(); i++) prop(l, marks.get(i), Fx.Shape.TENDRIL, 26, 1.3f);
        l.playSound(null, BlockPos.containing(c), SoundEvents.SCULK_BLOCK_SPREAD, SoundSource.HOSTILE, 2, .6f);
      }
      if (clock == 38)
        for (var p : foes)
          if (near(p, c, 4.2) && strike(l, p, 7)) {
            var to = new Vec3(getX() - p.getX(), 0, getZ() - p.getZ());
            double d = to.length();
            if (d > 1) {
              var pull = to.normalize().scale(Math.min(1.4, .25 + d * .09));
              p.push(pull.x, .35, pull.z);
              p.hurtMarked = true;
            }
          }
    }

    /** Fenrath: three lunges in a row at where the target stood, each ending in a bite. */
    void rend(ServerLevel l, List<ServerPlayer> foes) {
      if (clock < 10) {
        getNavigation().stop();
        return;
      }
      int k = (clock - 10) / 28, t = (clock - 10) % 28;
      if (k > 2) return;
      if (t == 0) {
        var m = focus();
        marks.add(ground(l, m.x, m.z, m.y));
        prop(l, marks.get(k), Fx.Shape.SIGIL, 18, 1f);
      }
      var m = marks.get(k);
      if (t < 10) {
        face(heading(m));
        if (t % 2 == 0) line(l, position().add(0, .5, 0), m.add(0, .5, 0), 0xc8f0ff, 12);
      } else if (t < 18) {
        var to = new Vec3(m.x - getX(), 0, m.z - getZ());
        double d = to.length();
        if (d > 1.2) {
          var v = to.normalize().scale(Math.clamp(d / (18 - t), .5, 1.8));
          face(v);
          setDeltaMovement(v.x, getDeltaMovement().y, v.z);
        }
        l.sendParticles(ParticleTypes.SNOWFLAKE, getX(), getY() + 1, getZ(), 4, .4, .5, .4, .02);
      } else if (t == 18) {
        prop(l, m, Fx.Shape.FANG, 12, 1.2f);
        l.playSound(null, BlockPos.containing(m), SoundEvents.PLAYER_ATTACK_CRIT, SoundSource.HOSTILE, 1.4f, .7f);
        for (var p : foes)
          if ((near(p, m, 2.8) || p.distanceToSqr(this) < 8) && strike(l, p, 8)) buff(p, MobEffects.WITHER, 40, 0);
      }
    }

    /** Kael: six stakes stand on a ring around the target; the ring and its centre ignite, the gaps stay cool. */
    void pyre(ServerLevel l, List<ServerPlayer> foes) {
      var c = marks.getFirst();
      if (clock == 1) for (int i = 1; i < marks.size(); i++) prop(l, marks.get(i), Fx.Shape.STAKE, 86, 1.1f);
      if (clock < 40) {
        if (clock % 4 == 0) {
          ring(l, c, 6, 0x7a3a10, 36);
          ring(l, c, 1.8, kindData().hue, 12);
        }
        return;
      }
      if (clock > 80) return;
      if (clock == 40) l.playSound(null, BlockPos.containing(c), SoundEvents.FIRECHARGE_USE, SoundSource.HOSTILE, 2, .7f);
      if (clock % 2 == 0) {
        for (int i = 0; i < 24; i++) {
          double a = i * Math.PI / 12;
          l.sendParticles(ParticleTypes.FLAME, c.x + Math.cos(a) * 6, c.y + .2, c.z + Math.sin(a) * 6, 1, .1, .2, .1, .01);
        }
        for (int i = 0; i < 6; i++) {
          double a = i * Math.PI / 3 + clock * .1;
          l.sendParticles(ParticleTypes.FLAME, c.x + Math.cos(a) * 1.2, c.y + .2, c.z + Math.sin(a) * 1.2, 1, .1, .3, .1, .02);
        }
        for (int i = 1; i < marks.size(); i++) l.sendParticles(ParticleTypes.FLAME, marks.get(i).x, marks.get(i).y + 1.2, marks.get(i).z, 3, .3, .6, .3, .02);
      }
      if ((clock - 40) % 8 == 0)
        for (var p : foes) {
          double d = Math.sqrt((p.getX() - c.x) * (p.getX() - c.x) + (p.getZ() - c.z) * (p.getZ() - c.z));
          boolean burns = Math.abs(p.getY() - c.y) < 3 && (d < 1.8 || Math.abs(d - 6) < 1);
          for (int i = 1; i < marks.size() && !burns; i++) burns = near(p, marks.get(i), 1.8);
          if (burns && strike(l, p, 5)) p.igniteForSeconds(4);
        }
    }

    /** Vharn: a crack runs from his feet and geysers burst along it one after another, a wave of fire. */
    private Vec3 geyserAt(ServerLevel l, int j) {
      var o = marks.getFirst();
      var v = o.add(dir.scale(2 + j));
      return ground(l, v.x, v.z, o.y);
    }

    void fissure(ServerLevel l, List<ServerPlayer> foes) {
      var o = marks.getFirst();
      if (clock < 24) {
        face(dir);
        if (clock % 3 == 1) line(l, o.add(dir.scale(2)).add(0, .2, 0), o.add(dir.scale(16)).add(0, .2, 0), kindData().hue, 28);
        return;
      }
      int j = (clock - 24) / 2;
      if ((clock - 24) % 2 == 0 && j < 14) {
        var at = geyserAt(l, j);
        prop(l, at, Fx.Shape.GEYSER, 16, 1.1f);
        l.sendParticles(ParticleTypes.LAVA, at.x, at.y + .5, at.z, 4, .3, .2, .3, 0);
        if (j % 3 == 0) l.playSound(null, BlockPos.containing(at), SoundEvents.GENERIC_EXPLODE.value(), SoundSource.HOSTILE, .6f, 1.6f);
      }
      int h = (clock - 27) / 2;
      if (clock >= 27 && (clock - 27) % 2 == 0 && h < 14) {
        var at = geyserAt(l, h);
        l.sendParticles(ParticleTypes.FLAME, at.x, at.y + 1, at.z, 14, .3, .8, .3, .06);
        for (var p : foes)
          if (near(p, at, 1.7) && strike(l, p, 8)) {
            p.push(0, .8, 0);
            p.hurtMarked = true;
            p.igniteForSeconds(3);
          }
      }
    }

    /** Nyx: a rift drags every foe in range toward its heart, then bursts; breaking away in time avoids it. */
    void rift(ServerLevel l, List<ServerPlayer> foes) {
      var c = marks.getFirst();
      if (clock == 1) prop(l, c, Fx.Shape.SIGIL, 14, 1.2f);
      if (clock == 6) {
        prop(l, c, Fx.Shape.RIFT, 56, 1.5f);
        l.playSound(null, BlockPos.containing(c), SoundEvents.PORTAL_TRIGGER, SoundSource.HOSTILE, 1.2f, 1.6f);
      }
      if (clock < 60 && clock >= 6) {
        if (clock % 6 == 0) ring(l, c, 4, kindData().hue, 24);
        l.sendParticles(ParticleTypes.REVERSE_PORTAL, c.x, c.y + 1, c.z, 6, 2.5, 1, 2.5, .05);
      }
      if (clock >= 8 && clock < 60)
        for (var p : foes) {
          double dx = c.x - p.getX(), dz = c.z - p.getZ(), d = Math.sqrt(dx * dx + dz * dz);
          if (d < 10 && d > .8 && Math.abs(p.getY() - c.y) < 8) {
            p.push(dx / d * .06, 0, dz / d * .06);
            p.hurtMarked = true;
          }
        }
      if (clock == 60) {
        l.sendParticles(ParticleTypes.EXPLOSION, c.x, c.y + 1, c.z, 6, 1.5, 1, 1.5, 0);
        l.sendParticles(ParticleTypes.REVERSE_PORTAL, c.x, c.y + 1, c.z, 60, 1.5, 1.5, 1.5, .3);
        l.playSound(null, BlockPos.containing(c), SoundEvents.GENERIC_EXPLODE.value(), SoundSource.HOSTILE, 2, .5f);
        for (var p : foes)
          if (near(p, c, 4) && strike(l, p, 16)) {
            p.push(0, .5, 0);
            p.hurtMarked = true;
          }
      }
    }

    /** Bjarnulf: a great axe is hurled to the target's spot, sticks in, and later bursts a shockwave. */
    void axeHurl(ServerLevel l, List<ServerPlayer> foes) {
      var m = marks.getFirst();
      if (clock == 1) prop(l, m, Fx.Shape.SIGIL, 30, 1.5f);
      if (clock < 22 && clock % 3 == 0) {
        ring(l, m, 3, kindData().hue, 20);
        line(l, position().add(0, 2, 0), m, 0x6fa8ff, 14);
      }
      if (clock == 22) prop(l, m, Fx.Shape.AXE, 68, 1.7f);
      if (clock == 30) {
        l.sendParticles(ParticleTypes.EXPLOSION, m.x, m.y + .4, m.z, 5, 1.3, .2, 1.3, 0);
        l.playSound(null, BlockPos.containing(m), SoundEvents.ANVIL_LAND, SoundSource.HOSTILE, 2, .6f);
        for (var p : foes)
          if (near(p, m, 3) && strike(l, p, 14)) {
            var away = new Vec3(p.getX() - m.x, 0, p.getZ() - m.z);
            away = away.lengthSqr() < .01 ? new Vec3(1, 0, 0) : away.normalize();
            p.push(away.x * 1.3, .6, away.z * 1.3);
            p.hurtMarked = true;
          }
      }
      if (clock >= 46 && clock < 60 && clock % 3 == 1) ring(l, m, 2.5, 0xfff5b4, 16);
      if (clock == 60) {
        prop(l, m, Fx.Shape.RING, 26, 13f);
        l.playSound(null, BlockPos.containing(m), SoundEvents.WARDEN_SONIC_BOOM, SoundSource.HOSTILE, 1.5f, .9f);
      }
      if (clock >= 60) {
        double r = (clock - 60) * .5;
        if (r <= 13.5) {
          if (clock % 2 == 0) ring(l, m, r, kindData().hue, (int) (20 + r * 6));
          for (var p : foes) {
            double d = Math.sqrt((p.getX() - m.x) * (p.getX() - m.x) + (p.getZ() - m.z) * (p.getZ() - m.z));
            if (p.onGround() && Math.abs(d - r) < 1.1 && Math.abs(p.getY() - m.y) < 4 && strike(l, p, 9)) {
              p.push(0, .6, 0);
              p.hurtMarked = true;
            }
          }
        }
      }
    }

    void minion(ServerLevel l, Vec3 spot, int index, List<ServerPlayer> foes, boolean choir) {
      int kind = kind();
      LivingEntity add;
      var at = BlockPos.containing(spot);
      if (!choir && (kind == 2 || kind == 3 || kind == 6 || kind == 9)) add = Clans.spawn(l, at, kind == 2 || kind == 9 ? 2 : 3, index % 3);
      else {
        EntityType<? extends Monster> type =
            choir
                ? (index % 2 == 0 ? EntityType.STRAY : EntityType.HUSK)
                : kind == 1 ? EntityType.VEX : kind == 5 ? EntityType.STRAY : EntityType.ZOMBIE;
        add = type.spawn(l, at, EntitySpawnReason.EVENT);
      }
      if (add == null) return;
      add.getPersistentData().putInt("noctisChoir", getId());
      if (choir) {
        add.getPersistentData().putInt("noctisEclipsed", 1);
        add.setCustomName(T.tr("§5Hollow Choir"));
        add.getAttribute(Attributes.MAX_HEALTH).setBaseValue(40);
        add.setHealth(40);
        buff(add, MobEffects.GLOWING, 6000, 0);
      }
      buff(add, MobEffects.FIRE_RESISTANCE, 6000, 0);
      if (add instanceof net.minecraft.world.entity.Mob mob && !foes.isEmpty()) mob.setTarget(foes.get(index % foes.size()));
      l.sendParticles(ParticleTypes.SOUL, add.getX(), add.getY() + 1, add.getZ(), 10, .3, .5, .3, .02);
    }

    void begin(ServerLevel l, int kind) {
      attack = kind;
      clock = 0;
      marks.clear();
      entityData.set(ATTACK, kind);
      l.playSound(null, blockPosition(), Sounds.get("lord."+kind()+".warning"), SoundSource.HOSTILE, 1.6f, .8f + getRandom().nextFloat() * .4f);
      var foes = foes(l);
      var rng = getRandom();
      var target = getTarget();
      if (kind != DIVE && kind != LEAP) getNavigation().stop();
      switch (kind) {
        case LANCES -> {
          for (var p : foes) {
            marks.add(ground(l, p.getX(), p.getZ(), p.getY()));
            var lead = p.getDeltaMovement().scale(18);
            marks.add(ground(l, p.getX() + lead.x, p.getZ() + lead.z, p.getY()));
          }
          if (!foes.isEmpty()) {
            var p = foes.get(rng.nextInt(foes.size()));
            marks.add(ground(l, p.getX() + rng.nextInt(9) - 4, p.getZ() + rng.nextInt(9) - 4, p.getY()));
          }
        }
        case RAIN -> {
          for (var p : foes)
            for (int i = 0; i < 5 + 2 * phase(); i++)
              marks.add(ground(l, p.getX() + rng.nextInt(19) - 9, p.getZ() + rng.nextInt(19) - 9, p.getY()));
        }
        case ECLIPSE -> {
          entityData.set(SHIELD, true);
          eclipses++;
          for (var p : foes) {
            buff(p, MobEffects.DARKNESS, 160, 0);
            say(p, T.tr("§5Eclipse • Slay the Hollow Choir to break the ward."));
          }
          for (int i = 0; i < 3 + eclipses; i++) {
            double a = i * Math.PI * 2 / (3 + eclipses);
            minion(l, ground(l, getX() + Math.cos(a) * 5, getZ() + Math.sin(a) * 5, getY()), i, foes, true);
          }
          l.playSound(null, blockPosition(), SoundEvents.WARDEN_SONIC_CHARGE, SoundSource.HOSTILE, 2, .6f);
        }
        case RING -> marks.add(ground(l, getX(), getZ(), getY()));
        case DIVE -> {
          if (target != null) dive = target.position().add(0, 1, 0);
        }
        case LEAP -> {
          if (target != null) marks.add(ground(l, target.getX(), target.getZ(), target.getY()));
        }
        case VOLLEY -> {
          var from = position().add(0, 1.6, 0);
          for (var p : foes) {
            var to = p.position().add(0, 1, 0).subtract(from).normalize();
            for (int i = -1; i <= 1; i++) marks.add(from.add(to.yRot(i * .26f).scale(18)));
          }
        }
        case HOWL -> l.playSound(null, blockPosition(), Sounds.get("boss.roar"), SoundSource.HOSTILE, 3, 1);
        default -> {
          if (kind >= FEATHERS && kind <= WHISTLE) plan(l, foes);
        }
      }
    }

    /** One tick of the running attack. Returns false when it is finished. */
    boolean act(ServerLevel l) {
      clock++;
      var foes = foes(l);
      int hue = kindData().hue;
      switch (attack) {
        case LANCES -> {
          if (clock == 1) for (var m : marks) prop(l, m, Fx.Shape.SIGIL, 30, 1.25f);
          if (clock == 25) for (var m : marks) prop(l, m, Fx.Shape.LANCE, 22, 1.3f);
          if (clock < 30) {
            if (clock % 3 == 0)
              for (var m : marks) {
                ring(l, m, 2.5, hue, 14);
                var from = position().add(0, 2.4, 0);
                for (int i = 1; i <= 6; i++) {
                  var v = from.lerp(m, i / 6.);
                  l.sendParticles(ParticleTypes.END_ROD, v.x, v.y, v.z, 1, 0, 0, 0, 0);
                }
              }
          } else if (clock == 30) {
            for (var m : marks) {
              l.sendParticles(ParticleTypes.SONIC_BOOM, m.x, m.y + 1, m.z, 1, 0, 0, 0, 0);
              l.sendParticles(ParticleTypes.END_ROD, m.x, m.y + 1, m.z, 30, .8, 1.5, .8, .1);
              for (var p : foes) if (p.distanceToSqr(m) < 7.3) strike(l, p, 10);
            }
            l.playSound(null, blockPosition(), SoundEvents.TRIDENT_THUNDER.value(), SoundSource.HOSTILE, 1.5f, 1.5f);
          }
        }
        case RAIN -> {
          if (clock == 1) for (var m : marks) prop(l, m, Fx.Shape.SIGIL, 40, .9f);
          if (clock >= 28 && (clock - 28) % 2 == 0 && (clock - 28) / 2 < marks.size()) prop(l, marks.get((clock - 28) / 2), Fx.Shape.BLADE, 24, 1f);
          if (clock < 36) {
            if (clock % 4 == 0) for (var m : marks) ring(l, m, 2, hue, 10);
          } else {
            int i = (clock - 36) / 2;
            if ((clock - 36) % 2 == 0 && i < marks.size()) {
              var m = marks.get(i);
              l.sendParticles(ParticleTypes.EXPLOSION, m.x, m.y + .5, m.z, 2, .5, .2, .5, 0);
              l.sendParticles(kind() == 3 || kind() == 6 ? ParticleTypes.FLAME : ParticleTypes.SOUL_FIRE_FLAME, m.x, m.y + .3, m.z, 24, .7, .3, .7, .05);
              l.playSound(null, BlockPos.containing(m), SoundEvents.GENERIC_EXPLODE.value(), SoundSource.HOSTILE, .7f, 1.4f);
              for (var p : foes)
                if (p.distanceToSqr(m) < 4.8) {
                  strike(l, p, 8);
                  if (kind() == 3 || kind() == 6) p.igniteForSeconds(4);
                  else buff(p, MobEffects.WITHER, 60, 0);
                }
            }
          }
        }
        case ECLIPSE -> {
          if (clock == 1) prop(l, position(), Fx.Shape.SIGIL, 58, 2.2f);
          if (clock % 10 == 0) ring(l, position(), 2.2, hue, 20);
        }
        case RING -> {
          var c = marks.getFirst();
          if (clock == 1) prop(l, c, Fx.Shape.SIGIL, 16, 1.6f);
          if (clock == 15) {
            prop(l, c, Fx.Shape.PILLAR, 14, 1.1f);
            prop(l, c, Fx.Shape.RING, 30, 13f);
          }
          if (clock < 15) ring(l, c, 1.5, hue, 24);
          else {
            double r = (clock - 15) * .42;
            ring(l, c, r, hue, (int) (20 + r * 8));
            ring(l, c.add(0, .5, 0), r, 0xfff5b4, (int) (10 + r * 4));
            for (var p : foes) {
              double d = Math.sqrt(p.distanceToSqr(c.x, p.getY(), c.z));
              if (p.onGround() && Math.abs(d - r) < 1.1 && Math.abs(p.getY() - c.y) < 4 && p.invulnerableTime == 0) {
                strike(l, p, 9);
                p.push(0, .6, 0);
                p.hurtMarked = true;
              }
            }
            if (clock == 15) l.playSound(null, blockPosition(), SoundEvents.WARDEN_SONIC_BOOM, SoundSource.HOSTILE, 1.5f, .8f);
          }
        }
        case DIVE -> {
          if (clock == 1) prop(l, dive.add(0, -1, 0), Fx.Shape.SIGIL, 24, 1.1f);
          if (clock == 17) prop(l, position(), Fx.Shape.CLAW, 10, 1.3f);
          if (clock < 16) {
            getNavigation().stop();
            if (clock % 2 == 0) line(l, position().add(0, 1.8, 0), dive, 0xff2c50, 10);
          } else if (clock < 26) {
            var to = dive.subtract(position().add(0, 1, 0));
            if (!kindData().flying) to = new Vec3(to.x, 0, to.z);
            if (to.lengthSqr() > 1) setDeltaMovement(to.normalize().scale(kindData().flying ? 1.5 : 1.25).add(0, kindData().flying ? 0 : getDeltaMovement().y, 0));
            l.sendParticles(ParticleTypes.SOUL, getX(), getY() + 1.5, getZ(), 6, .5, .8, .5, .02);
            for (var p : foes)
              if (p.distanceToSqr(position().add(0, 1.5, 0)) < 9 && p.invulnerableTime == 0) {
                strike(l, p, 12);
                var away = p.position().subtract(position()).normalize();
                p.push(away.x * 1.2, .5, away.z * 1.2);
                p.hurtMarked = true;
              }
          }
        }
        case DRAIN -> {
          var target = getTarget();
          if (target == null) return false;
          if (clock == 1) prop(l, position().add(0, getBbHeight() * .7 - .75, 0), Fx.Shape.ORB, 50, .9f);
          var from = position().add(0, getBbHeight() * .7, 0);
          if (clock % 2 == 0) line(l, from, target.position().add(0, 1, 0), clock < 15 ? 0x6a1a2a : hue, 12);
          if (clock >= 15 && clock % 10 == 5 && target instanceof ServerPlayer p && hasLineOfSight(p) && distanceToSqr(p) < 196) {
            strike(l, p, 4);
            Might.healBoss(this, 8);
            l.sendParticles(ParticleTypes.HEART, getX(), getY() + getBbHeight(), getZ(), 2, .3, .2, .3, 0);
          }
        }
        case SUMMON -> {
          if (clock == 1) prop(l, position(), Fx.Shape.SIGIL, 24, 1.8f);
          if (clock == 20)
            for (int i = 0; i < 2 + phase(); i++) {
              double a = i * Math.PI * 2 / (2 + phase());
              minion(l, ground(l, getX() + Math.cos(a) * 3, getZ() + Math.sin(a) * 3, getY()), i, foes, false);
            }
          if (clock < 20 && clock % 4 == 0) ring(l, position(), 3, hue, 18);
        }
        case LEAP -> {
          if (marks.isEmpty()) return false;
          var m = marks.getFirst();
          if (clock == 1) prop(l, m, Fx.Shape.SIGIL, 30, 1.7f);
          if (clock == 30) {
            prop(l, position(), Fx.Shape.RING, 14, 5f);
            prop(l, position(), Fx.Shape.CLAW, 12, 1.5f);
          }
          if (clock < 28 && clock % 3 == 0) ring(l, m, 3.5, hue, 22);
          if (clock == 12) {
            var to = m.subtract(position());
            setDeltaMovement(to.x / 14, .95, to.z / 14);
            hurtMarked = true;
          }
          if (clock == 30) {
            l.sendParticles(ParticleTypes.EXPLOSION, getX(), getY() + .3, getZ(), 6, 1.5, .2, 1.5, 0);
            l.playSound(null, blockPosition(), SoundEvents.GENERIC_EXPLODE.value(), SoundSource.HOSTILE, 1.2f, .7f);
            for (var p : foes)
              if (p.distanceToSqr(this) < 14) {
                strike(l, p, 10);
                p.push(0, .7, 0);
                p.hurtMarked = true;
              }
          }
        }
        case HOWL -> {
          if (clock < 15 && clock % 3 == 0) ring(l, position(), clock * .8, hue, 26);
          if (clock == 3) prop(l, position(), Fx.Shape.SIGIL, 14, 1.4f);
          if (clock == 15) {
            prop(l, position(), Fx.Shape.RING, 22, 12f);
            for (var p : foes)
              if (p.distanceToSqr(this) < 144) {
                buff(p, MobEffects.SLOWNESS, 80, 1);
                buff(p, MobEffects.WEAKNESS, 80, 0);
              }
            buff(this, MobEffects.SPEED, 160, 1);
            buff(this, MobEffects.STRENGTH, 160, 0);
          }
        }
        case VOLLEY -> {
          var from = position().add(0, 1.6, 0);
          if (clock < 25) {
            if (clock % 3 == 0) for (var m : marks) line(l, from, m, 0x6a4a1a, 14);
          } else if (clock == 25) {
            l.playSound(null, blockPosition(), SoundEvents.CROSSBOW_SHOOT, SoundSource.HOSTILE, 1.5f, .8f);
            for (var m : marks) {
              prop(l, m.add(0, -.75, 0), Fx.Shape.ORB, 12, .7f);
              line(l, from, m, hue, 30);
              var dir = m.subtract(from);
              double len = dir.length();
              for (var p : foes) {
                var rel = p.position().add(0, 1, 0).subtract(from);
                double t = Math.clamp(rel.dot(dir) / (len * len), 0, 1);
                if (rel.subtract(dir.scale(t)).lengthSqr() < 1.2 && p.invulnerableTime == 0) {
                  strike(l, p, 8);
                  p.igniteForSeconds(3);
                }
              }
            }
          }
        }
        case FEATHERS -> feathers(l, foes);
        case THORNS -> thorns(l, foes);
        case ICE_RUN -> iceRun(l, foes);
        case CONSECRATE -> consecrate(l, foes);
        case TENDRILS -> tendrils(l, foes);
        case REND -> rend(l, foes);
        case PYRE -> pyre(l, foes);
        case FISSURE -> fissure(l, foes);
        case RIFT -> rift(l, foes);
        case AXE_HURL -> axeHurl(l, foes);
        case ROOTS -> SeatKit.roots(this, l, foes);
        case SENTENCE -> SeatKit.sentence(this, l, foes);
        case WRIT -> SeatKit.writ(this, l, foes);
        case MOONFALL -> WolfKit.moonfall(this, l, foes);
        case SCENT -> WolfKit.scent(this, l, foes);
        case BRIAR -> WolfKit.briar(this, l, foes);
        case DEAD_EYE -> HunterKit.deadEye(this, l, foes);
        case ORRERY -> HunterKit.orrery(this, l, foes);
        case WHISTLE -> HunterKit.whistle(this, l, foes);
        default -> {}
      }
      return clock < LENGTH[attack];
    }

    @Override
    protected void customServerAiStep(ServerLevel l) {
      super.customServerAiStep(l);
      if (Seat.waiting(this)) {
        setTarget(null);
        getNavigation().stop();
        Seat.siegeTick(this, l);
        return;
      }
      BossGuard.tick(this, l);
      bar().setProgress(getHealth() / getMaxHealth());
      var foes = foes(l);
      SeatKit.tick(this, l, foes);
      WolfKit.tick(this, l, foes);
      HunterKit.tick(this, l, foes);
      if (getTarget() == null || !getTarget().isAlive() || tickCount % 100 == 0)
        setTarget(foes.isEmpty() ? null : foes.get(getRandom().nextInt(foes.size())));
      var target = getTarget();
      // The ward falls when the choir is dead, or after thirty seconds.
      if (shielded()
          && (attack != ECLIPSE || clock > 40)
          && (rest > 600
              || l.getEntitiesOfClass(LivingEntity.class, getBoundingBox().inflate(48), m -> m.getPersistentData().getIntOr("noctisChoir", -1) == getId() && m.getPersistentData().contains("noctisEclipsed")).isEmpty())) {
        entityData.set(SHIELD, false);
        for (var p : foes) say(p, T.tr("§dThe ward breaks."));
        l.playSound(null, blockPosition(), Sounds.get("boss.ward_break"), SoundSource.HOSTILE, 2, 1);
      }
      if (attack != 0) {
        if (!act(l)) {
          attack = 0;
          entityData.set(ATTACK, 0);
          rest = 0;
        }
      } else {
        rest++;
        int phase = phase();
        int wait = shielded() ? 70 : phase == 1 ? 70 : phase == 2 ? 55 : 40;
        if (target != null && rest >= wait) {
          if ((kind() == 0 || kind() == 8) && !shielded() && eclipses < phase - 1) begin(l, ECLIPSE);
          else {
            int[] pool = SeatKit.pool(this, kindData().pools[phase - 1]);
            begin(l, pool[getRandom().nextInt(pool.length)]);
          }
        }
      }
      if (shielded()) rest++;
      if (target == null && tickCount % 20 == 0) heal(4);
      if (!kindData().flying) return;
      // Hover: orbit the target, or return home when nobody is left.
      if (attack == DIVE && clock >= 16) return;
      Vec3 want;
      if (target != null) {
        orbit += .012 * (phase() == 3 ? 1.6 : 1);
        double radius = attack == RING ? 0 : 7;
        var g = ground(l, target.getX(), target.getZ(), target.getY());
        want = new Vec3(target.getX() + Math.cos(orbit) * radius, g.y + (attack == RING ? 1.2 : 4), target.getZ() + Math.sin(orbit) * radius);
        if (attack == RING && !marks.isEmpty()) want = marks.getFirst().add(0, 1.2, 0);
        getLookControl().setLookAt(target, 30, 30);
        double dx = target.getX() - getX(), dz = target.getZ() - getZ();
        setYRot((float) (Math.atan2(dz, dx) * 180 / Math.PI) - 90);
        yBodyRot = getYRot();
      } else want = home == null ? position() : home.getCenter().add(0, 4, 0);
      var step = want.subtract(position());
      double speed = Math.min(.5, step.length() * .08);
      setDeltaMovement(step.lengthSqr() < .01 ? Vec3.ZERO : step.normalize().scale(speed));
    }

    /**
     * Gear and rare drops. The armour set follows the killer's bloodline when they have one;
     * tier follows the boss: trials drop Adept, elders Ascendant, Vharn and Nyx Exalted, the
     * Seraph Eternal. Gear may arrive with a rune already set.
     */
    void treasure(ServerLevel l, int kind, ServerPlayer killer) {
      var r = getRandom();
      int line = killer == null ? -1 : Bloodline.line(killer);
      int pact = kind == 9 ? 2 : kind >= 1 && kind <= 3 ? kind : kind >= 4 && kind <= 6 ? kind - 3 : killer != null && Noctis.get(killer, "path") > 0 ? Noctis.get(killer, "path") : 1 + r.nextInt(3);
      if (kind == 9) line = Bloodline.BJORN;
      else if (line < 0 || Bloodline.pact(line) != pact) line = Bloodline.linesOf(pact)[r.nextInt(Bloodline.linesOf(pact).length)];
      if (kind >= 10) line = Seat.ofKind(kind).line();
      int tier = kind == 0 ? 4 : kind == 7 || kind == 8 || kind >= 10 ? 3 : kind <= 3 || kind == 9 ? 2 : 1;
      int gearChance = kind == 0 ? 100 : kind <= 3 || kind == 9 || kind >= 10 ? 55 : kind >= 7 ? 45 : 35;
      if (r.nextInt(100) < gearChance) {
        String[] parts = {"helmet", "chestplate", "leggings", "boots", "blade"};
        var stack = new ItemStack(Foundry.item(Foundry.TIERS[tier] + Bloodline.LINES[line].id() + "_" + parts[r.nextInt(parts.length)]));
        if (r.nextInt(3) == 0) Runes.set(stack, java.util.List.of(r.nextInt(12)));
        spawnAtLocation(l, stack);
      }
      String[] weapons = switch (kind) {
        case 0 -> new String[] {"last_night", "eclipse_handcannon", "starfall_bow", "eclipse_ward"};
        case 7 -> new String[] {"gehenite_reaper", "ember_pistol", "dragonmouth", "gehenite_bulwark"};
        case 8 -> new String[] {"starfall_bow", "eclipse_handcannon", "gehenite_arbalest", "eclipse_ward"};
        case 1, 2, 3, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18 -> new String[] {Bloodline.LINES[line].weapon()};
        default -> new String[] {"sanguine_scythe", "bone_recurve", "pepperbox_revolver", "vesper_aegis", "dawn_pavise", "repeating_crossbow"};
      };
      if (r.nextInt(100) < (kind == 0 ? 40 : kind <= 3 ? 30 : 25)) spawnAtLocation(l, new ItemStack(Foundry.item(weapons[r.nextInt(weapons.length)])));
      String[] rare = switch (kind) {
        case 0 -> new String[] {"seraph_feather", "inquisitor_rosary", "primordial_core"};
        case 1 -> new String[] {"fang_pendant", "blood_moon_pendant"};
        case 2 -> new String[] {"wolfking_torc", "pelt_totem"};
        case 3 -> new String[] {"zealots_seal", "inquisitor_rosary"};
        case 7 -> new String[] {"ember_heart", "bone_ward"};
        case 8 -> new String[] {"ghostlight_locket", "blood_moon_pendant"};
        default -> new String[] {"oath_" + Bloodline.LINES[line].id(), "grave_charm"};
      };
      if (r.nextInt(100) < (kind == 0 ? 25 : 12)) spawnAtLocation(l, new ItemStack(Foundry.item(rare[r.nextInt(rare.length)])));
    }

    void drop(ServerLevel l, String id, int count) {
      spawnAtLocation(l, new ItemStack(Foundry.item(id), count));
    }

    @Override
    public void die(DamageSource source) {
      if (level() instanceof ServerLevel server) BossGuard.overVoid(this, server);
      super.die(source);
      if (bar != null) bar.removeAllPlayers();
      if (!(level() instanceof ServerLevel l)) return;
      int kind = kind();
      Seat.fell(this, l, source);
      BossGuard.slain(this, l, source);
      if (kind == 0) {
        drop(l, "primordial_core", 3);
        drop(l, "eclipse_shard", 4);
      } else if (kind == 7) {
        BossGuard.grant(this, l, source, "cinder_heart");
        drop(l, "ember_core", 4);
        drop(l, "ichor", 4);
        drop(l, "blank_rune", 2);
      } else if (kind == 8) {
        BossGuard.grant(this, l, source, "void_eye");
        drop(l, "ectoplasm", 4);
        drop(l, "eclipse_shard", 2);
        drop(l, "blank_rune", 2);
      } else if (kind == 9) {
        drop(l, "beast_pelt", 4);
        drop(l, "elder_heart", 1);
        drop(l, "gehenite_ingot", 2);
        drop(l, "eclipse_shard", 1);
        drop(l, "rune_aegis", 1);
        spawnAtLocation(l, new ItemStack(net.minecraft.world.item.Items.HONEYCOMB, 6));
      } else if (kind >= 10) {
        // the Elder's own kind of trophy: fangs for the vampires' Elders, pelts for the wolves', sigils for the hunters'
        drop(l, new String[] {"", "vampire_fang", "beast_pelt", "zealot_sigil"}[Seat.ofKind(kind).pact()], 4);
        drop(l, "elder_heart", 1);
        drop(l, "gehenite_ingot", 3);
        drop(l, "eclipse_shard", 2);
        drop(l, "blank_rune", 2);
      } else if (kind < 4) {
        drop(l, new String[] {"", "vampire_fang", "beast_pelt", "zealot_sigil"}[kind], 4);
        drop(l, "elder_heart", 1);
        drop(l, "gehenite_ingot", 2);
        drop(l, "eclipse_shard", 1);
        drop(l, "rune_" + new String[] {"", "sanguis", "lupus", "sol"}[kind], 1);
      } else {
        drop(l, "ichor", 3);
        drop(l, "blank_rune", 2);
        drop(l, Foundry.METALS[kind - 4], 4);
        drop(l, new String[] {"vampire_fang", "beast_pelt", "zealot_sigil"}[kind - 4], 2);
      }
      treasure(l, kind, source.getEntity() instanceof ServerPlayer killer ? killer : null);
      l.sendParticles(ParticleTypes.END_ROD, getX(), getY() + 2, getZ(), 120, 1.2, 1.6, 1.2, .2);
      l.playSound(null, blockPosition(), Sounds.get("lord."+kind+".death"), SoundSource.HOSTILE, 3, 1);
      for (var m : l.getEntitiesOfClass(LivingEntity.class, getBoundingBox().inflate(64), m -> m.getPersistentData().getIntOr("noctisChoir", -1) == getId())) m.discard();
      for (var p : l.players()) {
        if (p.distanceToSqr(this) > 4096 || Noctis.get(p, "path") == 0) continue;
        String flag = kind == 0 ? "seraph" : kind == 9 ? "jarl" : kind < 4 || kind >= 10 ? "elders" : kind < 7 ? "trials" : "realms";
        int bit = kind == 0 || kind == 9 ? 1 : 1 << (kind < 4 ? kind - 1 : kind < 7 ? kind - 4 : kind >= 10 ? kind - 7 : kind - 7);
        boolean first = (Noctis.get(p, flag) & bit) == 0;
        if (first) {
          put(p, flag, Noctis.get(p, flag) | bit);
          put(p, "xp", Noctis.get(p, "xp") + (kind == 0 ? 25 : kind < 4 || kind == 9 || kind >= 10 ? 12 : kind < 7 ? 6 : 15));
        }
        if (kind == 0) say(p, T.tr("§5The Hollow Seraph is unmade. Primordial Cores forge Eternal gear."));
        else if (kind == 9) say(p, Seat.is(this) ? SeatText.fellAtSeat(Seat.BJARNULF) : T.tr("§6%s falls. The hall stands, and the Hold will remember who held the door.", kindData().title()));
        else if (kind >= 10) {
          var elder = Seat.ofKind(kind);
          if (!Seat.is(this)) put(p, "rep" + elder.pact(), Noctis.get(p, "rep" + elder.pact()) - 25);
          say(p, Seat.is(this) || !elder.charted() ? SeatText.fellAtSeat(elder) : SeatText.fellInField(elder, Denizens.FACTIONS[elder.faction()].title()));
        } else if (kind < 4) {
          // A challenge at an altar is a Field kill, not a Seat kill: the house resents it, it does not forgive it.
          if (!Seat.is(this)) put(p, "rep" + kind, Noctis.get(p, "rep" + kind) - 25);
          if (Seat.is(this)) say(p, kind == 2 ? SeatText.fellAtSeat(Seat.HRODULF) : kind == 3 ? SeatText.fellAtSeat(Seat.ALDRIC) : T.tr("§6%s falls in her own House. The chart of Vesper will remember whose hand it was.", kindData().title()));
          else say(p, T.tr("§6%s falls. %s will not forget who called %s here.", kindData().title(), T.tr(Clans.NAMES[kind]), kindData().title()));
        } else if (kind >= 7)
          say(p, kind == 7 ? T.tr("§6%s falls. Its Cinder Heart will attune the Pilgrim Key.", kindData().title()) : T.tr("§6%s falls. Its Void Eye will attune the Pilgrim Key.", kindData().title()));
        else say(p, first ? T.tr("§6Trial complete • %s is slain. Your blood may now awaken at Blood Level %s.", kindData().title(), Noctis.STAGE_2) : T.tr("§6Trial complete • %s is slain.", kindData().title()));
        if (kind == 0) Road.seraph(p);
        Deeds.award(p, kind == 0 ? "seraph" : kind < 4 || kind == 9 || kind >= 10 ? "elder" : kind < 7 ? "trial" : kind == 7 ? "vharn" : "nyx");
      }
    }
  }
}
