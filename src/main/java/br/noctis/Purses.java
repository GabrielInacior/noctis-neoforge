package br.noctis;

import static br.noctis.Noctis.*;

import net.minecraft.core.registries.Registries;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.resources.Identifier;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.tags.TagKey;
import net.minecraft.world.entity.EntitySpawnReason;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.entity.item.ItemEntity;
import net.neoforged.neoforge.common.NeoForge;
import net.neoforged.neoforge.common.util.FakePlayer;
import net.neoforged.neoforge.event.entity.living.FinalizeSpawnEvent;
import net.neoforged.neoforge.event.entity.living.LivingDropsEvent;

/**
 * The purses of the dead (docs/TRADE.md): who carried money drops it, when a player killed them. Who carries one is data: the entity type
 * tags {@code noctis:purse/common}, {@code veteran} and {@code elite}, plus the house raiders and Elites. Beasts and the dead things carry
 * nothing: they leave materials. Farms are not paid: nothing born of a spawner carries a purse, a machine's blow earns none, and killing
 * many in one place or in one day pays less and less.
 */
final class Purses {
  private Purses() {}

  static final String NO_PURSE = "noctisNoPurse";
  /** Pennies of a purse: least and most, for common, veteran and elite. */
  static final int[] COMMON = {1, 4};
  static final int[] VETERAN = {5, 13};
  static final int[] ELITE = {18, 36};
  /** Purses taken in one place before they start to shrink, and in one day before all of them do. */
  static final int PLACE_FREE = 14;
  static final int DAY_FREE = 150;

  private static final TagKey<EntityType<?>>[] TAGS = tags();

  @SuppressWarnings("unchecked")
  private static TagKey<EntityType<?>>[] tags() {
    var out = new TagKey[3];
    String[] names = {"purse/common", "purse/veteran", "purse/elite"};
    for (int i = 0; i < 3; i++) out[i] = TagKey.create(Registries.ENTITY_TYPE, Identifier.fromNamespaceAndPath("noctis", names[i]));
    return out;
  }

  static void init() {
    NeoForge.EVENT_BUS.addListener(Purses::spawned);
    NeoForge.EVENT_BUS.addListener(Purses::drops);
  }

  private static void spawned(FinalizeSpawnEvent e) {
    var why = e.getSpawnType();
    if (why == EntitySpawnReason.SPAWNER || why == EntitySpawnReason.TRIAL_SPAWNER) e.getEntity().getPersistentData().putBoolean(NO_PURSE, true);
  }

  /** 0 common, 1 veteran, 2 elite, or -1 for someone who carries no money. */
  static int rank(LivingEntity e) {
    if (!(e instanceof Mob m)) return -1;
    var tag = m.getPersistentData();
    // a Nemesis, a Sovereign and the people of a trial are paid for by their own rewards
    if (tag.getBooleanOr(NO_PURSE, false) || !tag.getStringOr("noctisNemesis", "").isEmpty() || Sovereigns.boss(m) > 0
        || m.entityTags().contains(Trials.TAG) || m.entityTags().contains(Capstones.TAG)) return -1;
    int rank = -1;
    var type = m.getType().builtInRegistryHolder();
    for (int i = 2; i >= 0 && rank < 0; i--) if (type.is(TAGS[i])) rank = i;
    if (Clans.faction(m) > 0) rank = Math.max(rank, tag.getIntOr("role", 0) >= 2 ? 1 : 0);
    if (rank >= 0 && tag.getIntOr("mightElite", 0) > 0) rank = 2;
    return rank;
  }

  /** The stronger the body, the fuller the purse: up to two and a half times at the highest Blood Levels. */
  static double threat(LivingEntity e) {
    var tag = e.getPersistentData();
    int level = Math.max(tag.getIntOr("mightZone", 0), tag.getIntOr("mightElite", 0));
    return 1 + Math.min(1.5, level / 66.0);
  }

  /** What is left of a purse after this many taken here lately and this many today. */
  static double share(int here, int today) {
    double place = Math.max(.1, 1 / (1 + Math.max(0, here - PLACE_FREE) / (double) PLACE_FREE));
    return today > DAY_FREE ? place * .3 : place;
  }

  /** Counts a kill against the farm guard and says what share of its purse is left. */
  static double count(ServerPlayer p, ServerLevel l, LivingEntity dead) {
    var log = data(p).getCompoundOrEmpty("purses");
    long day = l.getGameTime() / 24000;
    if (log.getLongOr("day", -1) != day) {
      // places are forgotten by half each day
      var next = new CompoundTag();
      next.putLong("day", day);
      var places = new CompoundTag();
      var old = log.getCompoundOrEmpty("places");
      for (var k : old.keySet()) if (old.getIntOr(k, 0) / 2 > 0) places.putInt(k, old.getIntOr(k, 0) / 2);
      next.put("places", places);
      log = next;
    }
    var places = log.getCompoundOrEmpty("places");
    String key = l.dimension().identifier().getPath() + " " + (dead.getBlockX() >> 6) + " " + (dead.getBlockZ() >> 6);
    if (places.size() > 64 && !places.contains(key)) places = new CompoundTag();
    int here = places.getIntOr(key, 0) + 1, today = log.getIntOr("today", 0) + 1;
    places.putInt(key, here);
    log.put("places", places);
    log.putInt("today", today);
    data(p).put("purses", log);
    return share(here, today);
  }

  private static void drops(LivingDropsEvent e) {
    var dead = e.getEntity();
    if (!(dead.level() instanceof ServerLevel l) || !(e.getSource().getEntity() instanceof ServerPlayer p) || p instanceof FakePlayer) return;
    int rank = rank(dead);
    double scale = Config.purseScale();
    if (rank < 0 || scale <= 0) return;
    int[] range = rank == 0 ? COMMON : rank == 1 ? VETERAN : ELITE;
    long money = Math.round((range[0] + l.getRandom().nextInt(range[1] - range[0] + 1)) * threat(dead) * count(p, l, dead) * scale);
    for (var stack : Coins.stacks(money)) e.getDrops().add(new ItemEntity(l, dead.getX(), dead.getY() + .3, dead.getZ(), stack));
  }
}
