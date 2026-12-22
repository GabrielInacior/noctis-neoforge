package br.noctis;

import java.util.ArrayList;
import java.util.List;
import java.util.UUID;
import net.minecraft.core.BlockPos;
import net.minecraft.core.particles.DustParticleOptions;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.tags.BlockTags;
import net.minecraft.world.effect.MobEffects;
import net.minecraft.world.entity.EntitySpawnReason;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.EquipmentSlot;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.entity.raid.Raider;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.level.block.BaseTorchBlock;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.CropBlock;
import net.minecraft.world.level.block.DoorBlock;
import net.minecraft.world.level.block.FenceGateBlock;
import net.minecraft.world.level.block.LanternBlock;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.properties.BlockStateProperties;
import net.minecraft.world.level.levelgen.Heightmap;

/**
 * The bodies of a raid (docs/FACTION_AI.md 4.9): which creature stands for each role of each pact, how a wave is
 * composed from the strength of the raid and what the scouts learned of the target's defences, how units are spawned
 * (bounded, only into loaded chunks), how they are ordered every second, and the signature behaviour of each pact:
 * vampires infiltrate and snuff the lights and fog the defenders with blood mist, werewolves hunt the scent in a pack
 * and howl to rally, the Order lays nets and snares, burns and heals.
 *
 * <p>Nothing here reads a wall clock: the raid passes the game time in. Everything is server-thread only.
 */
final class RaidForces {
  private RaidForces() {}

  /** What a body is for. The order is saved in the units' data, so only append. */
  enum Role {
    SHIELD(T.n("Shield wall")),
    ARCHER(T.n("Archers")),
    MYSTIC(T.n("Mystics")),
    FLANKER(T.n("Flankers")),
    SABOTEUR(T.n("Saboteurs")),
    RAM(T.n("Battering rams")),
    COMMANDER(T.n("Commander")),
    CHAMPION(T.n("Champion")),
    SCOUT(T.n("Scouts")),
    INFILTRATOR(T.n("Infiltrators")),
    HEALER(T.n("Healers"));
    final String label;

    Role(String label) {
      this.label = label;
    }

    static Role of(int i) {
      var v = values();
      return v[Math.floorMod(i, v.length)];
    }
  }

  static final int R = Role.values().length;

  /** Where a wave appears, in blocks from the target. Tests shrink it to stay inside the chunks they have loaded. */
  static int RING = 52;
  /** Units one raid may have in the world at once, and all raids together. */
  static final int MAX_UNITS = 40, MAX_TOTAL = 64;
  /** Block reads one defence scan may spend, world edits one raid may make, live fires, nets and snares. */
  static final int SCAN_MAX = 3200, EDIT_BUDGET = 24, MAX_FIRES = 8, MAX_NETS = 3, MAX_SNARES = 3;

  // ------------------------------------------------------------------ what the scouts learn

  /** What a scan of the ground around a home found. Counts are of sampled columns, not of single blocks. */
  static final class Defences {
    static final int LIGHT = 0, DOOR = 1, FENCE = 2, CROP = 3, TIMBER = 4;
    int walls, towers, traps, moat, turrets, doors, crops, lights, reads;
    final int[] side = new int[4];
    final long[] spot = new long[16];
    final byte[] kind = new byte[16];
    int spots;

    boolean empty() {
      return reads == 0;
    }

    void interest(BlockPos p, int k) {
      if (spots >= spot.length) return;
      spot[spots] = p.asLong();
      kind[spots++] = (byte) k;
    }

    /** The side (0 north, 1 east, 2 south, 3 west) with the fewest wall columns. */
    int weakSide() {
      int best = 0;
      for (int i = 1; i < 4; i++) if (side[i] < side[best]) best = i;
      return best;
    }

    /** How hard this home is to take, 0 to 100, with the Blood Level of the owner counting for a little. */
    int rating(int level) {
      double v = 8 + Math.min(walls, 40) + Math.min(towers, 4) * 5 + Math.min(traps, 6) * 4 + Math.min(turrets, 4) * 6 + Math.min(moat, 12) * 1.5 + level * .5;
      return (int) Math.clamp(Math.round(v), 0, 100);
    }

    CompoundTag save() {
      var t = new CompoundTag();
      t.putIntArray("v", new int[] {walls, towers, traps, moat, turrets, doors, crops, lights, reads, side[0], side[1], side[2], side[3], spots});
      long[] sp = new long[spots];
      byte[] kd = new byte[spots];
      System.arraycopy(spot, 0, sp, 0, spots);
      System.arraycopy(kind, 0, kd, 0, spots);
      t.putLongArray("s", sp);
      var ks = new int[spots];
      for (int i = 0; i < spots; i++) ks[i] = kd[i];
      t.putIntArray("k", ks);
      return t;
    }

    static Defences load(CompoundTag t) {
      var d = new Defences();
      var v = t.getIntArray("v").orElse(new int[14]);
      if (v.length < 14) return d;
      d.walls = v[0];
      d.towers = v[1];
      d.traps = v[2];
      d.moat = v[3];
      d.turrets = v[4];
      d.doors = v[5];
      d.crops = v[6];
      d.lights = v[7];
      d.reads = v[8];
      for (int i = 0; i < 4; i++) d.side[i] = v[9 + i];
      var sp = t.getLongArray("s").orElse(new long[0]);
      var ks = t.getIntArray("k").orElse(new int[0]);
      for (int i = 0; i < Math.min(16, Math.min(sp.length, ks.length)); i++) {
        d.spot[i] = sp[i];
        d.kind[i] = (byte) ks[i];
        d.spots++;
      }
      return d;
    }
  }

  private static boolean natural(BlockState s) {
    return s.is(BlockTags.DIRT) || s.is(BlockTags.SAND) || s.is(BlockTags.BASE_STONE_OVERWORLD) || s.is(BlockTags.LEAVES) || s.is(BlockTags.LOGS)
        || s.is(BlockTags.SNOW) || s.is(BlockTags.ICE) || s.is(BlockTags.REPLACEABLE) || s.is(BlockTags.FLOWERS) || s.is(Blocks.GRAVEL) || s.is(Blocks.CLAY) || s.is(BlockTags.TERRACOTTA);
  }

  private static boolean built(BlockState s) {
    return !s.isAir() && s.getFluidState().isEmpty() && !natural(s);
  }

