package br.noctis;

import static br.noctis.Noctis.*;

import net.minecraft.core.BlockPos;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.resources.Identifier;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.Difficulty;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.entity.EntitySpawnReason;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.SpawnPlacements;
import net.minecraft.world.level.GameType;
import net.minecraft.world.level.LightLayer;
import net.minecraft.world.level.block.Blocks;
import net.neoforged.neoforge.common.NeoForge;

/** The audit fixes of 22/12/2026 (docs/TESTING.md "Audit fixes"): spawning, death, raids, discovery data, bosses and the Elixir. */
final class FixesTest {
  private FixesTest() {}

  static void run(GameTestHelper test) {
    var level = test.getLevel();
    var server = level.getServer();
    var was = level.getDifficulty();
    server.setDifficulty(Difficulty.NORMAL, true);
    var at = test.absolutePos(new BlockPos(0, 40, 0));
    var failures = new java.util.ArrayList<String>();
    java.util.List<java.util.Map.Entry<String, Runnable>> parts = java.util.List.of(
        java.util.Map.entry("light", () -> litRooms(test, level, new BlockPos((at.getX() & ~15) + 8 + 320, at.getY() + 30, (at.getZ() & ~15) + 8 + 320))),
        java.util.Map.entry("death", () -> death(test)),
        java.util.Map.entry("advancements", () -> advancements(test)),
        java.util.Map.entry("raids", () -> raids(test, level, at.offset(400, 30, 0))),
        java.util.Map.entry("lairs", () -> lairs(test, level, at.above(30))),
        java.util.Map.entry("elixir", () -> elixir(test)));
    try {
      for (var part : parts)
        try {
          part.getValue().run();
        } catch (RuntimeException e) {
          failures.add(part.getKey() + ": " + e.getMessage());
          System.out.println("NOCTIS FixesTest FAIL " + part.getKey() + ": " + e.getMessage());
        }
    } finally {
      server.setDifficulty(was, true);
    }
    test.assertTrue(failures.isEmpty(), "audit fixes: " + failures);
    System.out.println("NOCTIS FixesTest ok");
  }

  private static void light(ServerLevel level, BlockPos pos) {
    var engine = level.getChunkSource().getLightEngine();
    engine.tryScheduleUpdate();
    var done = engine.waitForPendingTasks(pos.getX() >> 4, pos.getZ() >> 4);
    level.getServer().managedBlock(done::isDone);
  }

  /** A sealed dark stone room may spawn Noctis monsters; one torch must stop every one of them, as for vanilla monsters. */
  private static void litRooms(GameTestHelper test, ServerLevel level, BlockPos pos) {
    level.getChunk(pos.getX() >> 4, pos.getZ() >> 4);
    for (var q : BlockPos.betweenClosed(pos.offset(-3, -1, -3), pos.offset(3, 4, 3))) {
      boolean shell = Math.abs(q.getX() - pos.getX()) == 3 || Math.abs(q.getZ() - pos.getZ()) == 3 || q.getY() == pos.getY() - 1 || q.getY() == pos.getY() + 4;
      level.setBlock(q, shell ? Blocks.STONE.defaultBlockState() : Blocks.AIR.defaultBlockState(), 3);
    }
    light(level, pos);
    var random = net.minecraft.util.RandomSource.create(7);
    int dark = 0;
    for (var h : Fiends.HOLDERS) {
      var type = h.get();
      if (Fiends.KINDS[Fiends.indexOf(net.minecraft.core.registries.BuiltInRegistries.ENTITY_TYPE.getKey(type).getPath())].limiar()) continue;
      for (int i = 0; i < 40; i++) if (SpawnPlacements.checkSpawnRules(type, level, EntitySpawnReason.NATURAL, pos, random)) dark++;
    }
    test.assertTrue(dark > 0, "a dark room still spawns Noctis monsters");
    level.setBlock(pos.offset(1, 0, 0), Blocks.TORCH.defaultBlockState(), 3);
    light(level, pos);
    test.assertTrue(level.getBrightness(LightLayer.BLOCK, pos) > 7, "the torch lights the room: " + level.getBrightness(LightLayer.BLOCK, pos));
    var lit = new java.util.ArrayList<String>();
    for (var h : Fiends.HOLDERS) {
      var type = h.get();
      String id = net.minecraft.core.registries.BuiltInRegistries.ENTITY_TYPE.getKey(type).getPath();
      if (Fiends.KINDS[Fiends.indexOf(id)].limiar()) continue;
      for (int i = 0; i < 40; i++)
        if (SpawnPlacements.checkSpawnRules(type, level, EntitySpawnReason.NATURAL, pos, random)) {
          lit.add(id);
          break;
        }
    }
    test.assertTrue(lit.isEmpty(), "no Noctis monster spawns in a torch lit Overworld room: " + lit);
    for (var q : BlockPos.betweenClosed(pos.offset(-3, -1, -3), pos.offset(3, 4, 3))) level.setBlock(q, Blocks.AIR.defaultBlockState(), 2);
  }

