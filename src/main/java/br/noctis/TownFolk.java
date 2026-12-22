package br.noctis;

import br.noctis.NpcBrain.Slot;
import java.util.EnumSet;
import java.util.UUID;
import net.minecraft.core.BlockPos;
import net.minecraft.core.registries.Registries;
import net.minecraft.network.syncher.EntityDataAccessor;
import net.minecraft.network.syncher.EntityDataSerializers;
import net.minecraft.network.syncher.SynchedEntityData;
import net.minecraft.resources.Identifier;
import net.minecraft.resources.ResourceKey;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.sounds.SoundEvent;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.InteractionResult;
import net.minecraft.world.damagesource.DamageSource;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.entity.MobCategory;
import net.minecraft.world.entity.PathfinderMob;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.entity.ai.goal.AvoidEntityGoal;
import net.minecraft.world.entity.ai.goal.FloatGoal;
import net.minecraft.world.entity.ai.goal.Goal;
import net.minecraft.world.entity.ai.goal.LookAtPlayerGoal;
import net.minecraft.world.entity.ai.goal.OpenDoorGoal;
import net.minecraft.world.entity.ai.goal.RandomLookAroundGoal;
import net.minecraft.world.entity.monster.Monster;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.level.Level;
import net.neoforged.bus.api.IEventBus;
import net.neoforged.neoforge.event.entity.EntityAttributeCreationEvent;
import net.neoforged.neoforge.registries.DeferredHolder;
import net.neoforged.neoforge.registries.DeferredRegister;

/**
 * An ordinary person of a settlement (docs/POPULATION.md). Not a resident of a trade ({@link Denizens.Denizen}): no shop, no
 * contract, no memory, a far cheaper mind. {@link Populace} creates it when a player comes near the town and takes it away
 * when the players leave; it is never written to the world save. Its face, clothes and tool come from three synced numbers
 * ({@link TownLook}).
 */
class TownFolk extends PathfinderMob {
  static final DeferredRegister<EntityType<?>> TYPES = DeferredRegister.create(Registries.ENTITY_TYPE, "noctis");
  static final DeferredHolder<EntityType<?>, EntityType<TownFolk>> TYPE =
      TYPES.register("townsfolk", () -> EntityType.Builder.of(TownFolk::new, MobCategory.MISC).sized(.6f, 1.95f).eyeHeight(1.62f).clientTrackingRange(6).updateInterval(3)
          .build(ResourceKey.create(Registries.ENTITY_TYPE, Identifier.fromNamespaceAndPath("noctis", "townsfolk"))));

  static void init(IEventBus bus) {
    TYPES.register(bus);
    bus.addListener((EntityAttributeCreationEvent e) -> e.put(TYPE.get(), Mob.createMobAttributes()
        .add(Attributes.MAX_HEALTH, 20).add(Attributes.MOVEMENT_SPEED, .45).add(Attributes.FOLLOW_RANGE, 40).build()));
  }

  static final EntityDataAccessor<Integer> FACTION = SynchedEntityData.defineId(TownFolk.class, EntityDataSerializers.INT);
  static final EntityDataAccessor<Integer> JOB = SynchedEntityData.defineId(TownFolk.class, EntityDataSerializers.INT);
  static final EntityDataAccessor<Integer> SEED = SynchedEntityData.defineId(TownFolk.class, EntityDataSerializers.INT);

  // runtime only: the body is never saved
  UUID settlement;
  int index;
  BlockPos home, work, gather, target;
  Slot slot = Slot.WORK;
  /** While no player is near (until this game time) the body stands where it is and costs next to nothing. */
  long dormantUntil;
  private long pathAt;
  long struck;
  private int failures;

  TownFolk(EntityType<? extends PathfinderMob> type, Level level) {
    super(type, level);
    getNavigation().setCanOpenDoors(true);
  }

  @Override
  protected void defineSynchedData(SynchedEntityData.Builder b) {
    super.defineSynchedData(b);
    b.define(FACTION, 0);
    b.define(JOB, 0);
    b.define(SEED, 0);
  }

  int faction() {
    return Math.clamp(entityData.get(FACTION), 0, Denizens.FACTIONS.length - 1);
  }

  TownLook.Job job() {
    return TownLook.Job.of(entityData.get(JOB));
  }

