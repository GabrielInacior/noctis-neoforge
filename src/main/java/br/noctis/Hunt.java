package br.noctis;

import br.noctis.Quest.Kind;
import br.noctis.Quest.Objective;
import br.noctis.Quest.State;
import java.util.ArrayList;
import java.util.LinkedHashSet;
import java.util.List;
import java.util.Random;
import java.util.UUID;
import net.minecraft.core.BlockPos;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.core.registries.Registries;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.Identifier;
import net.minecraft.resources.ResourceKey;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.tags.BiomeTags;
import net.minecraft.world.Difficulty;
import net.minecraft.world.entity.EntitySpawnReason;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.entity.MobCategory;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.entity.ai.village.poi.PoiManager;
import net.minecraft.world.entity.ai.village.poi.PoiTypes;
import net.minecraft.world.entity.item.ItemEntity;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.LightLayer;
import net.minecraft.world.level.levelgen.Heightmap;
import net.neoforged.neoforge.common.NeoForge;
import net.neoforged.neoforge.event.entity.EntityJoinLevelEvent;
import net.neoforged.neoforge.server.ServerLifecycleHooks;

/**
 * The two kinds of quest (docs/QUESTS.md). A TARGETED quest has a place (or a person) marked on the map; what waits there appears only when
 * the player travels to it, out of sight, never when the quest is accepted. An OPEN SEARCH quest spawns nothing and marks nothing: the
 * creatures and goods are found in the world, and the journal says where. This class picks the hunting grounds, raises the packs and camps,
 * keeps them across a reload, removes them when the quest ends and writes the "where and how" lines.
 */
final class Hunt {
  private Hunt() {}

  /** A pack creature carries "quest id|generation": an older generation found on disk is a leftover and is not let back in. */
  static final String TAG = "noctisHunt", GUARD = "guard";
  /** The ground wakes when the player is this close (blocks, flat). Every generator puts it farther than that from the giver. */
  static final int WAKE = 96;
  /** Radius of the marked area of a nest; kills of its creature inside it count. */
  static final int AREA = 48;
  /** Never more than this many of one quest alive, nor this many hunt creatures around one ground. */
  static final int PACK = 8, CROWD = 32;
  /** Seconds a ground stays empty before the rest of the pack comes back. */
  static final int REGATHER = 10;
  /** Nobody appears closer than this to a player, and closer than FAR only out of sight. */
  static final int NEAR = 24, FAR = 72;

  /** Tests force a cull to be a nest (true) or an open search (false). */
  static Boolean nestOverride;

  static void init() {
    NeoForge.EVENT_BUS.addListener(Hunt::joined);
  }

  // ------------------------------------------------------------------ the two kinds

  static boolean targeted(Quest q) {
    return switch (q.template) {
      case "supply", "amends" -> false;
      case "cull" -> !q.param("nest").isEmpty();
      default -> true;
    };
  }

  /** The label every offer and journal entry carries. */
  static Component label(Quest q) {
    return targeted(q) ? T.tr("Targeted") : T.tr("Open search");
  }

  static Component typeLine(Quest q) {
    if (!targeted(q)) return T.tr("Open search: nothing is marked and nothing is summoned. Find it in the world.");
    return switch (q.template) {
      case "succession", "masquerade" -> T.tr("Targeted: a particular person, marked on your map.");
      default -> T.tr("Targeted: a marked ground. Travel there; nothing happens until you do.");
    };
  }

  // ------------------------------------------------------------------ choosing the ground

