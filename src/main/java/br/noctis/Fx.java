package br.noctis;

import net.minecraft.core.registries.Registries;
import net.minecraft.network.syncher.EntityDataAccessor;
import net.minecraft.network.syncher.EntityDataSerializers;
import net.minecraft.network.syncher.SynchedEntityData;
import net.minecraft.resources.Identifier;
import net.minecraft.resources.ResourceKey;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.damagesource.DamageSource;
import net.minecraft.world.entity.*;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.level.Level;
import net.minecraft.world.phys.Vec3;
import net.neoforged.bus.api.IEventBus;
import net.neoforged.neoforge.event.entity.EntityAttributeCreationEvent;
import net.neoforged.neoforge.registries.DeferredHolder;
import net.neoforged.neoforge.registries.DeferredRegister;

/**
 * The 3D props of boss attacks: bone lances that burst from the floor, blades that fall and stick, claw slashes,
 * ritual circles, shock rings, orbs and pillars of light, plus one signature prop for each boss (feathers, thorns,
 * icicles, sunblades, tendrils, fangs, stakes, geysers, void rifts and a great axe). Each is a small rig (tools/fx_props.py) animated by
 * code in {@link FxRenderer}; the server only places them, with a shape, a palette, a size and a lifetime. They
 * never collide, never take damage and are never saved: the attack itself is still resolved by the boss.
 */
final class Fx {
  enum Shape {
    LANCE, BLADE, CLAW, SIGIL, RING, ORB, PILLAR,
    // Signature props: one fixed rig each, with no palette (the boss's colour is painted into it).
    FEATHER, THORN, ICICLE, SUNBLADE, TENDRIL, FANG, STAKE, GEYSER, RIFT, AXE;

    /** True for the ten signature props, which have a single rig instead of one per palette. */
    boolean signature() {
      return ordinal() >= FEATHER.ordinal();
    }
  }

  /** Rig id of a shape: {@code fx_<shape>_<palette>} for the seven shared props, {@code fx_<shape>} for signature props. */
  static String rig(Shape shape, String palette) {
    String name = "fx_" + shape.name().toLowerCase(java.util.Locale.ROOT);
    return shape.signature() ? name : name + "_" + palette;
  }

  /** The five palettes, by the boss they belong to. */
  /** How many props the server has placed since start-up; the GameTest uses it to see that an attack raised some. */
  static int spawned;

  static final String[] PALETTES = {"crimson", "azure", "gold", "ember", "violet", "verdant", "orchid", "iron"};

  static String paletteOf(String bossRig) {
    return switch (bossRig) {
      case "boss_maren", "boss_gorged" -> "crimson";
      case "boss_hrodulf", "boss_fenrath", "boss_bjarnulf" -> "azure";
      case "boss_aldric" -> "gold";
      case "boss_kael", "boss_vharn" -> "ember";
      case "boss_rada" -> "verdant";
      case "boss_naamah" -> "orchid";
      case "boss_steinar" -> "iron";
      case "boss_oona" -> "azure";
      case "boss_dagan" -> "ember";
      case "boss_hesper" -> "verdant";
      case "boss_dorcas" -> "ember";
      case "boss_quell" -> "azure";
      case "boss_lamb" -> "iron";
      default -> "violet";
    };
  }

  static final DeferredRegister<EntityType<?>> TYPES = DeferredRegister.create(Registries.ENTITY_TYPE, "noctis");
  static final DeferredHolder<EntityType<?>, EntityType<Prop>> TYPE = TYPES.register("fx", () ->
      EntityType.Builder.<Prop>of(Prop::new, MobCategory.MISC).sized(.6f, .6f).clientTrackingRange(12).updateInterval(20)
          .build(ResourceKey.create(Registries.ENTITY_TYPE, Identifier.fromNamespaceAndPath("noctis", "fx"))));

  static void init(IEventBus bus) {
    TYPES.register(bus);
    bus.addListener((EntityAttributeCreationEvent e) -> e.put(TYPE.get(), Mob.createMobAttributes().add(Attributes.MAX_HEALTH, 1).build()));
  }

  /** Places a prop. {@code size} is a multiplier on the model (a ring's size is its final radius in blocks). */
  static Prop spawn(ServerLevel l, Vec3 at, Shape shape, String palette, int life, float size, float yaw) {
    var p = TYPE.get().create(l, EntitySpawnReason.TRIGGERED);
    if (p == null) return null;
    int pal = 0;
    for (int i = 0; i < PALETTES.length; i++) if (PALETTES[i].equals(palette)) pal = i;
    p.getEntityData().set(Prop.SHAPE, shape.ordinal());
    p.getEntityData().set(Prop.PAL, pal);
    p.getEntityData().set(Prop.LIFE, life);
    p.getEntityData().set(Prop.SIZE, size);
    p.snapTo(at.x, at.y, at.z, yaw, 0);
    if (!l.addFreshEntity(p)) return null;
    spawned++;
    return p;
  }

