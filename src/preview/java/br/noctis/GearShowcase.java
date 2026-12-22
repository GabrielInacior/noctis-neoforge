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


  private static net.minecraft.core.Holder<net.minecraft.world.item.equipment.trim.TrimPattern> pattern(ServerLevel l, String id) {
    return l.registryAccess().lookupOrThrow(net.minecraft.core.registries.Registries.TRIM_PATTERN)
        .getOrThrow(net.minecraft.resources.ResourceKey.create(net.minecraft.core.registries.Registries.TRIM_PATTERN, net.minecraft.resources.Identifier.fromNamespaceAndPath("noctis", id)));
  }

  private static net.minecraft.core.Holder<net.minecraft.world.item.equipment.trim.TrimMaterial> material(ServerLevel l, String id) {
    return l.registryAccess().lookupOrThrow(net.minecraft.core.registries.Registries.TRIM_MATERIAL)
        .getOrThrow(net.minecraft.resources.ResourceKey.create(net.minecraft.core.registries.Registries.TRIM_MATERIAL, net.minecraft.resources.Identifier.withDefaultNamespace(id)));
  }

  /**
   * Round three: the two cloaks as capes on stands and on the moving player (third person, back and front), armour trims of the two new patterns,
   * and the seven trophies on the floor and on a wall. Shots: run/showcase_gear3_{stands,trophies,trim,cloak_back,cloak_front,mantle_back,mantle_front}.png.
   */
  static void tick3(Minecraft mc, int time) {
    mc.options.hideGui = true;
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
        // row 0: cloak, mantle, a bloodline Eternal chestplate (its cape), then two trimmed sets
        String[][] stands = {
          {"", "travelling_cloak", "iron_leggings", "iron_boots"},
          {"", "wraith_mantle", "iron_leggings", "iron_boots"},
          {"silver_helmet", "silver_chestplate", "silver_leggings", "silver_boots"},
          {"wolfhide_helmet", "wolfhide_chestplate", "wolfhide_leggings", "wolfhide_boots"},
          {"moonsteel_helmet", "moonsteel_chestplate", "moonsteel_leggings", "moonsteel_boots"}};
        for (int i = 0; i < stands.length; i++) {
          var a = EntityType.ARMOR_STAND.create(l, EntitySpawnReason.COMMAND);
          a.setPos(gx + (i - 2) * 1.3, gy, gz);
          a.setYRot(180f);
          a.setShowArms(true);
          a.setNoBasePlate(true);
          a.setNoGravity(true);
          EquipmentSlot[] slots = {EquipmentSlot.HEAD, EquipmentSlot.CHEST, EquipmentSlot.LEGS, EquipmentSlot.FEET};
          for (int k = 0; k < 4; k++) {
            if (stands[i][k].isEmpty()) continue;
            var item = stands[i][k].startsWith("iron_") ? net.minecraft.world.item.Items.IRON_LEGGINGS : Foundry.item(stands[i][k]);
            if (stands[i][k].equals("iron_boots")) item = net.minecraft.world.item.Items.IRON_BOOTS;
            var st = new ItemStack(item);
            if (i >= 2) st.set(net.minecraft.core.component.DataComponents.TRIM, new net.minecraft.world.item.equipment.trim.ArmorTrim(
                material(l, i == 2 ? "gold" : i == 3 ? "copper" : "diamond"), pattern(l, i == 3 ? "talon" : "crescent")));
            a.setItemSlot(slots[k], st);
          }
          l.addFreshEntity(a);
        }
        // row 1: the trophies, seven on the floor; a wall behind a second row, seven on the wall
        var facing = net.minecraft.world.level.block.HorizontalDirectionalBlock.FACING;
        for (int i = 0; i < GearCraft.TROPHIES.length; i++) {
          var pos = new net.minecraft.core.BlockPos((int) Math.floor(gx) + (i - 3) * 2, (int) gy, (int) Math.floor(gz) + 20);
          var block = (net.minecraft.world.level.block.Block) ((net.minecraft.world.item.BlockItem) Foundry.item(GearCraft.TROPHIES[i].id())).getBlock();
          l.setBlock(pos.below(), net.minecraft.world.level.block.Blocks.POLISHED_ANDESITE.defaultBlockState(), 3);
          l.setBlock(pos, block.defaultBlockState().setValue(facing, net.minecraft.core.Direction.NORTH), 3);
          var wp = new net.minecraft.core.BlockPos(pos.getX() + 16, (int) gy + 1, (int) Math.floor(gz) + 20);
          for (int y = 0; y < 4; y++) for (int dx = -1; dx <= 0; dx++) l.setBlock(wp.offset(dx, y - 1, 1), net.minecraft.world.level.block.Blocks.STONE_BRICKS.defaultBlockState(), 3);
          l.setBlock(wp, block.defaultBlockState().setValue(facing, net.minecraft.core.Direction.NORTH).setValue(GearCraft.WALL, true), 3);
        }
        p.getInventory().setItem(0, new ItemStack(Foundry.item("moon_farglass")));
      });
    if (time == 50) { mc.options.setCameraType(CameraType.FIRST_PERSON); view(mc, 0, 180f, 1.55); }
    if (time == 70) Showcase.shot(mc, "gear3_stands");
    for (int k = 0; k < 4; k++) {
      if (time == 72 + k * 10) turn(mc, k * 90f);
      if (time == 78 + k * 10) Showcase.shot(mc, "gear3_stand_yaw" + (k * 90));
    }
    if (time == 125) mc.stop();
    if (time == 120) Showcase.run(mc, p -> p.teleportTo((ServerLevel) p.level(), gx, gy, gz + 12, Set.of(), 0f, 14f, true));
    if (time == 135) Showcase.shot(mc, "gear3_trophies");
    if (time == 136) Showcase.run(mc, p -> p.teleportTo((ServerLevel) p.level(), gx + 16, gy, gz + 12, Set.of(), 0f, 14f, true));
    if (time == 139) Showcase.shot(mc, "gear3_trophies_wall");
    // the player in a cloak, third person, walking
    if (time == 142) Showcase.run(mc, p -> {
      p.getInventory().clearContent();
      p.setItemSlot(EquipmentSlot.CHEST, new ItemStack(Foundry.item("travelling_cloak")));
      p.teleportTo((ServerLevel) p.level(), gx, gy, gz - 14, Set.of(), 0f, 5f, true);
      mc.execute(() -> mc.options.setCameraType(CameraType.THIRD_PERSON_BACK));
    });
    if (time > 150 && time <= 170) Showcase.run(mc, p -> p.teleportTo((ServerLevel) p.level(), gx, gy, p.getZ() + .27, Set.of(), 0f, 5f, true));
    if (time == 171) Showcase.shot(mc, "gear3_cloak_back");
    if (time == 175) Showcase.run(mc, p -> {
      p.setItemSlot(EquipmentSlot.CHEST, new ItemStack(Foundry.item("wraith_mantle")));
      p.teleportTo((ServerLevel) p.level(), gx - 4, gy, gz - 14, Set.of(), 0f, 5f, true);
    });
    if (time > 185 && time <= 205) Showcase.run(mc, p -> p.teleportTo((ServerLevel) p.level(), gx - 4, gy, p.getZ() + .27, Set.of(), 0f, 5f, true));
    if (time == 206) Showcase.shot(mc, "gear3_mantle_back");
    if (time == 210) { mc.execute(() -> mc.options.setCameraType(CameraType.THIRD_PERSON_FRONT)); Showcase.run(mc, p -> p.teleportTo((ServerLevel) p.level(), gx - 4, gy, gz - 14, Set.of(), 0f, 5f, true)); }
    if (time == 230) Showcase.shot(mc, "gear3_mantle_front");
    if (time == 232) Showcase.run(mc, p -> p.setItemSlot(EquipmentSlot.CHEST, new ItemStack(Foundry.item("travelling_cloak"))));
    if (time == 250) Showcase.shot(mc, "gear3_cloak_front");
    if (time == 256) mc.stop();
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