  /** A spot between min and max blocks from the start that is dry land, away from settlements and from players' homes. Uses only the generator: chunks stay unloaded. */
  static BlockPos ground(ServerLevel l, Random rng, BlockPos from, int min, int max) {
    BlockPos last = from;
    var brain = WorldBrain.get(l.getServer());
    for (int tries = 0; tries < 32; tries++) {
      double a = rng.nextDouble() * Math.PI * 2, r = min + rng.nextDouble() * (max - min);
      last = from.offset((int) Math.round(Math.cos(a) * r), 0, (int) Math.round(Math.sin(a) * r));
      if (!l.getWorldBorder().isWithinBounds(last)) continue;
      var biome = l.getUncachedNoiseBiome(last.getX() >> 2, l.getSeaLevel() >> 2, last.getZ() >> 2);
      if (biome.is(BiomeTags.IS_OCEAN) || biome.is(BiomeTags.IS_RIVER)) continue;
      if (brain.nearest(l.dimension().identifier(), last.getX(), last.getZ(), 64) != null) continue;
      if (home(l, last, 96)) continue;
      return last;
    }
    return last;
  }

  private static boolean home(ServerLevel l, BlockPos at, int within) {
    for (var p : l.getServer().getPlayerList().getPlayers()) {
      var r = p.getRespawnConfig();
      if (r == null) continue;
      var g = r.respawnData().globalPos();
      if (g.dimension() != l.dimension()) continue;
      double dx = g.pos().getX() - at.getX(), dz = g.pos().getZ() - at.getZ();
      if (dx * dx + dz * dz < (double) within * within) return true;
    }
    return false;
  }

  /** The floor of a column a creature can stand on: loaded, solid, dry, two blocks of air, not lit by lamps, no bed nearby. Null when the column will not do. */
  static BlockPos stand(ServerLevel l, int x, int z) {
    if (!l.hasChunkAt(new BlockPos(x, 0, z))) return null;
    var at = new BlockPos(x, l.getHeight(Heightmap.Types.MOTION_BLOCKING_NO_LEAVES, x, z), z);
    if (l.dimensionType().hasCeiling()) {
      at = null;
      for (int y = 100; y > l.getMinY() + 1 && at == null; y--) if (clear(l, new BlockPos(x, y, z))) at = new BlockPos(x, y, z);
      if (at == null) return null;
    }
    if (!clear(l, at) || l.getBrightness(LightLayer.BLOCK, at) >= 8) return null;
    if (l.getPoiManager().getCountInRange(h -> h.is(PoiTypes.HOME), at, 24, PoiManager.Occupancy.ANY) > 0) return null;
    return at;
  }

  private static boolean clear(ServerLevel l, BlockPos at) {
    var below = l.getBlockState(at.below());
    return !below.getCollisionShape(l, at.below()).isEmpty() && below.getFluidState().isEmpty()
        && l.getBlockState(at).getCollisionShape(l, at).isEmpty() && l.getBlockState(at).getFluidState().isEmpty()
        && l.getBlockState(at.above()).getCollisionShape(l, at.above()).isEmpty();
  }

  /** Would a player see a creature appear here? Too close always counts; far enough never does; between, only in front of them and in the open. */
  static boolean unseen(ServerLevel l, BlockPos at) {
    var target = at.getCenter().add(0, .5, 0);
    for (var p : l.players()) {
      double d = p.getEyePosition().distanceTo(target);
      if (d < NEAR) return false;
      if (d >= FAR) continue;
      if (target.subtract(p.getEyePosition()).normalize().dot(p.getLookAngle()) < .1) continue;
      var hit = l.clip(new net.minecraft.world.level.ClipContext(p.getEyePosition(), target, net.minecraft.world.level.ClipContext.Block.VISUAL, net.minecraft.world.level.ClipContext.Fluid.NONE, p));
      if (hit.getType() == net.minecraft.world.phys.HitResult.Type.MISS) return false;
    }
    return true;
  }

  /** An unseen place to stand between min and max blocks from a centre, or null (ask again a second later). */
  static BlockPos hidden(ServerLevel l, int x, int z, int min, int max, Random rng) {
    for (int tries = 0; tries < 24; tries++) {
      double a = rng.nextDouble() * Math.PI * 2, r = min + rng.nextDouble() * (max - min);
      var at = stand(l, x + (int) Math.round(Math.cos(a) * r), z + (int) Math.round(Math.sin(a) * r));
      if (at != null && unseen(l, at)) return at;
    }
    return null;
  }

