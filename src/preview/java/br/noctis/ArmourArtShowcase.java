package br.noctis;

import java.util.ArrayList;
import java.util.List;
import java.util.Set;
import java.util.TreeMap;
import net.minecraft.client.CameraType;
import net.minecraft.client.Minecraft;
import net.minecraft.core.BlockPos;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.resources.Identifier;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.entity.EntitySpawnReason;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.EquipmentSlot;
import net.minecraft.world.entity.decoration.ArmorStand;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.GameType;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.levelgen.Heightmap;

/**
 * Armour beauty pass (docs/GEAR.md "Armour art"): the 15 plain-gear sets and vanilla iron, diamond and netherite on armour stands.
 * -PnoctisPreview -PnoctisShowcase=armourart. Overviews (three rows, front, back, side) in daylight and in a dark cave, then one close-up stage
 * that is re-equipped per subject and photographed from the front, the side and the back. Shots: run/showcase_aa_*.png. Never shipped.
 */
final class ArmourArtShowcase {
  static final String[] VAN = {"iron", "diamond", "netherite"};
  static final String[] SETS = {"frostgold", "silver", "spirit_iron", "moonsteel", "sunstone", "vermilion", "gehenite", "lapis", "emerald", "bloodstone",
      "wolfhide", "batskin", "shroud", "boneplate", "chitin"};
  static final String[] PARTS = {"helmet", "chestplate", "leggings", "boots"};
  static final EquipmentSlot[] SLOTS = {EquipmentSlot.HEAD, EquipmentSlot.CHEST, EquipmentSlot.LEGS, EquipmentSlot.FEET};
  /** Rows of the line-up: 6 stands each, vanilla first. */
  static final String[][] ROWS = {
      {"iron", "diamond", "netherite", "frostgold", "silver", "spirit_iron"},
      {"moonsteel", "sunstone", "vermilion", "gehenite", "lapis", "emerald"},
      {"bloodstone", "wolfhide", "batskin", "shroud", "boneplate", "chitin"}};
  static final String[] GLOW = {"gehenite", "sunstone", "moonsteel", "spirit_iron", "shroud", "batskin", "chitin"};

  static double gx, gy, gz;
  static final TreeMap<Integer, Runnable> TL = new TreeMap<>();

  static Item item(String set, String part) {
    for (String v : VAN)
      if (v.equals(set)) return BuiltInRegistries.ITEM.getValue(Identifier.withDefaultNamespace(set + "_" + part));
    return Foundry.item(set + "_" + part);
  }

  static void dress(ArmorStand a, String set) {
    for (int k = 0; k < 4; k++) a.setItemSlot(SLOTS[k], new ItemStack(item(set, PARTS[k])));
  }

  static ArmorStand stand(ServerLevel l, double x, double y, double z, float yaw) {
    var a = EntityType.ARMOR_STAND.create(l, EntitySpawnReason.COMMAND);
    a.setPos(x, y, z);
    a.setYRot(yaw);
    a.setShowArms(true);
    a.setNoBasePlate(true);
    a.setNoGravity(true);
    l.addFreshEntity(a);
    return a;
  }

  static boolean third;
  static boolean quick;

  static void tick(Minecraft mc, int time, boolean quickRun) {
    quick = quickRun;
    mc.options.hideGui = true;
    mc.options.setCameraType(third ? CameraType.THIRD_PERSON_FRONT : CameraType.FIRST_PERSON);
    if (time == 20) {
      build(mc);
    }
    var r = TL.get(time);
    if (r != null) r.run();
  }

  static void at(int t, Runnable r) {
    TL.put(t, r);
  }

  /** Where the camera stands: z offset from the stage, looking at +z. */
  static void camera(Minecraft mc, double x, double z, double y, float pitch) {
    Showcase.run(mc, p -> p.teleportTo((ServerLevel) p.level(), x, y, z, Set.of(), 0f, pitch, true));
  }

  static void rotateAll(Minecraft mc, float yaw) {
    Showcase.run(mc, p -> {
      for (var a : p.level().getEntitiesOfClass(ArmorStand.class, p.getBoundingBox().inflate(60))) a.setYRot(yaw);
    });
  }

