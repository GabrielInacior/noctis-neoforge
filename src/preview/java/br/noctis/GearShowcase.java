package br.noctis;

import java.util.Set;
import net.minecraft.client.CameraType;
import net.minecraft.client.Minecraft;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.entity.EntitySpawnReason;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.EquipmentSlot;
import net.minecraft.world.entity.decoration.ArmorStand;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.GameType;
import net.minecraft.world.level.levelgen.Heightmap;

/**
 * Worn view of the plain gear sets: two rows of armour stands (six ore sets, five monster sets), seen from the front and from behind in daylight.
 * -PnoctisShowcase=plaingear. Shots: run/showcase_gear_{ore,mob}_{front,back}.png. Never shipped.
 */
final class GearShowcase {
  private static final String[] ORE = {"frostgold", "silver", "spirit_iron", "moonsteel", "sunstone", "vermilion", "gehenite"};
  private static final String[] MOB = {"wolfhide", "batskin", "shroud", "boneplate", "chitin"};
  private static double gx, gy, gz;

  static void tick(Minecraft mc, int time) {
    mc.options.hideGui = true;
    mc.options.setCameraType(CameraType.FIRST_PERSON);
    if (time == 20)
      Showcase.run(mc, p -> {
        p.setGameMode(GameType.CREATIVE);
        var s = p.level().getServer();
        s.getCommands().performPrefixedCommand(s.createCommandSourceStack(), "time set noon");
        s.getCommands().performPrefixedCommand(s.createCommandSourceStack(), "weather clear");
        ServerLevel l = (ServerLevel) p.level();
        gx = Math.floor(p.getX()) + .5;
        gz = Math.floor(p.getZ()) + 10.5;
        gy = l.getHeightmapPos(Heightmap.Types.MOTION_BLOCKING, new net.minecraft.core.BlockPos((int) gx, 0, (int) gz)).getY();
        row(l, ORE, gz, 180f);
        row(l, MOB, gz + 6, 180f);
      });
    if (time == 50) view(mc, 0, 180f, 1.55);
    if (time == 70) Showcase.shot(mc, "gear_ore_front");
    if (time == 80) view(mc, 1, 180f, 1.55);
    if (time == 100) Showcase.shot(mc, "gear_mob_front");
    if (time == 120) view(mc, 0, 0f, -1.55);
    if (time == 140) Showcase.shot(mc, "gear_ore_back");
    if (time == 150) view(mc, 1, 0f, -1.55);
    if (time == 170) Showcase.shot(mc, "gear_mob_back");
    if (time == 176) mc.stop();
  }

  /** Round two: the lapis, emerald and bloodstone sets and the cloak, mantle and headlamp on stands. Shots: run/showcase_gear2_{front,back}.png. */
  static void tick2(Minecraft mc, int time) {
    mc.options.hideGui = true;
    mc.options.setCameraType(CameraType.FIRST_PERSON);
    if (time == 20)
      Showcase.run(mc, p -> {
        p.setGameMode(GameType.CREATIVE);
        var s = p.level().getServer();
        s.getCommands().performPrefixedCommand(s.createCommandSourceStack(), "time set noon");
        s.getCommands().performPrefixedCommand(s.createCommandSourceStack(), "weather clear");
        ServerLevel l = (ServerLevel) p.level();
        gx = Math.floor(p.getX()) + .5;
        gz = Math.floor(p.getZ()) + 10.5;
        gy = l.getHeightmapPos(Heightmap.Types.MOTION_BLOCKING, new net.minecraft.core.BlockPos((int) gx, 0, (int) gz)).getY();
        String[][] stands = {
          {"lapis_helmet", "lapis_chestplate", "lapis_leggings", "lapis_boots"},
          {"emerald_helmet", "emerald_chestplate", "emerald_leggings", "emerald_boots"},
          {"bloodstone_helmet", "bloodstone_chestplate", "bloodstone_leggings", "bloodstone_boots"},
          {"miners_headlamp", "travelling_cloak", "", ""},
          {"", "wraith_mantle", "", ""}};
        for (int i = 0; i < stands.length; i++) {
          var a = EntityType.ARMOR_STAND.create(l, EntitySpawnReason.COMMAND);
          a.setPos(gx + (i - 2) * 1.2, gy, gz);
          a.setYRot(180f);
          a.setShowArms(true);
          a.setNoBasePlate(true);
          a.setNoGravity(true);
          EquipmentSlot[] slots = {EquipmentSlot.HEAD, EquipmentSlot.CHEST, EquipmentSlot.LEGS, EquipmentSlot.FEET};
          for (int k = 0; k < 4; k++) if (!stands[i][k].isEmpty()) a.setItemSlot(slots[k], new ItemStack(Foundry.item(stands[i][k])));
          l.addFreshEntity(a);
        }
      });
    if (time == 50) view(mc, 0, 180f, 1.55);
    if (time == 70) Showcase.shot(mc, "gear2_front");
    if (time == 90) view(mc, 0, 0f, -1.55);
    if (time == 110) Showcase.shot(mc, "gear2_back");
    if (time == 116) mc.stop();
  }

  private static void row(ServerLevel l, String[] sets, double z, float yaw) {
    for (int i = 0; i < sets.length; i++) {
      var a = EntityType.ARMOR_STAND.create(l, EntitySpawnReason.COMMAND);
      a.setPos(gx + (i - (sets.length - 1) / 2.0) * 1.2, gy, z);
      a.setYRot(yaw);
      a.setShowArms(true);
      a.setNoBasePlate(true);
      a.setNoGravity(true);
      String[] parts = {"helmet", "chestplate", "leggings", "boots"};
      EquipmentSlot[] slots = {EquipmentSlot.HEAD, EquipmentSlot.CHEST, EquipmentSlot.LEGS, EquipmentSlot.FEET};
      for (int k = 0; k < 4; k++) a.setItemSlot(slots[k], new ItemStack(Foundry.item(sets[i] + "_" + parts[k])));
      l.addFreshEntity(a);
    }
  }

  private static void turn(Minecraft mc, float yaw) {
    Showcase.run(mc, p -> {
      for (var a : p.level().getEntitiesOfClass(ArmorStand.class, p.getBoundingBox().inflate(40))) a.setYRot(yaw);
    });
  }

  /** The player stands in front of (side +1.55 blocks away: the row) or behind a row, looking at its middle. */
  private static void view(Minecraft mc, int rowIndex, float rowYaw, double dist) {
    Showcase.run(mc, p -> {
      double z = gz + rowIndex * 6;
      double px = gx, pz = rowYaw == 180f ? z - 5.0 : z + 5.0;
      float yaw = rowYaw == 180f ? 0f : 180f;
      p.teleportTo((ServerLevel) p.level(), px, gy, pz, Set.of(), yaw, 8f, true);
    });
  }
}