  /**
   * Looks at the ground within 24 blocks of a home on a grid of one column in three and counts what a raider would
   * care about: built walls (and how high), towers, traps, water or lava rings, turrets, doors, crops and lights. Only
   * loaded chunks are read and the number of block reads is capped at {@link #SCAN_MAX}.
   */
  static Defences scan(ServerLevel l, BlockPos c) {
    var d = new Defences();
    var pos = new BlockPos.MutableBlockPos();
    for (int dz = -24; dz <= 24 && d.reads < SCAN_MAX; dz += 3)
      for (int dx = -24; dx <= 24 && d.reads < SCAN_MAX; dx += 3) {
        int x = c.getX() + dx, z = c.getZ() + dz;
        if (!l.hasChunkAt(pos.set(x, c.getY(), z))) continue;
        int ground = l.getHeight(Heightmap.Types.WORLD_SURFACE, x, z) - 1;
        if (Math.abs(ground - c.getY()) > 30) continue;
        int ring = Math.max(Math.abs(dx), Math.abs(dz));
        int run = 0;
        for (int y = ground; y >= ground - 8; y--) {
          var s = l.getBlockState(pos.set(x, y, z));
          d.reads++;
          if (built(s) && !s.is(BlockTags.FLOWERS)) run++;
          else break;
        }
        for (int y = ground - 1; y <= ground + 1; y++) {
          var s = l.getBlockState(pos.set(x, y, z));
          d.reads++;
          if (y == ground && ring >= 4 && !s.getFluidState().isEmpty()) d.moat++;
          var b = s.getBlock();
          if (b == Blocks.TRIPWIRE || b == Blocks.TRIPWIRE_HOOK || s.is(BlockTags.PRESSURE_PLATES) || b == Blocks.CACTUS || b == Blocks.MAGMA_BLOCK || b == Blocks.TNT || b == Blocks.POINTED_DRIPSTONE || b == Blocks.SWEET_BERRY_BUSH || b == Blocks.COBWEB) d.traps++;
          else if (b == Blocks.DISPENSER) d.turrets++;
          else if (b instanceof DoorBlock || b instanceof FenceGateBlock) {
            d.doors++;
            d.interest(pos.immutable(), b instanceof DoorBlock ? Defences.DOOR : Defences.FENCE);
          } else if (b instanceof BaseTorchBlock || b instanceof LanternBlock) {
            d.lights++;
            d.interest(pos.immutable(), Defences.LIGHT);
          } else if (b instanceof CropBlock) {
            d.crops++;
            d.interest(pos.immutable(), Defences.CROP);
          } else if (s.is(BlockTags.FENCES) && y == ground) d.interest(pos.immutable(), Defences.FENCE);
          else if ((s.is(BlockTags.PLANKS) || s.is(BlockTags.WOOL)) && y == ground && ring >= 5) d.interest(pos.immutable(), Defences.TIMBER);
        }
        if (ring >= 6 && run >= 2) {
          d.walls++;
          d.side[Math.abs(dz) > Math.abs(dx) ? (dz < 0 ? 0 : 2) : (dx > 0 ? 1 : 3)]++;
          if (run >= 5) d.towers++;
        }
      }
    return d;
  }

  // ------------------------------------------------------------------ composition

  /** Per pact, the share of a wave given to each role (percent, order of {@link Role}). Archers are not a wolf's way; priests are the Order's. */
  static final int[][] MIX = {
    //   shield archer mystic flanker saboteur ram cmd chmp scout infil healer
    {25, 20, 15, 25, 10, 5, 0, 0, 0, 0, 0},
    {20, 0, 8, 50, 12, 10, 0, 0, 0, 0, 0},
    {30, 25, 8, 0, 15, 7, 0, 0, 0, 0, 15},
  };
  /** Size of a pact's waves: the houses send few and strong, the packs many, the Order a steady line. */
  static final double[] SIZE = {0.85, 1.25, 1.0};
  /** The three waves are not equal: the second is the heaviest, the third the thinnest and the one with the champion. */
  static final double[] WAVE = {1.0, 1.15, 0.9};
  /** Bits in the last slot of a composition: what the raid brought because of what it saw. */
  static final int ADAPT_SAPPERS = 1, ADAPT_CLIMBERS = 2, ADAPT_ARCHERS = 4, ADAPT_SHIELDS = 8, ADAPT_BLIND = 16;

  /**
   * The units of one wave. wave 0 is the column that marches (and carries the commander), 1 and 2 follow; the third
   * wave carries the champion from a strength of 45. {@code known} is what the scouts learned (null or empty when the
   * raid went in blind). Returns R + 1 numbers: a count for every {@link Role} and the adaptation bits.
   */
  static int[] compose(int bloc, int strength, int wave, Defences known, double scale) {
    int[] out = new int[R + 1];
    double total = (3 + strength * .14) * WAVE[Math.clamp(wave, 0, 2)] * SIZE[bloc] * scale;
    int n = (int) Math.clamp(Math.round(total), 3, 18);
    int[] part = new int[R];
    int given = 0;
    double[] rest = new double[R];
    for (int i = 0; i < R; i++) {
      double share = n * MIX[bloc][i] / 100.0;
      part[i] = (int) share;
      rest[i] = share - part[i];
      given += part[i];
    }
    while (given < n) {
      int best = -1;
      for (int i = 0; i < R; i++) if (MIX[bloc][i] > 0 && (best < 0 || rest[i] > rest[best])) best = i;
      part[best]++;
      rest[best] = -1;
      given++;
    }
    System.arraycopy(part, 0, out, 0, R);
    if (known == null || known.empty()) out[R] |= ADAPT_BLIND;
    else {
      if (known.walls >= 14 || known.traps >= 2) {
        out[Role.SABOTEUR.ordinal()] += 2;
        if (bloc == 2) out[Role.RAM.ordinal()]++;
        else out[Role.FLANKER.ordinal()] += 2;
        out[R] |= ADAPT_SAPPERS | (bloc == 2 ? 0 : ADAPT_CLIMBERS);
      }
      if (known.towers >= 2) {
        out[Role.FLANKER.ordinal()] += bloc == 2 ? 0 : 2;
        if (bloc == 2) out[Role.MYSTIC.ordinal()]++;
        out[R] |= ADAPT_CLIMBERS;
      }
      if (known.moat >= 6) {
        out[bloc == 1 ? Role.MYSTIC.ordinal() : Role.ARCHER.ordinal()] += 2;
        out[R] |= ADAPT_ARCHERS;
      }
      if (known.crops >= 6) out[Role.SABOTEUR.ordinal()]++;
      if (known.turrets >= 1) {
        out[Role.SHIELD.ordinal()] += 2;
        out[R] |= ADAPT_SHIELDS;
      }
    }
    if (wave == 0) out[Role.COMMANDER.ordinal()] = 1;
    if (wave == 2 && strength >= 45) out[Role.CHAMPION.ordinal()] = 1;
    return out;
  }