  static void build(Minecraft mc) {
    int[] t = {40};
    Showcase.run(mc, p -> {
      p.setGameMode(GameType.CREATIVE);
      var s = p.level().getServer();
      s.getCommands().performPrefixedCommand(s.createCommandSourceStack(), "time set noon");
      s.getCommands().performPrefixedCommand(s.createCommandSourceStack(), "weather clear");
      ServerLevel l = (ServerLevel) p.level();
      gx = Math.floor(p.getX()) + .5;
      gz = Math.floor(p.getZ()) + 12.5;
      gy = l.getHeightmapPos(Heightmap.Types.MOTION_BLOCKING, new BlockPos((int) gx, 0, (int) gz)).getY();
      for (int r = 0; r < ROWS.length; r++)
        for (int i = 0; i < 6; i++) dress(stand(l, gx + (i - 2.5) * 1.15, gy, gz + r * 4, 180f), ROWS[r][i]);
      // the close-up stage, 14 blocks along x
      stand(l, gx + 14, gy, gz, 180f);
    });
    // daylight overviews
    for (int r = 0; r < (quick ? 0 : 3); r++) {
      final int row = r;
      final int base = t[0];
      at(base, () -> { rotateAll(mc, 180f); camera(mc, gx, gz + row * 4 - 5.6, gy + .0, 8f); });
      at(base + 14, () -> Showcase.shot(mc, "aa_day_row" + row + "_front"));
      at(base + 20, () -> { rotateAll(mc, 0f); Showcase.run(mc, p -> p.teleportTo((ServerLevel) p.level(), gx, gy, gz + row * 4 + 5.6, Set.of(), 180f, 8f, true)); });
      at(base + 34, () -> Showcase.shot(mc, "aa_day_row" + row + "_back"));
      at(base + 40, () -> { rotateAll(mc, 90f); Showcase.run(mc, p -> p.teleportTo((ServerLevel) p.level(), gx, gy, gz + row * 4 - 5.6, Set.of(), 0f, 8f, true)); });
      at(base + 54, () -> Showcase.shot(mc, "aa_day_row" + row + "_side"));
      t[0] += 60;
    }
    // close-ups: one stand, re-equipped
    String[] all = new String[VAN.length + SETS.length];
    System.arraycopy(VAN, 0, all, 0, VAN.length);
    System.arraycopy(SETS, 0, all, VAN.length, SETS.length);
    for (String name : quick ? new String[0] : all) {
      final int base = t[0];
      float[] yaws = {180f, 270f, 0f};
      String[] views = {"front", "side", "back"};
      at(base, () -> Showcase.run(mc, p -> {
        for (var a : p.level().getEntitiesOfClass(ArmorStand.class, new net.minecraft.world.phys.AABB(gx + 13, gy - 1, gz - 1, gx + 15, gy + 3, gz + 1))) dress(a, name);
      }));
      for (int v = 0; v < 3; v++) {
        final int vi = v;
        at(base + 4 + v * 14, () -> Showcase.run(mc, p -> {
          for (var a : p.level().getEntitiesOfClass(ArmorStand.class, new net.minecraft.world.phys.AABB(gx + 13, gy - 1, gz - 1, gx + 15, gy + 3, gz + 1))) a.setYRot(yaws[vi]);
          p.teleportTo((ServerLevel) p.level(), gx + 14, gy, gz - 5.8, Set.of(), 0f, 0f, true);
          mc.options.fov().set(30);
        }));
        at(base + 12 + v * 14, () -> Showcase.shot(mc, "aa_" + name + "_" + views[vi]));
      }
      t[0] += 50;
    }
    // the dark cave: a roofed room round the stage stand, no light but the glow layers
    final int cave = t[0];
    final double sx = 14;
    at(cave, () -> Showcase.run(mc, p -> {
      ServerLevel l = (ServerLevel) p.level();
      var s = l.getServer();
      s.getCommands().performPrefixedCommand(s.createCommandSourceStack(), "time set midnight");
      int x0 = (int) gx + 14 - 4, x1 = (int) gx + 14 + 4, z0 = (int) gz - 9, z1 = (int) gz + 4;
      for (int x = x0; x <= x1; x++)
        for (int z = z0; z <= z1; z++)
          for (int y = (int) gy - 1; y <= (int) gy + 6; y++) {
            boolean wall = x == x0 || x == x1 || z == z0 || z == z1 || y == (int) gy - 1 || y == (int) gy + 6;
            l.setBlock(new BlockPos(x, y, z), wall ? Blocks.STONE.defaultBlockState() : Blocks.AIR.defaultBlockState(), 3);
          }
    }));
    String[] glowing = quick ? new String[] {"gehenite", "moonsteel"} : new String[] {"netherite", "gehenite", "sunstone", "moonsteel", "spirit_iron", "shroud", "batskin", "chitin", "silver", "frostgold"};
    for (int k = 0; k < glowing.length; k++) {
      final String name = glowing[k];
      final int base = cave + 30 + k * 40;
      for (int v = 0; v < 2; v++) {
        final int vi = v;
        at(base + v * 18, () -> Showcase.run(mc, p -> {
          for (var a : p.level().getEntitiesOfClass(ArmorStand.class, new net.minecraft.world.phys.AABB(gx + 13, gy - 1, gz - 1, gx + 15, gy + 3, gz + 1))) {
            if (vi == 0) dress(a, name);
            a.setYRot(vi == 0 ? 180f : 0f);
          }
          p.teleportTo((ServerLevel) p.level(), gx + 14, gy, gz + (vi == 0 ? -5.8 : 5.8) - (vi == 0 ? 0 : 0), Set.of(), vi == 0 ? 0f : 180f, 0f, true);
          mc.options.fov().set(34);
        }));
        at(base + 10 + v * 18, () -> Showcase.shot(mc, "aa_cave_" + name + "_" + (vi == 0 ? "front" : "back")));
      }
    }
    // the same armour on the player: the glow and relief layers also run on players (third person, front)
    final int pl = cave + 30 + glowing.length * 40 + 10;
    String[] worn = {"gehenite", "sunstone", "wolfhide"};
    for (int k = 0; k < worn.length; k++) {
      final String name = worn[k];
      at(pl + k * 40, () -> {
        third = true;
        mc.options.fov().set(70);
        Showcase.run(mc, p -> {
          for (int q = 0; q < 4; q++) p.setItemSlot(SLOTS[q], new ItemStack(item(name, PARTS[q])));
          p.teleportTo((ServerLevel) p.level(), gx + 16.4, gy, gz - 3, Set.of(), 0f, 0f, true);
        });
      });
      at(pl + k * 40 + 20, () -> Showcase.shot(mc, "aa_player_" + name));
    }
    at(pl + worn.length * 40 + 10, mc::stop);
  }
}