  static Prop spawn(ServerLevel l, Vec3 at, Shape shape, String palette, int life, float size) {
    return spawn(l, at, shape, palette, life, size, 0);
  }

  /** Places a bloodline art prop (see {@link ArtFx}): its behaviour, a yaw, a travel speed and a start angle. */
  static Prop spawnArt(ServerLevel l, ArtFx.Def def, Vec3 at, float size, int life, float yaw, float vh, float vy, float ph) {
    if (!SpellKit.prop()) return null; // the per-tick prop budget (docs/POWERS.md 3)
    var p = TYPE.get().create(l, EntitySpawnReason.TRIGGERED);
    if (p == null) return null;
    p.getEntityData().set(Prop.ART, ArtFx.LIST.indexOf(def));
    p.getEntityData().set(Prop.LIFE, life);
    p.getEntityData().set(Prop.SIZE, size);
    p.getEntityData().set(Prop.YAW, yaw);
    p.getEntityData().set(Prop.VH, vh);
    p.getEntityData().set(Prop.VY, vy);
    p.getEntityData().set(Prop.PH, ph);
    p.snapTo(at.x, at.y, at.z, yaw, 0);
    p.yBodyRot = yaw;
    p.yBodyRotO = yaw;
    p.yHeadRot = yaw;
    p.yHeadRotO = yaw;
    if (!l.addFreshEntity(p)) return null;
    spawned++;
    return p;
  }

  static class Prop extends Mob {
    static final EntityDataAccessor<Integer> SHAPE = SynchedEntityData.defineId(Prop.class, EntityDataSerializers.INT);
    static final EntityDataAccessor<Integer> PAL = SynchedEntityData.defineId(Prop.class, EntityDataSerializers.INT);
    static final EntityDataAccessor<Integer> LIFE = SynchedEntityData.defineId(Prop.class, EntityDataSerializers.INT);
    static final EntityDataAccessor<Float> SIZE = SynchedEntityData.defineId(Prop.class, EntityDataSerializers.FLOAT);
    /** Bloodline art props: the index in {@link ArtFx#LIST} (-1 for the boss props), where it faces, how fast it flies, its phase. */
    static final EntityDataAccessor<Integer> ART = SynchedEntityData.defineId(Prop.class, EntityDataSerializers.INT);
    static final EntityDataAccessor<Float> YAW = SynchedEntityData.defineId(Prop.class, EntityDataSerializers.FLOAT);
    static final EntityDataAccessor<Float> VH = SynchedEntityData.defineId(Prop.class, EntityDataSerializers.FLOAT);
    static final EntityDataAccessor<Float> VY = SynchedEntityData.defineId(Prop.class, EntityDataSerializers.FLOAT);
    static final EntityDataAccessor<Float> PH = SynchedEntityData.defineId(Prop.class, EntityDataSerializers.FLOAT);

    Prop(EntityType<? extends Mob> type, Level level) {
      super(type, level);
      setNoAi(true);
      setInvulnerable(true);
      setNoGravity(true);
      setSilent(true);
      noPhysics = true;
    }

    @Override
    protected void defineSynchedData(SynchedEntityData.Builder b) {
      super.defineSynchedData(b);
      b.define(SHAPE, 0);
      b.define(PAL, 0);
      b.define(LIFE, 20);
      b.define(SIZE, 1f);
      b.define(ART, -1);
      b.define(YAW, 0f);
      b.define(VH, 0f);
      b.define(VY, 0f);
      b.define(PH, 0f);
    }

    /** The art behaviour of this prop, or null for the boss props. */
    ArtFx.Def art() {
      int i = entityData.get(ART);
      return i >= 0 && i < ArtFx.LIST.size() ? ArtFx.LIST.get(i) : null;
    }

    Shape shape() {
      return Shape.values()[Math.clamp(entityData.get(SHAPE), 0, Shape.values().length - 1)];
    }

    String palette() {
      return PALETTES[Math.clamp(entityData.get(PAL), 0, PALETTES.length - 1)];
    }

    @Override
    public void tick() {
      super.tick();
      if (entityData.get(ART) >= 0) {
        // The renderer turns the model with the body: hold it where the cast put it.
        float y = entityData.get(YAW);
        setYRot(y);
        yBodyRot = y;
        yBodyRotO = y;
        yHeadRot = y;
        yHeadRotO = y;
      }
      if (!level().isClientSide() && tickCount >= entityData.get(LIFE)) discard();
    }

    @Override
    public boolean shouldBeSaved() {
      return false;
    }

    @Override
    public boolean isPushable() {
      return false;
    }

    @Override
    public boolean isPickable() {
      return false;
    }

    @Override
    public boolean canBeCollidedWith(Entity other) {
      return false;
    }

    @Override
    public boolean isAttackable() {
      return false;
    }

    @Override
    public boolean hurtServer(ServerLevel level, DamageSource source, float amount) {
      return false;
    }
  }
}