  static int sum(int[] counts) {
    int n = 0;
    for (int i = 0; i < R; i++) n += counts[i];
    return n;
  }

  // ------------------------------------------------------------------ the bodies

  /** The creature and the name of a role in a pact. fiend is the id of a Fiends kind, "" for a vanilla body built by {@link #vanilla}. */
  record Spec(String fiend, int clanRole, String name) {}

  static Spec spec(int bloc, Role role) {
    return switch (bloc) {
      case 0 ->
          switch (role) {
            case SHIELD -> new Spec("grave_knight", 0, T.n("Thrall Knight"));
            case ARCHER -> new Spec("crypt_arbalist", 0, T.n("Bloodbolt Thrall"));
            case MYSTIC -> new Spec("wailing_spirit", 0, T.n("Blood-mist Caster"));
            case FLANKER -> new Spec("vampire_bat", 0, T.n("Blood Bat"));
            case SABOTEUR -> new Spec("ghoul", 0, T.n("Gloom Thrall"));
            case RAM -> new Spec("bloated_corpse", 0, T.n("Bursting Corpse"));
            case COMMANDER -> new Spec("vampire_matriarch", 0, T.n("Blood Matriarch"));
            case CHAMPION -> new Spec("grave_champion", 0, T.n("Blood Duellist"));
            case SCOUT -> new Spec("feral_vampire", 0, T.n("Shadow Spy"));
            case INFILTRATOR -> new Spec("feral_vampire", 0, T.n("Unmasked Guest"));
            case HEALER -> new Spec("grave_herald", 0, T.n("Blood Herald"));
          };
      case 1 ->
          switch (role) {
            case SHIELD -> new Spec("scarred_werewolf", 0, T.n("Scarred Warden"));
            case ARCHER, FLANKER -> new Spec("young_werewolf", 0, T.n("Pack Runner"));
            case MYSTIC -> new Spec("wendigo", 0, T.n("Frost Seer"));
            case SABOTEUR -> new Spec("gravedigger", 0, T.n("Fence-breaker"));
            case RAM -> new Spec("feral_brute", 0, T.n("Wall-breaker"));
            case COMMANDER -> new Spec("packlord_werewolf", 0, T.n("Pack Alpha"));
            case CHAMPION -> new Spec("wild_werewolf", 0, T.n("Moonmad Champion"));
            case SCOUT -> new Spec("feral_scout", 0, T.n("Pack Scout"));
            case INFILTRATOR -> new Spec("feral_scout", 0, T.n("Pack Scout"));
            case HEALER -> new Spec("young_werewolf", 0, T.n("Pack Runner"));
          };
      default ->
          switch (role) {
            case SHIELD -> new Spec("", 0, T.n("Shield-bearer"));
            case ARCHER -> new Spec("", 1, T.n("Crossbow Warden"));
            case MYSTIC -> new Spec("", 2, T.n("Arcanist"));
            case FLANKER -> new Spec("", 1, T.n("Crossbow Warden"));
            case SABOTEUR -> new Spec("zealot_pyrebearer", 0, T.n("Pyre-bearer"));
            case RAM -> new Spec("ravager", 0, T.n("Siege Ram"));
            case COMMANDER -> new Spec("", 0, T.n("Crusader Captain"));
            case CHAMPION -> new Spec("", 0, T.n("Inquisitor"));
            case SCOUT, INFILTRATOR -> new Spec("", 1, T.n("Order Spy"));
            case HEALER -> new Spec("witch", 0, T.n("Field Priest"));
          };
    };
  }

  static int fiendIndex(String id) {
    for (int i = 0; i < Fiends.KINDS.length; i++) if (Fiends.KINDS[i].id().equals(id)) return i;
    return -1;
  }

  private static Mob body(ServerLevel l, Spec s, int bloc, BlockPos pos) {
    if (!s.fiend().isEmpty() && !s.fiend().equals("ravager") && !s.fiend().equals("witch")) {
      int i = fiendIndex(s.fiend());
      return i < 0 ? null : Fiends.HOLDERS.get(i).get().spawn(l, pos, EntitySpawnReason.EVENT);
    }
    if (s.fiend().equals("ravager")) {
      var m = EntityType.RAVAGER.spawn(l, pos, EntitySpawnReason.EVENT);
      if (m != null) m.setCanJoinRaid(false);
      return m;
    }
    if (s.fiend().equals("witch")) {
      var m = EntityType.WITCH.spawn(l, pos, EntitySpawnReason.EVENT);
      if (m != null) m.setCanJoinRaid(false);
      return m;
    }
    return Clans.spawn(l, pos, 3, s.clanRole());
  }

  /** Equipment that tells the Order's soldiers apart (a shield wall, a captain, an inquisitor). Fiends are left alone. */
  private static void dress(Mob m, Role role) {
    if (!(m instanceof Raider)) return;
    switch (role) {
      case SHIELD -> {
        m.setItemSlot(EquipmentSlot.OFFHAND, new ItemStack(Items.SHIELD));
        m.setItemSlot(EquipmentSlot.HEAD, new ItemStack(Items.IRON_HELMET));
        m.setItemSlot(EquipmentSlot.CHEST, new ItemStack(Items.IRON_CHESTPLATE));
      }
      case COMMANDER -> {
        m.setItemSlot(EquipmentSlot.HEAD, new ItemStack(Items.GOLDEN_HELMET));
        m.setItemSlot(EquipmentSlot.CHEST, new ItemStack(Items.CHAINMAIL_CHESTPLATE));
      }
      case CHAMPION -> {
        m.setItemSlot(EquipmentSlot.HEAD, new ItemStack(Items.NETHERITE_HELMET));
        m.setItemSlot(EquipmentSlot.CHEST, new ItemStack(Items.DIAMOND_CHESTPLATE));
      }
      default -> {}
    }
    for (var slot : EquipmentSlot.values()) m.setDropChance(slot, 0f);
  }

  static void boost(Mob m, double health, double damage) {
    var hp = m.getAttribute(Attributes.MAX_HEALTH);
    if (hp != null) Might.setHealth(m, Might.fullHealth(m) * health);
    var dmg = m.getAttribute(Attributes.ATTACK_DAMAGE);
    if (dmg != null && damage != 1) dmg.setBaseValue(dmg.getBaseValue() * damage);
  }