  private static void death(GameTestHelper test) {
    var old = test.makeMockServerPlayerInLevel();
    var fresh = test.makeMockServerPlayerInLevel();
    var d = data(old);
    for (String k : new String[] {"formend", "formtotal", "end", "ancient", "primal", "wolfform", "batform", "spellflight", "spellscale", "spellform", "sp_lifesteal", "sp_thorns"}) d.putLong(k, now(old) + 100000);
    d.putString("formart", "ancient_form");
    d.putInt("path", 1);
    NeoForge.EVENT_BUS.post(new net.neoforged.neoforge.event.entity.player.PlayerEvent.Clone(fresh, old, true));
    var left = data(fresh).keySet().stream().filter(k -> k.startsWith("form") || k.startsWith("sp_") || java.util.Set.of("end", "ancient", "primal", "wolfform", "batform", "spellflight", "spellscale", "spellform").contains(k)).sorted().toList();
    test.assertTrue(left.isEmpty(), "no form survives death: " + left);
    test.assertTrue(get(fresh, "path") == 1, "the pact survives death");
  }

  private static void advancements(GameTestHelper test) {
    var server = test.getLevel().getServer();
    for (String id : new String[] {"vharn", "nyx", "blood_50", "trial", "elder", "seraph"})
      test.assertTrue(server.getAdvancements().get(Identifier.fromNamespaceAndPath("noctis", id)) != null, "advancement " + id);
    var unlocked = new java.util.HashSet<String>();
    for (var a : server.getAdvancements().getAllAdvancements())
      for (var r : a.value().rewards().recipes()) unlocked.add(r.identifier().toString());
    var missing = new java.util.ArrayList<String>();
    int total = 0;
    for (var r : server.getRecipeManager().getRecipes()) {
      var id = r.id().identifier();
      if (!id.getNamespace().equals("noctis") || r.value() instanceof net.minecraft.world.item.crafting.SmithingTrimRecipe) continue;
      total++;
      if (!unlocked.contains(id.toString())) missing.add(id.getPath());
    }
    test.assertTrue(total > 500 && missing.isEmpty(), "every recipe has an unlock: " + missing.size() + " of " + total + " lack one, e.g. " + missing.stream().limit(5).toList());
  }

  /** By default a raid neither breaks nor burns anything. */
  private static void raids(GameTestHelper test, ServerLevel level, BlockPos pos) {
    level.getChunk(pos.getX() >> 4, pos.getZ() >> 4);
    var raid = new Raids.Raid();
    level.setBlock(pos.below(), Blocks.DIRT.defaultBlockState(), 2);
    level.setBlock(pos, Blocks.OAK_FENCE.defaultBlockState(), 2);
    RaidForces.act(level, raid, pos, 1, RaidForces.Defences.FENCE);
    test.assertTrue(level.getBlockState(pos).is(Blocks.OAK_FENCE), "a raid does not break a fence by default");
    level.setBlock(pos, Blocks.OAK_PLANKS.defaultBlockState(), 2);
    RaidForces.act(level, raid, pos, 2, RaidForces.Defences.TIMBER);
    test.assertTrue(level.getBlockState(pos.above()).isAir(), "a raid does not set fire by default");
    level.setBlock(pos, Blocks.AIR.defaultBlockState(), 2);
    level.setBlock(pos.below(), Blocks.AIR.defaultBlockState(), 2);
  }