  /** Inside the camp when possible; around it when the player already stands in it. */
  static BlockPos camp(ServerLevel l, int x, int z, Random rng) {
    var at = hidden(l, x, z, 0, 14, rng);
    return at != null ? at : hidden(l, x, z, NEAR, 40, rng);
  }

  /** No column of the whole camp can hold anything (water, lava, lamps everywhere): the trail moves on, so the quest is never stuck. */
  static boolean moved(ServerPlayer p, Quest q, Objective o, int x, int z, Random rng) {
    var l = (ServerLevel) p.level();
    for (int dx = -36; dx <= 36; dx += 6)
      for (int dz = -36; dz <= 36; dz += 6) {
        if (!l.hasChunkAt(new BlockPos(x + dx, 0, z + dz)) || stand(l, x + dx, z + dz) != null) return false;
      }
    var to = ground(l, rng, new BlockPos(x, 0, z), 72, 120);
    if (o.radius > 0) o.at(o.dim, to.getX(), 0, to.getZ(), o.radius);
    q.param("x", Integer.toString(to.getX()));
    q.param("z", Integer.toString(to.getZ()));
    Quests.dirty(Quests.server(p));
    Noctis.say(p, T.tr("§7The trail leads on: the mark on your map has moved."));
    return true;
  }

  // ------------------------------------------------------------------ the world, once a second

  static void tick(MinecraftServer s, ServerPlayer p, QuestData.Book b, long now) {
    for (var q : b.quests) {
      if (q.state != State.ACTIVE) continue;
      var o = DialogueQuests.current(q);
      if (o == null) continue;
      if (o.kind == Kind.KILL_MOB && !q.param("nest").isEmpty()) nest(p, q, o);
      else if (o.kind == Kind.FETCH_ITEM && q.template.equals("relic")) relic(p, q, o, now);
    }
  }

  private static double flat(ServerPlayer p, int x, int z) {
    return Math.hypot(p.getX() - x, p.getZ() - z);
  }

  private static boolean here(ServerPlayer p, String dim) {
    return dim.isEmpty() || p.level().dimension().identifier().toString().equals(dim);
  }

  /** A column of smoke over a camp, seen from afar. Particles only: no block of the world is touched. */
  static void sign(ServerPlayer p, int x, int z) {
    var l = (ServerLevel) p.level();
    if (!l.hasChunkAt(new BlockPos(x, 0, z))) return;
    int y = l.getHeight(Heightmap.Types.MOTION_BLOCKING_NO_LEAVES, x, z);
    l.sendParticles(p, ParticleTypes.CAMPFIRE_SIGNAL_SMOKE, true, true, x + .5, y + 1, z + .5, 2, 1.5, .2, 1.5, .01);
  }

  static boolean nightOnly(Level l, EntityType<?> type) {
    return l.dimension() == Level.OVERWORLD && (type == EntityType.ZOMBIE || type == EntityType.SKELETON || type == EntityType.SPIDER);
  }

  private static boolean dark(ServerLevel l) {
    if (QuestFamilies.darkOverride != null) return QuestFamilies.darkOverride;
    return !l.isBrightOutside();
  }

  static String packKey(Quest q) {
    return q.id + "|" + num(q.param("gen"));
  }

  static List<Mob> pack(ServerLevel l, int x, int z, String key) {
    var box = new net.minecraft.world.phys.AABB(x - 128, l.getMinY(), z - 128, x + 128, l.getMaxY(), z + 128);
    return l.getEntitiesOfClass(Mob.class, box, m -> m.isAlive() && m.getPersistentData().getStringOr(TAG, "").equals(key));
  }