  /**
   * One body of a raid, tagged with the raid, the role, the faction and the wave, never despawning by itself, with the
   * name of its pact's unit. Commander and champion carry the name and trait of a Champion and are stronger.
   */
  static Mob spawn(ServerLevel l, int faction, Role role, BlockPos pos, UUID raid, int wave, Raids.Champion named) {
    int bloc = WorldBrain.bloc(faction);
    var s = spec(bloc, role);
    var m = body(l, s, bloc, pos);
    if (m == null) return null;
    var tag = m.getPersistentData();
    tag.putString("noctisRaid", raid.toString());
    tag.putInt("noctisRole", role.ordinal());
    tag.putInt("noctisRaidF", faction);
    tag.putInt("noctisWave", wave);
    m.setPersistenceRequired();
    dress(m, role);
    var f = Denizens.FACTIONS[faction];
    if (named != null) {
      tag.putInt("noctisTrait", named.trait);
      tag.putInt("noctisTraits", named.mask);
      if (named.nemesis != null) tag.putString("noctisNemesis", named.nemesis.toString());
      tag.putInt("noctisRank", named.rank);
      m.setCustomName(T.col(f.color(), Component_literal(named.name)));
      m.setCustomNameVisible(true);
      boost(m, role == Role.CHAMPION ? 2.2 + named.rank * .3 : 1.8 + named.rank * .2, role == Role.CHAMPION ? 1.3 : 1.1);
      if (role == Role.COMMANDER && bloc == 2) m.setItemSlot(EquipmentSlot.MAINHAND, new ItemStack(Foundry.item("silver_brand")));
      if (named.nemesis != null) NemesisBody.lead(l, m, named.nemesis);
    } else {
      m.setCustomName(T.col(f.color(), T.tr(s.name())));
      m.setCustomNameVisible(false);
      if (role == Role.RAM) boost(m, 1.4, 1.0);
    }
    // Raid bodies rise with the player they march on, eased: they come in numbers (docs/MIGHT.md).
    Might.rezone(m, Might.nearestLevel(l, m.position()), Might.RAID_EASE, false);
    return m;
  }

  private static net.minecraft.network.chat.Component Component_literal(String s) {
    return net.minecraft.network.chat.Component.literal(s);
  }

  // ------------------------------------------------------------------ places

  /** The ground at an angle and distance from a centre, or null when it is not loaded, wet or far above or below. */
  static BlockPos spot(ServerLevel l, BlockPos c, double angle, double radius, int salt) {
    for (int i = 0; i < 6; i++) {
      double r = radius + ((salt * 7 + i * 5) % 9) - 4, a = angle + (((salt * 13 + i * 3) % 11) - 5) * .045;
      var p = new BlockPos((int) Math.round(c.getX() + Math.cos(a) * r), c.getY(), (int) Math.round(c.getZ() + Math.sin(a) * r));
      if (!l.hasChunkAt(p)) continue;
      var g = l.getHeightmapPos(Heightmap.Types.MOTION_BLOCKING_NO_LEAVES, p);
      if (Math.abs(g.getY() - c.getY()) > 24 || !l.getFluidState(g.below()).isEmpty() || !l.getBlockState(g).getFluidState().isEmpty()) continue;
      return g;
    }
    return null;
  }

  /** The direction from the target toward the staging settlement, in radians. */
  static double approach(Raids.Raid r) {
    return Math.atan2(r.oz - r.tz, r.ox - r.tx);
  }

  static double sideAngle(int side) {
    return switch (side) {
      case 0 -> -Math.PI / 2;
      case 1 -> 0;
      case 2 -> Math.PI / 2;
      default -> Math.PI;
    };
  }

  /** Where flankers come from: the weakest side of the home, unless that is the way everybody else comes. */
  static double flankAngle(Raids.Raid r) {
    double a = sideAngle(r.known.weakSide()), ap = approach(r);
    double diff = Math.abs(Math.atan2(Math.sin(a - ap), Math.cos(a - ap)));
    return diff < .6 ? ap + Math.PI / 2 : a;
  }

  /** Spawns a wave around the target. Returns how many bodies came; stops at the caps and wherever the ground is not loaded. */
  static int spawnWave(ServerLevel l, Raids.Raid r, int[] counts, BlockPos c, int total) {
    int made = 0, ap = (int) Math.floorMod(r.seed, 97);
    int wave = r.wave;
    // The named lieutenants come first: a wave that runs short of room or loaded ground loses a runner, never its commander.
    var order = new ArrayList<Role>(List.of(Role.COMMANDER, Role.CHAMPION));
    for (int i = 0; i < R; i++) if (Role.of(i) != Role.COMMANDER && Role.of(i) != Role.CHAMPION) order.add(Role.of(i));
    for (var role : order) {
      int i = role.ordinal();
      if (role == Role.INFILTRATOR || role == Role.SCOUT) continue;
      for (int k = 0; k < counts[i]; k++) {
        if (r.units.size() >= MAX_UNITS || total + made >= MAX_TOTAL) return made;
        double a = role == Role.FLANKER ? flankAngle(r) : approach(r);
        Raids.Champion named = role == Role.COMMANDER ? r.commander : role == Role.CHAMPION ? r.champion : null;
        // A named lieutenant is never given up on: other angles and rings, then the target's own ground, before the wave goes without it.
        int tries = named != null ? 10 : 2;
        Mob m = null;
        for (int t = 0; t < tries && m == null; t++) {
          BlockPos pos = t == 0 ? spot(l, c, a, RING, ap + made * 3 + k)
              : t == 1 ? spot(l, c, a + 1.3, RING - 8, ap + made * 3 + k + 5)
              : t < 7 ? spot(l, c, a + t * .9, RING - 2 * t, ap + t * 11 + k)
              : l.hasChunkAt(c) ? l.getHeightmapPos(Heightmap.Types.MOTION_BLOCKING_NO_LEAVES, c.offset((t - 8) * 2, 0, (t - 8) * 2)) : null;
          if (pos == null) continue;
          m = spawn(l, r.faction, role, pos, r.id, wave, named);
        }
        if (m == null) {
          if (named != null) System.out.println("NOCTIS RAID a named " + role + " could not be placed, wave " + wave + ", target " + c.toShortString());
          continue;
        }
        r.units.add(m.getUUID());
        if (wave != 1) r.sent[i]++;
        made++;
      }
    }
    return made;
  }

  /** Raid bodies alive in this level (all raids): the world cap. */
  static int bodies(ServerLevel l, List<Raids.Raid> all) {
    int n = 0;
    for (var r : all)
      for (var id : r.units) {
        var e = l.getEntity(id);
        if (e != null && e.isAlive()) n++;
      }
    return n;
  }

  // ------------------------------------------------------------------ orders every second

  static boolean due(long now, Mob m, int period) {
    return ((now / 20) + m.getId()) % Math.max(1, period / 20) == 0;
  }

  static Role roleOf(Mob m) {
    return Role.of(m.getPersistentData().getIntOr("noctisRole", 0));
  }