  int seed() {
    return entityData.get(SEED);
  }

  int bloc() {
    return Denizens.FACTIONS[faction()].clan() - 1;
  }

  void setup(int faction, TownLook.Job job, int seed) {
    entityData.set(FACTION, faction);
    entityData.set(JOB, job.ordinal());
    entityData.set(SEED, seed);
    var f = Denizens.FACTIONS[faction];
    setCustomName(T.col(f.color(), T.k("noctis.ui.folk_name", "%s, %s", TownLook.name(seed), T.tr(job.label))));
    setCustomNameVisible(false);
  }

  @Override
  protected void registerGoals() {
    goalSelector.addGoal(0, new FloatGoal(this));
    goalSelector.addGoal(1, new AvoidEntityGoal<>(this, Monster.class, 8, .6, .75, e -> NpcBrain.threat(e, faction())));
    goalSelector.addGoal(2, new OpenDoorGoal(this, true));
    goalSelector.addGoal(3, new WalkGoal(this));
    goalSelector.addGoal(5, new LookAtPlayerGoal(this, Player.class, 6));
    goalSelector.addGoal(6, new RandomLookAroundGoal(this));
  }

  boolean dormant() {
    return level().getGameTime() < dormantUntil;
  }

  @Override
  public boolean isEffectiveAi() {
    return !dormant() && super.isEffectiveAi();
  }

  @Override
  public boolean shouldBeSaved() {
    return false;
  }

  @Override
  public boolean removeWhenFarAway(double d) {
    return false;
  }

  @Override
  protected void customServerAiStep(ServerLevel level) {
    super.customServerAiStep(level);
    if ((level.getGameTime() + getId()) % 40 == 0) Populace.routine(this, level);
  }

  /** Walks to where the routine wants it, never asking for a path more than once every few seconds. */
  static final class WalkGoal extends Goal {
    final TownFolk f;

    WalkGoal(TownFolk f) {
      this.f = f;
      setFlags(EnumSet.of(Flag.MOVE));
    }

    private boolean arrived() {
      double dx = f.getX() - (f.target.getX() + .5), dz = f.getZ() - (f.target.getZ() + .5);
      return dx * dx + dz * dz <= 4 && Math.abs(f.getY() - f.target.getY()) <= 2.5;
    }

    @Override
    public boolean canUse() {
      return f.target != null && f.level().getGameTime() >= f.pathAt && !arrived();
    }

    @Override
    public boolean canContinueToUse() {
      return f.target != null && !arrived() && !f.getNavigation().isDone();
    }

    @Override
    public void start() {
      boolean run = f.slot == Slot.SHELTER;
      long pt = Perf.t();
      boolean ok = f.getNavigation().moveTo(f.target.getX() + .5, f.target.getY(), f.target.getZ() + .5, run ? 1.0 : .45);
      Perf.end(">TownFolk.moveTo", pt);
      f.failures = ok ? 0 : f.failures + 1;
      f.pathAt = f.level().getGameTime() + (ok ? 60 : 300);
    }
  }

  @Override
  public InteractionResult mobInteract(Player player, InteractionHand hand) {
    if (hand != InteractionHand.MAIN_HAND || !isAlive()) return super.mobInteract(player, hand);
    if (player instanceof ServerPlayer p) {
      getNavigation().stop();
      getLookControl().setLookAt(p, 30, 30);
      pathAt = level().getGameTime() + 60;
      TownBarks.speak(p, this);
    }
    return InteractionResult.SUCCESS;
  }

  boolean failuresHigh() {
    return failures >= 3;
  }

  String voice() {
    return Denizens.FACTIONS[faction()].id().equals("bjorn") ? "norse" : Voices.PACT[Denizens.FACTIONS[faction()].clan()];
  }

  @Override
  public int getAmbientSoundInterval() {
    return 600;
  }

  @Override
  protected SoundEvent getAmbientSound() {
    return Sounds.get("npc." + voice() + ".ambient");
  }

  @Override
  protected SoundEvent getHurtSound(DamageSource source) {
    return Sounds.get("npc." + voice() + ".hurt");
  }

  @Override
  protected SoundEvent getDeathSound() {
    return Sounds.get("npc." + voice() + ".death");
  }
}