  /** Is this creature one of the pack of a quest? Its death counts even if it strayed out of the marked area. */
  static boolean member(LivingEntity e, Quest q) {
    var t = e.getPersistentData().getStringOr(TAG, "");
    return t.startsWith(q.id.toString() + "|") && !t.endsWith(GUARD);
  }

  private static void nest(ServerPlayer p, Quest q, Objective o) {
    if (!here(p, o.dim) || flat(p, o.x(), o.z()) > WAKE + 32) return;
    var l = (ServerLevel) p.level();
    var type = BuiltInRegistries.ENTITY_TYPE.getValue(Identifier.parse(Quests.norm(o.key)));
    sign(p, o.x(), o.z());
    if (flat(p, o.x(), o.z()) > WAKE || l.getDifficulty() == Difficulty.PEACEFUL) return;
    if (!pack(l, o.x(), o.z(), packKey(q)).isEmpty()) {
      if (!q.param("gone").isEmpty()) q.param("gone", "");
      return;
    }
    if (nightOnly(l, type) && !dark(l)) {
      p.sendOverlayMessage(T.tr("Tracks, but nothing moves. They stir after dark."));
      return;
    }
    if (!q.param("gen").isEmpty()) {
      // the last pack is gone (killed, fallen, burned): the rest of them take a while to gather
      int gone = num(q.param("gone")) + 1;
      q.param("gone", Integer.toString(gone));
      if (gone < REGATHER) return;
    }
    if (l.getEntitiesOfClass(Mob.class, p.getBoundingBox().inflate(128), m -> !m.getPersistentData().getStringOr(TAG, "").isEmpty()).size() >= CROWD) return;
    var rng = new Random(q.id.getLeastSignificantBits() ^ num(q.param("gen")));
    int gen = num(q.param("gen")) + 1, want = Math.min(PACK, o.goal - o.progress), made = 0;
    var key = q.id + "|" + gen;
    var first = camp(l, o.x(), o.z(), rng);
    if (first == null) {
      moved(p, q, o, o.x(), o.z(), rng);
      return;
    }
    for (int i = 0; i < want; i++) {
      var at = i == 0 ? first : hidden(l, first.getX(), first.getZ(), 0, 6, rng);
      if (at == null) at = first;
      var m = create(l, type, at, rng);
      if (m == null) continue;
      m.getPersistentData().putString(TAG, key);
      if (i == 0) lead(m);
      l.addFreshEntity(m);
      made++;
    }
    if (made == 0) return;
    q.param("gen", Integer.toString(gen));
    q.param("gone", "");
    Quests.dirty(Quests.server(p));
    p.sendOverlayMessage(T.tr("You have found them."));
  }

  private static Mob create(ServerLevel l, EntityType<?> type, BlockPos at, Random rng) {
    if (!(type.create(l, EntitySpawnReason.EVENT) instanceof Mob m)) return null;
    m.snapTo(at.getX() + .5, at.getY(), at.getZ() + .5, rng.nextFloat() * 360, 0);
    m.finalizeSpawn(l, l.getCurrentDifficultyAt(at), EntitySpawnReason.EVENT, null);
    m.setPersistenceRequired();
    return m;
  }

  private static void lead(Mob m) {
    m.setCustomName(T.tr("Pack leader: %s", m.getType().getDescription()));
    var hp = m.getAttribute(Attributes.MAX_HEALTH);
    if (hp != null) {
      hp.setBaseValue(hp.getBaseValue() * 2);
      m.setHealth(m.getMaxHealth());
    }
  }