  static boolean unit(net.minecraft.world.entity.Entity e) {
    return e instanceof Mob && !e.getPersistentData().getStringOr("noctisRaid", "").isEmpty();
  }

  static void walk(Mob m, double x, double y, double z, double speed, long now) {
    if (due(now, m, 40) || m.getNavigation().isDone()) m.getNavigation().moveTo(x, y, z, speed);
  }

  /** Orders every live unit of a raid once. Called once a second with the player the raid is after (may be null). */
  static void think(ServerLevel l, Raids.Raid r, long now, ServerPlayer p) {
    var c = new BlockPos(r.tx, r.ty, r.tz);
    int bloc = WorldBrain.bloc(r.faction);
    var live = new ArrayList<Mob>(r.units.size());
    for (var id : r.units) if (l.getEntity(id) instanceof Mob m && m.isAlive()) live.add(m);
    for (var m : live) {
      var role = roleOf(m);
      if (r.rout) {
        double dx = m.getX() - r.tx, dz = m.getZ() - r.tz, len = Math.max(1, Math.sqrt(dx * dx + dz * dz));
        m.setTarget(null);
        walk(m, m.getX() + dx / len * 24, m.getY(), m.getZ() + dz / len * 24, 1.2, now);
        continue;
      }
      switch (role) {
        case SCOUT -> scout(l, r, m, c, p, now);
        case SABOTEUR -> sabotage(l, r, m, c, p, now, bloc);
        case HEALER -> heal(l, r, m, c, p, live, now);
        case COMMANDER -> {
          command(l, r, m, p, live, now, bloc);
          assault(m, r, role, c, p, now, 10);
        }
        case CHAMPION -> {
          champion(l, r, m, p, live, now, bloc);
          assault(m, r, role, c, p, now, 2);
        }
        case MYSTIC -> {
          mystic(l, r, m, p, now, bloc);
          assault(m, r, role, c, p, now, 14);
        }
        case ARCHER -> assault(m, r, role, c, p, now, 14);
        case RAM -> {
          ram(l, r, m, now, bloc);
          assault(m, r, role, c, p, now, 1);
        }
        default -> assault(m, r, role, c, p, now, role == Role.SHIELD ? 4 : 2);
      }
    }
    if (r.phase == Raids.Phase.WAVES) snares(l, r, now);
  }

  /** Every unit goes for the player when they are close, otherwise they walk to their place around the target. */
  private static void assault(Mob m, Raids.Raid r, Role role, BlockPos c, ServerPlayer p, long now, int stand) {
    var t = m.getTarget();
    if (p != null && p.isAlive() && !p.isCreative() && !p.isSpectator() && (t == null || !t.isAlive()) && m.distanceToSqr(p) < 48 * 48 && Math.abs(p.getY() - m.getY()) < 24) m.setTarget(p);
    if (m.getTarget() != null && m.getTarget().isAlive() && m.distanceToSqr(m.getTarget()) < 24 * 24) return;
    double dist = Math.sqrt(m.distanceToSqr(c.getX() + .5, c.getY(), c.getZ() + .5));
    if (dist > stand + 1.5) walk(m, c.getX() + .5, c.getY(), c.getZ() + .5, role == Role.FLANKER ? 1.25 : 1.0, now);
  }

  // ---- scouts

  private static void scout(ServerLevel l, Raids.Raid r, Mob m, BlockPos c, ServerPlayer p, long now) {
    if (m.getPersistentData().getIntOr("noctisSurrender", 0) == 1) return;
    double dist = Math.sqrt(m.distanceToSqr(c.getX() + .5, c.getY(), c.getZ() + .5));
    if (m.getHealth() <= m.getMaxHealth() * .25f) {
      m.getPersistentData().putInt("noctisSurrender", 1);
      m.setNoAi(true);
      m.setTarget(null);
      m.setGlowingTag(true);
      m.setCustomName(T.col(Denizens.FACTIONS[r.faction].color(), T.tr("Surrendered Spy")));
      m.setCustomNameVisible(true);
      if (p != null && p.distanceToSqr(m) < 40 * 40) Noctis.say(p, T.tr("§7The spy sinks to its knees and raises its hands. Speak to it to question it."));
      return;
    }
    m.setTarget(null);
    if (p != null && p.distanceToSqr(m) < 14 * 14) {
      double dx = m.getX() - p.getX(), dz = m.getZ() - p.getZ(), len = Math.max(1, Math.sqrt(dx * dx + dz * dz));
      walk(m, m.getX() + dx / len * 20, m.getY(), m.getZ() + dz / len * 20, 1.3, now);
      return;
    }
    double a = now / 400.0 + m.getId();
    var ring = new BlockPos((int) (c.getX() + Math.cos(a) * 34), c.getY(), (int) (c.getZ() + Math.sin(a) * 34));
    if (dist > 46 || due(now, m, 80)) walk(m, ring.getX() + .5, c.getY(), ring.getZ() + .5, .9, now);
    if (dist <= 56 && due(now, m, 200)) Raids.note(l, r, c);
  }

  // ---- sabotage

  private static boolean wanted(int bloc, int kind) {
    return switch (bloc) {
      case 0 -> kind == Defences.LIGHT || kind == Defences.DOOR;
      case 1 -> kind == Defences.FENCE || kind == Defences.CROP;
      default -> kind == Defences.TIMBER || kind == Defences.CROP;
    };
  }

  private static void sabotage(ServerLevel l, Raids.Raid r, Mob m, BlockPos c, ServerPlayer p, long now, int bloc) {
    var d = r.known;
    int pick = -1, seen = 0;
    for (int i = 0; i < d.spots; i++) {
      // without block damage a saboteur only opens doors
      if (!wanted(bloc, d.kind[i]) || d.kind[i] != Defences.DOOR && !mayDamage(l, m)) continue;
      if (pick < 0 || (seen++ + m.getId()) % 3 == 0) pick = i;
    }
    boolean indoors = p != null && p.distanceToSqr(c.getX(), c.getY(), c.getZ()) < 18 * 18 && !l.canSeeSky(p.blockPosition());
    if (pick < 0 || r.edits >= EDIT_BUDGET) {
      assault(m, r, Role.SABOTEUR, c, p, now, 2);
      return;
    }
    var at = BlockPos.of(d.spot[pick]);
    walk(m, at.getX() + .5, at.getY(), at.getZ() + .5, 1.05, now);
    if (m.distanceToSqr(at.getX() + .5, at.getY(), at.getZ() + .5) > 3.4 * 3.4 || !due(now, m, indoors ? 20 : 40)) return;
    if (act(l, r, at, bloc, d.kind[pick], m)) {
      d.kind[pick] = -1;
      r.edits++;
    }
  }