  /** A lair survives the waking of its boss, and an abandoned boss returns to full health. */
  private static void lairs(GameTestHelper test, ServerLevel level, BlockPos pos) {
    level.getChunk(pos.getX() >> 4, pos.getZ() >> 4);
    // a boss left by an earlier test would keep the lair asleep
    level.getEntitiesOfClass(Dread.Boss.class, new net.minecraft.world.phys.AABB(pos).inflate(128)).forEach(b -> b.discard());
    // the mock players of GameTestHelper are always creative, and a lair ignores those
    var mode = new GameType[] {GameType.SURVIVAL};
    var p = player(test, mode);
    put(p, "path", 1);
    p.snapTo(pos.getX() + 2, pos.getY(), pos.getZ() + .5, 0, 0);
    var stand = EntityType.ARMOR_STAND.create(level, EntitySpawnReason.EVENT);
    stand.snapTo(pos.getX() + .5, pos.getY(), pos.getZ() + .5, 0, 0);
    stand.addTag("noctis_lair");
    stand.addTag("noctis_lair_4");
    stand.getPersistentData().putInt("noctisWake", 3);
    stand.getPersistentData().putLong("noctisVisit", level.getGameTime() - 20);
    level.addFreshEntity(stand);
    stand.tickCount = 20;
    Dread.lair(new net.neoforged.neoforge.event.tick.EntityTickEvent.Post(stand));
    var bosses = level.getEntitiesOfClass(Dread.Boss.class, stand.getBoundingBox().inflate(32));
    test.assertTrue(bosses.size() == 1, "the lair wakes its boss: " + bosses.size());
    test.assertTrue(!stand.isRemoved(), "the lair is not consumed when the boss wakes");
    var boss = bosses.getFirst();
    // nobody left to fight
    mode[0] = GameType.SPECTATOR;
    boss.setHealth(100);
    boss.tickCount = 1;
    for (int i = 0; i < 400; i++) boss.customServerAiStep(level);
    test.assertTrue(boss.getHealth() == boss.getMaxHealth(), "an abandoned boss heals in full: " + boss.getHealth() + " of " + boss.getMaxHealth());
    boss.discard();
    stand.discard();
    level.getServer().getPlayerList().remove(p);
  }

  private static ServerPlayer player(GameTestHelper test, GameType[] mode) {
    var server = test.getLevel().getServer();
    var cookie = net.minecraft.server.network.CommonListenerCookie.createInitial(new com.mojang.authlib.GameProfile(java.util.UUID.randomUUID(), "fixes-player"), false);
    var p = new ServerPlayer(server, test.getLevel(), cookie.gameProfile(), cookie.clientInformation()) {
      @Override
      public GameType gameMode() {
        return mode[0];
      }
    };
    var connection = new net.minecraft.network.Connection(net.minecraft.network.protocol.PacketFlow.SERVERBOUND);
    new io.netty.channel.embedded.EmbeddedChannel(connection);
    server.getPlayerList().placeNewPlayer(connection, p, cookie);
    return p;
  }

  private static void elixir(GameTestHelper test) {
    var p = test.makeMockServerPlayerInLevel();
    put(p, "path", 1);
    put(p, "blevel", 40);
    put(p, "bxp", 30);
    put(p, "nohall", 1);
    var pg = Progress.pg(p);
    pg.putInt("ren", 90);
    pg.putInt("par", 3);
    pg.putInt("tor", 2);
    data(p).putInt("mx.blood_lance", 500);
    data(p).putLong("formend", now(p) + 1000);
    data(p).putString("formart", "ancient_form");
    var item = relics.get(4).get();
    p.setShiftKeyDown(true);
    p.setItemInHand(InteractionHand.MAIN_HAND, item.getDefaultInstance());
    item.use(p.level(), p, InteractionHand.MAIN_HAND);
    test.assertTrue(get(p, "path") == 0, "the elixir frees the pact");
    test.assertTrue(Web.level(p) == 1 && get(p, "bxp") == 0, "the elixir clears the Blood Level, as the guide says: " + Web.level(p));
    test.assertTrue(Progress.geti(p, "ren") == 0 && Progress.geti(p, "par") == 0 && Progress.geti(p, "tor") == 0, "the elixir clears Renown, Paragon and Torment: " + Progress.pg(p));
    test.assertTrue(data(p).keySet().stream().noneMatch(k -> k.startsWith("mx.")), "the elixir clears art mastery");
    test.assertTrue(!data(p).contains("formend"), "the elixir ends a form");
  }
}