  /** The stolen thing lies where the thieves camp, watched by a few of them. It is laid again if it was lost and is still owed. */
  private static void relic(ServerPlayer p, Quest q, Objective o, long now) {
    if (!here(p, o.dim) || flat(p, o.x(), o.z()) > WAKE) return;
    var l = (ServerLevel) p.level();
    sign(p, o.x(), o.z());
    var rng = new Random(q.id.getLeastSignificantBits());
    if (q.param("guards").isEmpty() && l.getDifficulty() != Difficulty.PEACEFUL) {
      int clan = q.faction >= 0 ? Denizens.FACTIONS[q.faction].clan() % 3 + 1 : 1, made = 0;
      for (int i = 0; i < 2 + q.tier / 2; i++) {
        var at = camp(l, o.x(), o.z(), rng);
        var m = at == null ? null : Clans.spawn(l, at, clan, i == 0 ? 0 : 1);
        if (m == null) continue;
        m.getPersistentData().putString(TAG, q.id + "|" + GUARD);
        made++;
      }
      if (made > 0) {
        q.param("guards", "1");
        Quests.dirty(Quests.server(p));
      }
    }
    var id = NemesisData.uuid(q.param("relic"));
    var box = new net.minecraft.world.phys.AABB(o.x() - 24, l.getMinY(), o.z() - 24, o.x() + 24, l.getMaxY(), o.z() + 24);
    var key = Quests.norm(o.key);
    if (!l.getEntitiesOfClass(ItemEntity.class, box, e -> e.getUUID().equals(id) || Quests.idOf(e.getItem()).equals(key) && e.getPersistentData().getStringOr(TAG, "").equals(q.id.toString())).isEmpty()) return;
    if (!q.param("placed").isEmpty() && now < num(q.param("placed")) + 200L) return;
    // the centre column first; a bed or a lamp does not matter to an object
    if (!l.hasChunkAt(new BlockPos(o.x(), 0, o.z()))) return;
    var at = stand(l, o.x(), o.z());
    if (at == null) at = hidden(l, o.x(), o.z(), 1, 8, rng);
    if (at == null) at = new BlockPos(o.x(), l.getHeight(Heightmap.Types.MOTION_BLOCKING_NO_LEAVES, o.x(), o.z()), o.z());
    var e = new ItemEntity(l, at.getX() + .5, at.getY() + .5, at.getZ() + .5, new ItemStack(Quests.itemOf(key)), 0, .1, 0);
    e.setUnlimitedLifetime();
    e.setGlowingTag(true);
    e.setInvulnerable(true);
    e.getPersistentData().putString(TAG, q.id.toString());
    l.addFreshEntity(e);
    q.param("relic", e.getUUID().toString());
    q.param("placed", Long.toString(now));
    Quests.dirty(Quests.server(p));
    p.sendOverlayMessage(T.tr("Something lies here that does not belong."));
  }

  // ------------------------------------------------------------------ clean up

  /** The quest ended: whatever it raised and is loaded leaves. What is unloaded is refused when its chunk loads. */
  static void dismiss(Quest q) {
    var s = ServerLifecycleHooks.getCurrentServer();
    if (s == null || q.param("gen").isEmpty() && q.param("guards").isEmpty()) return;
    var prefix = q.id + "|";
    var out = new ArrayList<net.minecraft.world.entity.Entity>();
    for (var l : s.getAllLevels())
      for (var e : l.getAllEntities()) if (e != null && e.getPersistentData().getStringOr(TAG, "").startsWith(prefix)) out.add(e);
    out.forEach(net.minecraft.world.entity.Entity::discard);
  }

  static void joined(EntityJoinLevelEvent e) {
    if (!(e.getLevel() instanceof ServerLevel l) || !e.loadedFromDisk() || !(e.getEntity() instanceof Mob m)) return;
    var t = m.getPersistentData().getStringOr(TAG, "");
    int bar = t.indexOf('|');
    if (bar < 0) return;
    var id = t.substring(0, bar);
    for (var b : QuestData.of(l.getServer()).books.values()) {
      var q = b.find(id);
      if (q == null) continue;
      if (q.state == State.ACTIVE && (t.endsWith(GUARD) || t.equals(packKey(q)))) return;
      break;
    }
    e.setCanceled(true);
  }