  /** Raiders touch blocks only when the config allows it and nothing (the mobGriefing gamerule, another mod) forbids this mob. */
  static boolean mayDamage(ServerLevel l, Mob m) {
    return Config.raidBlockDamage() && net.neoforged.neoforge.event.EventHooks.canEntityGrief(l, m);
  }

  /** Breaks a block for a raider, unless a claim mod cancels the break event. */
  private static boolean smash(ServerLevel l, BlockPos at, Mob by) {
    if (!mayDamage(l, by) || by != null && !net.neoforged.neoforge.event.EventHooks.onEntityDestroyBlock(by, at, l.getBlockState(at))) return false;
    return l.destroyBlock(at, false, by);
  }

  /** Sets a fire for a raider, unless a claim mod cancels the placement. */
  private static boolean ignite(ServerLevel l, BlockPos at, Mob by) {
    if (!mayDamage(l, by)) return false;
    var before = net.neoforged.neoforge.common.util.BlockSnapshot.create(l.dimension(), l, at);
    l.setBlock(at, Blocks.FIRE.defaultBlockState(), 3);
    if (!net.neoforged.neoforge.event.EventHooks.onBlockPlace(by, before, net.minecraft.core.Direction.UP)) return true;
    before.restore();
    return false;
  }

  /** One bounded sabotage on one block. Returns true when something changed. */
  static boolean act(ServerLevel l, Raids.Raid r, BlockPos at, int bloc, int kind) {
    return act(l, r, at, bloc, kind, null);
  }

  static boolean act(ServerLevel l, Raids.Raid r, BlockPos at, int bloc, int kind, Mob by) {
    var s = l.getBlockState(at);
    if (s.isAir()) return false;
    switch (bloc) {
      case 0 -> {
        if (kind == Defences.LIGHT) {
          if (!smash(l, at, by)) return false;
          l.playSound(null, at, SoundEvents.FIRE_EXTINGUISH, SoundSource.HOSTILE, 1f, .6f);
          l.sendParticles(ParticleTypes.SMOKE, at.getX() + .5, at.getY() + .5, at.getZ() + .5, 8, .2, .2, .2, .01);
        } else if (s.hasProperty(BlockStateProperties.OPEN) && !s.getValue(BlockStateProperties.OPEN)) {
          l.setBlock(at, s.setValue(BlockStateProperties.OPEN, true), 3);
          l.playSound(null, at, SoundEvents.WOODEN_DOOR_OPEN, SoundSource.HOSTILE, 1f, .7f);
        } else return false;
      }
      case 1 -> {
        if (!smash(l, at, by)) return false;
        l.sendParticles(ParticleTypes.CLOUD, at.getX() + .5, at.getY() + .5, at.getZ() + .5, 6, .3, .3, .3, .02);
      }
      default -> {
        var above = at.above();
        if (kind == Defences.CROP) {
          if (l.getBlockState(at.below()).isAir() || !ignite(l, at, by)) return false;
        } else if (!l.getBlockState(above).isAir() || r.burned >= MAX_FIRES || !ignite(l, above, by)) return false;
        r.burned++;
        l.playSound(null, at, SoundEvents.FIRECHARGE_USE, SoundSource.HOSTILE, 1f, .8f);
      }
    }
    return true;
  }

  /** The guest of a house turns: the gates and doors within reach are opened from inside (at most eight), then the body is a Feral Vampire. */
  static int openFrom(ServerLevel l, Raids.Raid r, BlockPos c, int limit) {
    int opened = 0;
    var pos = new BlockPos.MutableBlockPos();
    for (int dz = -14; dz <= 14 && opened < limit; dz++)
      for (int dx = -14; dx <= 14 && opened < limit; dx++)
        for (int dy = -1; dy <= 3 && opened < limit; dy++) {
          pos.set(c.getX() + dx, c.getY() + dy, c.getZ() + dz);
          if (!l.hasChunkAt(pos)) continue;
          var s = l.getBlockState(pos);
          if ((s.getBlock() instanceof DoorBlock || s.getBlock() instanceof FenceGateBlock) && s.hasProperty(BlockStateProperties.OPEN) && !s.getValue(BlockStateProperties.OPEN)) {
            l.setBlock(pos, s.setValue(BlockStateProperties.OPEN, true), 3);
            l.playSound(null, pos, SoundEvents.WOODEN_DOOR_OPEN, SoundSource.HOSTILE, 1f, .6f);
            opened++;
            r.edits++;
          }
        }
    return opened;
  }

  // ---- rams

  private static void ram(ServerLevel l, Raids.Raid r, Mob m, long now, int bloc) {
    if (bloc == 0 || r.edits >= EDIT_BUDGET || !due(now, m, 40) || !mayDamage(l, m)) return;
    var at = m.blockPosition();
    var pos = new BlockPos.MutableBlockPos();
    for (int dy = 0; dy <= 1; dy++)
      for (int dx = -2; dx <= 2; dx++)
        for (int dz = -2; dz <= 2; dz++) {
          pos.set(at.getX() + dx, at.getY() + dy, at.getZ() + dz);
          var s = l.getBlockState(pos);
          if (s.isAir() || s.getDestroySpeed(l, pos) > 3f || s.getDestroySpeed(l, pos) < 0) continue;
          boolean breakable = s.getBlock() instanceof DoorBlock || s.getBlock() instanceof FenceGateBlock || s.is(BlockTags.PLANKS) || s.is(BlockTags.FENCES) || s.is(BlockTags.WOODEN_DOORS) || s.is(Blocks.GLASS) || s.is(BlockTags.WOODEN_TRAPDOORS);
          if (!breakable) continue;
          if (!smash(l, pos.immutable(), m)) continue;
          l.playSound(null, pos, SoundEvents.WOOD_BREAK, SoundSource.HOSTILE, 1.4f, .6f);
          r.edits++;
          return;
        }
  }

  // ---- healers, commanders, champions, mystics

  private static void heal(ServerLevel l, Raids.Raid r, Mob m, BlockPos c, ServerPlayer p, List<Mob> live, long now) {
    Mob front = null;
    for (var o : live) if (roleOf(o) == Role.SHIELD || roleOf(o) == Role.COMMANDER) front = o;
    if (front != null && m.distanceToSqr(front) > 36) walk(m, front.getX(), front.getY(), front.getZ(), 1.0, now);
    else if (front == null) assault(m, r, Role.HEALER, c, p, now, 8);
    if (!due(now, m, 80)) return;
    int n = 0;
    for (var o : live)
      if (o != m && o.getHealth() < o.getMaxHealth() && o.distanceToSqr(m) < 64) {
        o.heal(5f);
        n++;
        l.sendParticles(ParticleTypes.END_ROD, o.getX(), o.getY() + 1.2, o.getZ(), 4, .2, .3, .2, .02);
      }
    if (n > 0) l.playSound(null, m.blockPosition(), SoundEvents.AMETHYST_BLOCK_CHIME, SoundSource.HOSTILE, 1.2f, 1.4f);
  }

  private static void mystic(ServerLevel l, Raids.Raid r, Mob m, ServerPlayer p, long now, int bloc) {
    if (bloc != 0 || p == null || !due(now, m, 100) || m.distanceToSqr(p) > 14 * 14) return;
    bloodMist(l, p.position().x, p.position().y, p.position().z, p, 1);
  }

  /** A cloud of blood mist: it blinds and slows whoever stands in it and thickens the dark for vampires. */
  static void bloodMist(ServerLevel l, double x, double y, double z, ServerPlayer p, int power) {
    l.sendParticles(new DustParticleOptions(0x8a0018, 1.6f), x, y + 1, z, 26, 1.4, .7, 1.4, 0);
    l.playSound(null, BlockPos.containing(x, y, z), Sounds.get("art.mist"), SoundSource.HOSTILE, 1f, .7f);
    if (p != null && p.distanceToSqr(x, y, z) < 25) {
      Noctis.buff(p, MobEffects.BLINDNESS, 40 * power, 0);
      Noctis.buff(p, MobEffects.SLOWNESS, 60 * power, 0);
    }
  }

  private static void command(ServerLevel l, Raids.Raid r, Mob m, ServerPlayer p, List<Mob> live, long now, int bloc) {
    if (!due(now, m, 400)) return;
    switch (bloc) {
      case 0 -> {
        // the matriarch dominates: whoever meets her eyes within twelve blocks is held for a moment
        if (p != null && p.distanceToSqr(m) < 144 && m.hasLineOfSight(p)) {
          Noctis.buff(p, MobEffects.SLOWNESS, 60, 2);
          Noctis.buff(p, MobEffects.NAUSEA, 100, 0);
          l.sendParticles(ParticleTypes.SOUL, p.getX(), p.getY() + 1, p.getZ(), 14, .3, .6, .3, .02);
          l.playSound(null, m.blockPosition(), Sounds.get("art.bat_swarm"), SoundSource.HOSTILE, 1.5f, .6f);
        }
      }
      case 1 -> {
        // the alpha howls: every wolf within thirty blocks runs and bites harder for ten seconds; a thin pack is joined by two more
        l.playSound(null, m.blockPosition(), Sounds.get("art.howl"), SoundSource.HOSTILE, 5f, .8f);
        int near = 0;
        for (var o : live)
          if (o.distanceToSqr(m) < 900) {
            near++;
            Noctis.buff(o, MobEffects.SPEED, 200, 1);
            Noctis.buff(o, MobEffects.STRENGTH, 200, 0);
          }
        if (near < 5 && r.units.size() < MAX_UNITS - 2 && r.wave > 0 && !NemesisQuirks.is(Nemesis.bodyOf(Nemesis.data(l.getServer()), m), 1, 9)) {
          for (int i = 0; i < 2; i++) {
            var pos = spot(l, m.blockPosition(), approach(r), 8, i + (int) now);
            var w = pos == null ? null : spawn(l, r.faction, Role.FLANKER, pos, r.id, r.wave, null);
            if (w != null) {
              r.units.add(w.getUUID());
              r.sent[Role.FLANKER.ordinal()]++;
            }
          }
        }
      }
      default -> {
        // the captain raises the standard: the line is steadied against blows
        l.playSound(null, m.blockPosition(), SoundEvents.BELL_BLOCK, SoundSource.HOSTILE, 3f, .8f);
        l.playSound(null, m.blockPosition(), SoundEvents.RAID_HORN.value(), SoundSource.HOSTILE, 2f, 1.3f);
        for (var o : live)
          if (o.distanceToSqr(m) < 576) {
            Noctis.buff(o, MobEffects.RESISTANCE, 160, 0);
            l.sendParticles(ParticleTypes.WAX_ON, o.getX(), o.getY() + 1.4, o.getZ(), 3, .2, .3, .2, 0);
          }
      }
    }
  }

  /** A champion's trait: vampires drain, blink or mist; wolves rage, call or harden; the Order burns, smites or endures. */
  private static void champion(ServerLevel l, Raids.Raid r, Mob m, ServerPlayer p, List<Mob> live, long now, int bloc) {
    int mask = traitMask(m);
    for (int trait = 0; trait < 3; trait++) if ((mask & (1 << trait)) != 0) trait(l, r, m, p, live, now, bloc, trait);
  }

  /** The traits a champion plays: the mask of a Nemesis (bits 0 to 2 of its pact's pool), or the single trait of an invented one. */
  static int traitMask(Mob m) {
    var tag = m.getPersistentData();
    return tag.contains("noctisTraits") ? tag.getIntOr("noctisTraits", 0) : 1 << Math.clamp(tag.getIntOr("noctisTrait", 0), 0, 2);
  }