  // ------------------------------------------------------------------ where and how

  /** Where to look for an objective, or how it starts. Null when the objective line already says it all. */
  static Component hint(ServerPlayer p, Quest q, Objective o) {
    if (o.done()) return null;
    var s = Quests.server(p);
    boolean peaceful = p.level().getDifficulty() == Difficulty.PEACEFUL;
    if (peaceful && (o.kind == Kind.KILL_MOB || o.kind == Kind.KILL_NEMESIS)) return T.tr("Nothing hostile walks on Peaceful: raise the difficulty to finish this.");
    return switch (o.kind) {
      case KILL_MOB -> {
        if (!q.param("nest").isEmpty()) {
          var type = BuiltInRegistries.ENTITY_TYPE.getValue(Identifier.parse(Quests.norm(o.key)));
          yield nightOnly(s.overworld(), type) && o.dim.equals("minecraft:overworld")
              ? T.tr("Their ground is marked near %s, %s. They stir there only after dark. Kills of them elsewhere do not count.", o.x(), o.z())
              : T.tr("Their ground is marked near %s, %s. Go there. Kills of them elsewhere do not count.", o.x(), o.z());
        }
        yield o.radius > 0 ? T.tr("Only kills within %s blocks of %s, %s count.", o.radius, o.x(), o.z()) : where(s, o.key);
      }
      case KILL_NEMESIS -> T.tr("Travel to the marked ground; your quarry shows itself only when you are close. However it dies by your hand, it counts.");
      case DELIVER_ITEM -> supply(o.key);
      case FETCH_ITEM -> o.radius > 0 ? T.tr("It lies on the marked ground, and it is watched.") : supply(o.key);
      case SABOTAGE -> T.tr("Stand on the marked ground and use it on any block there.");
      case SURVIVE -> T.tr("Stand on the marked ground until the count is full.");
      default -> null;
    };
  }

  /** The dimension whose biomes spawn a creature naturally, then up to three of those biomes. */
  static Component where(MinecraftServer s, String mob) {
    if (mob.isEmpty() || mob.startsWith("#") || mob.startsWith("faction:")) return T.tr("Any such kill counts, wherever it happens.");
    var id = Identifier.parse(Quests.norm(mob));
    if (id.getNamespace().equals("minecraft")) return T.tr("Any kill counts, wherever it happens. %s", vanilla(id.toString()));
    var found = habitat(s, BuiltInRegistries.ENTITY_TYPE.getValue(id));
    if (found.isEmpty()) return T.tr("Any kill counts, wherever it happens.");
    var names = Component.empty();
    int n = 0;
    for (var biome : found.getFirst().biomes()) {
      if (n == 3) break;
      if (n++ > 0) names.append(", ");
      names.append(Component.translatable("biome." + biome.getNamespace() + "." + biome.getPath()));
    }
    var dim = found.getFirst().dim();
    var realm = dim.equals("noctis:gehena") ? T.tr("Gehena") : dim.equals("noctis:limiar") ? T.tr("the Limiar") : T.tr("the Overworld");
    return T.tr("Any kill counts. They are found in %s: %s.", realm, names);
  }

  /** The fiends a quest of a realm may name: only those the realm's own biomes spawn (Gehena or the Limiar). */
  static List<Fiends.Kind> quarry(MinecraftServer s, String realm) {
    var out = new ArrayList<Fiends.Kind>();
    var dim = "noctis:" + realm;
    for (var k : realm.equals("gehena") ? Fiends.gehenaQuestKinds() : Fiends.limiarQuestKinds()) {
      var type = BuiltInRegistries.ENTITY_TYPE.getValue(Identifier.fromNamespaceAndPath("noctis", k.id()));
      if (habitat(s, type).stream().anyMatch(h -> h.dim().equals(dim))) out.add(k);
    }
    return out;
  }