  private static void trait(ServerLevel l, Raids.Raid r, Mob m, ServerPlayer p, List<Mob> live, long now, int bloc, int trait) {
    var t = m.getTarget();
    switch (bloc * 3 + trait) {
      case 1 -> { // shadow-stepper: behind the target every eight seconds
        if (t != null && due(now, m, 160) && m.distanceToSqr(t) > 9 && m.distanceToSqr(t) < 400) {
          var back = t.position().subtract(t.getLookAngle().scale(2));
          l.sendParticles(ParticleTypes.PORTAL, m.getX(), m.getY() + 1, m.getZ(), 20, .3, .6, .3, .2);
          m.teleportTo(back.x, t.getY(), back.z);
          Noctis.buff(m, MobEffects.SLOWNESS, 40, 3);
          Noctis.buff(m, MobEffects.WEAKNESS, 40, 1);
          l.playSound(null, m.blockPosition(), Sounds.get("art.shadowstep"), SoundSource.HOSTILE, 1.2f, .8f);
        }
      }
      case 2 -> { // mist-born: wraps itself in blood mist every ten seconds
        if (!NemesisQuirks.mistless(l, m)) {
          if (p != null && due(now, m, 200) && m.distanceToSqr(p) < 100) bloodMist(l, m.getX(), m.getY(), m.getZ(), p, 2);
          if (m.tickCount % 40 == 0) m.heal(2f);
        }
      }
      case 3 -> { // berserker
        if (m.getHealth() < m.getMaxHealth() * .5f) {
          Noctis.buff(m, MobEffects.STRENGTH, 60, 1);
          Noctis.buff(m, MobEffects.SPEED, 60, 1);
        }
      }
      case 4 -> { // pack-caller
        float hp = m.getHealth() / m.getMaxHealth();
        int stage = hp < .4f ? 2 : hp < .7f ? 1 : 0, done = m.getPersistentData().getIntOr("noctisCalled", 0);
        if (stage > done && r.units.size() < MAX_UNITS - 2) {
          m.getPersistentData().putInt("noctisCalled", stage);
          l.playSound(null, m.blockPosition(), Sounds.get("art.howl"), SoundSource.HOSTILE, 5f, 1f);
          for (int i = 0; i < 2; i++) {
            var pos = spot(l, m.blockPosition(), approach(r), 6, i + stage);
            var w = pos == null ? null : spawn(l, r.faction, Role.FLANKER, pos, r.id, r.wave, null);
            if (w != null) {
              NemesisBody.runner(m, w);
              r.units.add(w.getUUID());
              r.sent[Role.FLANKER.ordinal()]++;
            }
          }
        }
      }
      case 5 -> { // iron-pelt
        Noctis.buff(m, MobEffects.RESISTANCE, 60, 1);
      }
      case 6 -> { // zealot: the target burns while the Inquisitor can see it
        if (t != null && due(now, m, 100) && m.distanceToSqr(t) < 100 && m.hasLineOfSight(t)) {
          t.igniteForSeconds(3);
          l.sendParticles(ParticleTypes.FLAME, t.getX(), t.getY() + 1, t.getZ(), 12, .3, .6, .3, .02);
        }
      }
      case 7 -> { // silver-sworn: a shapeshifter is weakened by the Inquisitor's glare (the blow itself hits harder, see onHit)
        if (t instanceof ServerPlayer sp && due(now, m, 100) && m.distanceToSqr(sp) < 144 && shape(sp)) {
          Noctis.buff(sp, MobEffects.WEAKNESS, 100, 0);
          Noctis.buff(sp, MobEffects.SLOWNESS, 60, 0);
          l.sendParticles(ParticleTypes.END_ROD, sp.getX(), sp.getY() + 1, sp.getZ(), 10, .3, .6, .3, .03);
        }
      }
      case 8 -> Noctis.buff(m, MobEffects.RESISTANCE, 60, 0); // unyielding
      default -> {}
    }
  }

  /** Is this player a creature of the night: a vampire or werewolf pact, or in beast form? */
  static boolean shape(ServerPlayer p) {
    int path = Noctis.get(p, "path");
    return NpcBrain.inForm(p) || path == 1 || path == 2;
  }

  /** A champion's blow: the Blood Duellist drinks a quarter of what it deals. Called with the damage dealt by a raid unit. */
  static void onHit(Mob attacker, LivingEntity victim, float dealt) {
    if (!unit(attacker) || roleOf(attacker) != Role.CHAMPION) return;
    int faction = attacker.getPersistentData().getIntOr("noctisRaidF", 0);
    if (WorldBrain.bloc(faction) == 0 && (traitMask(attacker) & 1) != 0) attacker.heal(dealt * .25f);
  }

  /** The Inquisitor's silver: a shapeshifter takes 40 percent more from a silver-sworn champion. */
  static float incoming(Mob attacker, LivingEntity victim, float amount) {
    if (!unit(attacker) || roleOf(attacker) != Role.CHAMPION || !(victim instanceof ServerPlayer p)) return amount;
    int faction = attacker.getPersistentData().getIntOr("noctisRaidF", 0);
    return WorldBrain.bloc(faction) == 2 && (traitMask(attacker) & 2) != 0 && shape(p) ? amount * 1.4f : amount;
  }

  // ------------------------------------------------------------------ the Order's nets and snares

  /** Lays three cobweb nets and three hidden snares on the approach (the column's side of the target). Returns how many were placed. */
  static int layTraps(ServerLevel l, Raids.Raid r, BlockPos c) {
    int placed = 0;
    for (int i = 0; i < MAX_NETS + MAX_SNARES; i++) {
      double a = approach(r) + (i - 2.5) * .28;
      var pos = spot(l, c, a, Math.max(10, RING - 22) + i, 5 + i);
      if (pos == null || !l.getBlockState(pos).isAir()) continue;
      if (i < MAX_NETS) {
        l.setBlock(pos, Blocks.COBWEB.defaultBlockState(), 3);
        r.nets.add(pos.asLong());
      } else r.snares.add(pos.asLong());
      placed++;
    }
    return placed;
  }

  private static void snares(ServerLevel l, Raids.Raid r, long now) {
    if (r.snares.isEmpty()) return;
    for (var it = r.snares.iterator(); it.hasNext(); ) {
      var at = BlockPos.of(it.next());
      for (var p : l.players()) {
        if (p.isSpectator() || p.distanceToSqr(at.getX() + .5, at.getY(), at.getZ() + .5) > 2.6 * 2.6) continue;
        Noctis.buff(p, MobEffects.SLOWNESS, 100, 2);
        Noctis.buff(p, MobEffects.GLOWING, 160, 0);
        l.playSound(null, at, SoundEvents.CHAIN_BREAK, SoundSource.HOSTILE, 1.4f, .6f);
        l.sendParticles(ParticleTypes.CRIT, at.getX() + .5, at.getY() + .3, at.getZ() + .5, 16, .3, .1, .3, .2);
        Noctis.say(p, T.tr("§6A snare of the Order bites shut on your ankle!"));
        it.remove();
        break;
      }
    }
  }

  /** Takes away the nets, the fire the raid set is left burning on purpose (the world keeps what a raid burned). */
  static void clearTraps(ServerLevel l, Raids.Raid r) {
    for (long n : r.nets) {
      var at = BlockPos.of(n);
      if (l.hasChunkAt(at) && l.getBlockState(at).is(Blocks.COBWEB)) l.setBlock(at, Blocks.AIR.defaultBlockState(), 3);
    }
    r.nets.clear();
    r.snares.clear();
  }

  // ------------------------------------------------------------------ leaving

  /** Takes every loaded unit out of the world (smoke where it stood). Returns how many were removed. */
  static int discardAll(ServerLevel l, Raids.Raid r, boolean smoke) {
    int n = 0;
    for (var id : r.units) {
      var e = l.getEntity(id);
      if (e == null) continue;
      if (smoke) l.sendParticles(ParticleTypes.POOF, e.getX(), e.getY() + 1, e.getZ(), 6, .3, .5, .3, .02);
      e.discard();
      n++;
    }
    for (var id : r.guests) {
      var e = l.getEntity(id);
      if (e != null) e.discard();
    }
    r.units.clear();
    r.guests.clear();
    return n;
  }
}