  /** Where the vanilla creatures a contract or a board may name are met. */
  static Component vanilla(String mob) {
    return switch (mob) {
      case "minecraft:witch" -> T.tr("Swamp huts, or unlit ground at night.");
      case "minecraft:enderman" -> T.tr("Unlit ground at night; many in the End and the warped forests of the Nether.");
      case "minecraft:phantom" -> T.tr("They come at night to whoever has not slept for three days.");
      case "minecraft:drowned" -> T.tr("Rivers and oceans, most at night.");
      default -> T.tr("Unlit ground at night, and dark caves, in the Overworld.");
    };
  }

  /** Where a contract's material comes from: the creatures that drop it, else the Codex. */
  static Component material(String id) {
    var names = Component.empty();
    int n = 0;
    for (var e : new java.util.TreeMap<>(Spoils.TABLE).entrySet()) {
      if (n == 3) break;
      if (java.util.Arrays.stream(e.getValue()).noneMatch(d -> d.startsWith(id + ":"))) continue;
      var key = Identifier.fromNamespaceAndPath("noctis", e.getKey());
      if (!BuiltInRegistries.ENTITY_TYPE.containsKey(key)) continue;
      if (n++ > 0) names.append(", ");
      names.append(BuiltInRegistries.ENTITY_TYPE.getValue(key).getDescription());
    }
    return n > 0 ? T.tr("Dropped by %s.", names) : T.tr("The Codex (H) says where to gather it.");
  }

  record Habitat(String dim, List<Identifier> biomes) {}

  /** Where a creature spawns by itself, from the biomes the three realms really use (biome modifiers included). Gehena and the Limiar first. */
  static List<Habitat> habitat(MinecraftServer s, EntityType<?> type) {
    var out = new ArrayList<Habitat>();
    var registry = s.registryAccess().lookupOrThrow(Registries.BIOME);
    for (var dim : new String[] {"noctis:gehena", "noctis:limiar", "minecraft:overworld"}) {
      var l = s.getLevel(ResourceKey.create(Registries.DIMENSION, Identifier.parse(dim)));
      if (l == null) continue;
      var list = new LinkedHashSet<Identifier>();
      for (var holder : l.getChunkSource().getGenerator().getBiomeSource().possibleBiomes())
        for (var cat : MobCategory.values())
          if (holder.value().getMobSettings().getMobs(cat).unwrap().stream().anyMatch(w -> w.value().type() == type)) list.add(registry.getKey(holder.value()));
      if (!list.isEmpty()) out.add(new Habitat(dim, list.stream().sorted().toList()));
    }
    return out;
  }

  /** Where the goods a quest asks for come from. */
  static Component supply(String item) {
    return switch (Quests.norm(item)) {
      case "minecraft:bread" -> T.tr("Bake it from wheat, or buy it from a farmer.");
      case "minecraft:iron_ingot" -> T.tr("Mine iron ore and smelt it.");
      case "minecraft:coal" -> T.tr("Mine it, or find it in chests.");
      case "minecraft:candle" -> T.tr("Craft it from string and honeycomb.");
      case "minecraft:cooked_beef" -> T.tr("Hunt cattle and cook the meat.");
      case "minecraft:leather" -> T.tr("Hunt cattle, horses or llamas.");
      case "minecraft:bone" -> T.tr("Skeletons drop it, after dark.");
      case "minecraft:arrow" -> T.tr("Craft it from flint, stick and feather; skeletons drop it.");
      case "minecraft:paper" -> T.tr("Craft it from sugar cane.");
      case "minecraft:emerald" -> T.tr("Trade with villagers, or mine it in the mountains.");
      case "noctis:silver_ingot" -> T.tr("Mine silver ore underground and smelt it.");
      default -> null;
    };
  }

  private static int num(String t) {
    try {
      return (int) Long.parseLong(t);
    } catch (NumberFormatException e) {
      return 0;
    }
  }
}
