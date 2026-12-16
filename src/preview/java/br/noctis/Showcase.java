package br.noctis;

import static br.noctis.Noctis.*;

import net.minecraft.client.Minecraft;
import net.minecraft.world.level.levelgen.structure.*;
import net.minecraft.world.level.levelgen.structure.pools.*;
import net.minecraft.world.level.levelgen.structure.pools.alias.PoolAliasLookup;
import net.minecraft.world.level.levelgen.structure.structures.JigsawStructure;
import net.minecraft.resources.*;
import net.minecraft.core.registries.Registries;
import net.minecraft.world.level.ChunkPos;
import net.minecraft.world.level.block.Rotation;
import java.util.Optional;
import net.minecraft.client.Screenshot;
import net.minecraft.core.BlockPos;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.level.GameType;

/** Optional capture scenes, selected with -PnoctisShowcase=bosses|menus. Never shipped. */
final class Showcase {
  static ServerPlayer player(Minecraft mc) {
    return mc.getSingleplayerServer().getPlayerList().getPlayer(mc.player.getUUID());
  }

  static void run(Minecraft mc, java.util.function.Consumer<ServerPlayer> task) {
    var s = mc.getSingleplayerServer();
    s.execute(() -> task.accept(player(mc)));
  }

  static void shot(Minecraft mc, String id) {
    Screenshot.grab(mc.gameDirectory, "showcase_" + id + ".png", mc.getMainRenderTarget(), 1,
        c -> System.out.println("NOCTIS SHOT " + c));
  }

  static void tick(Minecraft mc, int time, String mode) {
    mc.options.hideGui = mode.equals("bosses");
    if(mode.equals("review")){
      if(time<242)feeding(mc,time);
      else menus(mc,time-242);
      return;
    }
    if(mode.equals("feeding"))feeding(mc,time);
    else if(mode.equals("arenas"))arenas(mc,time);
    else if(mode.equals("wards"))wards(mc,time);
    else if(mode.equals("abbey"))abbey(mc,time);
    else if(mode.equals("courts"))courts(mc,time);
    else if (mode.equals("bosses")) bosses(mc, time);
    else if (mode.equals("menus")) menus(mc, time);
    else if (mode.equals("gehena")) gehena(mc, time);
    else if (mode.equals("fiends")) fiends(mc, time);
    else if (mode.equals("gear")) gear(mc, time);
    else if (mode.equals("duel")) duel(mc, time);
    else if (mode.equals("towns")) towns(mc, time);
    else if (mode.equals("chandeliers")) chandeliers(mc, time);
    else if (mode.equals("hall")) hall(mc, time);
    else if (mode.equals("webperf")) webperf(mc, time);
    else if (mode.equals("traits")) traits(mc, time);
    else if (mode.equals("sky")) SkyShowcase.sky(mc, time);
    else if (mode.equals("hud")) hud(mc, time);
    else if (mode.equals("forms")) forms(mc, time);
    else if (mode.equals("craft")) PolishShowcase.craft(mc, time);
  }

  // Fixed staging of adjacent pieces. Use the actual packaged NBT and keep monsters asleep.
  record Room(String id,int x,int y,int z,int rootX,int rootZ) {}
  static void feeding(Minecraft mc,int time) {
    if(time==15)run(mc,p->{
      p.setGameMode(GameType.SURVIVAL);
      put(p,"path",1);put(p,"line",0);put(p,"power",1);put(p,"tree",0xF00);put(p,"xp",20);
      data(p).putLong("shroud",now(p)+900);
      p.teleportTo(p.level(),.5,-60,.5,java.util.Set.of(),0,15,true);
      p.setItemInHand(net.minecraft.world.InteractionHand.MAIN_HAND,net.minecraft.world.item.ItemStack.EMPTY);
      Herald.queue(p,1);Ledger.screen(p,-3);
    });
    if(time==55)shot(mc,"initiation");
    if(time==100)run(mc,p->{put(p,"line",2);Herald.queue(p,5);Arts.sync(p);Web.sync(p);Ledger.screen(p,-3);});
    if(time==145)shot(mc,"oath_title");
    if(time==184)run(mc,p->{
      var cow=net.minecraft.world.entity.EntityType.COW.spawn(p.level(),p.blockPosition().offset(0,0,2),net.minecraft.world.entity.EntitySpawnReason.EVENT);
      cow.setNoAi(true);
      if(!Feeding.start(p,cow))throw new IllegalStateException("Bite failed");
    });
    if(time==200)shot(mc,"feeding");
    if(time==217)shot(mc,"blood_gain");
    if(time==223){
      QuickCast.toggle();
      var wheel=new net.neoforged.neoforge.client.event.InputEvent.MouseScrollingEvent(0,-1,false,false,false,0,0);
      QuickCast.scroll(wheel);
      if(!wheel.isCanceled()||QuickCast.selected!=1)throw new IllegalStateException("Art scroll");
      QuickCast.toggle();
      var items=new net.neoforged.neoforge.client.event.InputEvent.MouseScrollingEvent(0,-1,false,false,false,0,0);
      QuickCast.scroll(items);
      if(items.isCanceled())throw new IllegalStateException("Hotbar scroll");
      QuickCast.toggle();
      System.out.println("NOCTIS SELECT "+QuickCast.selected+" mode="+QuickCast.spells);
      QuickCast.cast();
    }
    if(time==235)shot(mc,"cast_hud");
    if(time==242)mc.stop();
  }
  static void arenas(Minecraft mc,int time) {
    mc.options.hideGui=true;
    Room[] rooms={
        new Room("sunken_catacombs",68,16,66,1,1),
        new Room("werewolf_den",62,6,92,1,1),
        new Room("black_cathedral",52,4,80,1,1),
        new Room("ivory_colossus",56,1,60,1,1),
        new Room("witchfinder_spire",48,69,48,0,0)};
    for(int i=0;i<rooms.length;i++){
      var room=rooms[i];
      int t=time-20-i*105,x=i*112;
      if(t==0)run(mc,p->{
        var l=p.level();
        p.setGameMode(GameType.SPECTATOR);
        l.getServer().getCommands().performPrefixedCommand(l.getServer().createCommandSourceStack(),"difficulty peaceful");
        var mgr=l.getStructureManager();
        var size=mgr.get(Identifier.fromNamespaceAndPath("noctis",room.id())).orElseThrow().getSize();
        int dx=size.getX(),dy=size.getY(),dz=size.getZ();
        for(int u=(room.x()-23)/dx;u<=(room.x()+23)/dx;u++)
          for(int w=(room.z()-23)/dz;w<=(room.z()+23)/dz;w++){
            int v=room.y()/dy;
            var id=u==room.rootX()&&v==0&&w==room.rootZ()?room.id():"dungeons/"+room.id()+"/t"+u+"_"+v+"_"+w;
            var template=mgr.get(Identifier.fromNamespaceAndPath("noctis",id)).orElseThrow();
            var pos=new BlockPos(x+u*dx-room.x(),64+v*dy-room.y(),w*dz-room.z());
            template.placeInWorld(l,pos,pos,new net.minecraft.world.level.levelgen.structure.templatesystem.StructurePlaceSettings().setIgnoreEntities(true),l.getRandom(),2);
          }
        p.teleportTo(l,x+.5,66.75,10.6,java.util.Set.of(),180,-6,true);
        System.out.println("ARENA STAGED "+room.id());
      });
      if(t==61)shot(mc,room.id()+"_arena");
      if(t==63)Preview.view(x+3.5,71,5.5,147,22);
      if(t==97)shot(mc,room.id()+"_dais");
    }
    if(time==552)mc.stop();
  }

  static void setup(Minecraft mc, int time) {
    if (time == 20)
      run(mc, p -> {
        var src = p.level().getServer().createCommandSourceStack();
        var cmd = p.level().getServer().getCommands();
        cmd.performPrefixedCommand(src, "gamerule advance_time false");
        cmd.performPrefixedCommand(src, "time set 6000");
        cmd.performPrefixedCommand(src, "difficulty peaceful");
        p.setGameMode(GameType.CREATIVE);
        p.teleportTo(p.level(), .5, -60, .5, java.util.Set.of(), 200, 0, true);
      });
    if (time == 30) mc.options.setCameraType(net.minecraft.client.CameraType.THIRD_PERSON_FRONT);
  }

  static final String[] TOWNS = {"vesper_town", "frostfang_lodge", "dawn_bastion", "vesper_castle", "thorn_capital", "pale_necropolis", "cinder_forge_city", "ashen_warcamp", "penitent_fortress"};

  /** Finds each settlement by natural generation (no templates placed by hand) and photographs it from above. */
  static void towns(Minecraft mc, int time) {
    mc.options.hideGui = true;
    if (System.getenv("NOCTIS_STRUCTS") != null) {
      var names = System.getenv("NOCTIS_STRUCTS").split(",");
      for (int i = 0; i < names.length; i++) TOWNS_DYN[i] = names[i];
      DYN = names.length;
    }
    int count = DYN > 0 ? DYN : System.getenv("NOCTIS_TOWNS") == null ? TOWNS.length : Integer.parseInt(System.getenv("NOCTIS_TOWNS"));
    int from = System.getenv("NOCTIS_TOWN_FROM") == null ? 0 : Integer.parseInt(System.getenv("NOCTIS_TOWN_FROM"));
    for (int i = 0; i < count; i++) {
      int start = 20 + i * 220, k = (DYN > 0 ? 0 : from) + i;
      if (time == start)
        run(mc, p -> {
          var srv = p.level().getServer();
          var l = i0(k) ? srv.getLevel(net.minecraft.world.level.Level.OVERWORLD) : srv.getLevel(Gehena.KEY);
          p.setGameMode(GameType.SPECTATOR);
          var reg = l.registryAccess().lookupOrThrow(net.minecraft.core.registries.Registries.STRUCTURE);
          var holder = reg.get(net.minecraft.resources.ResourceKey.create(net.minecraft.core.registries.Registries.STRUCTURE, net.minecraft.resources.Identifier.fromNamespaceAndPath("noctis", name(k))));
          if (holder.isEmpty()) { System.out.println("NOCTIS TOWN NO STRUCTURE " + name(k)); return; }
          var found = l.getChunkSource().getGenerator().findNearestMapStructure(l, net.minecraft.core.HolderSet.direct(holder.get()), new BlockPos(k * 1200, 80, 0), 120, false);
          if (found == null) {
            System.out.println("NOCTIS TOWN NOT FOUND " + name(k) + ", placing by command");
            int px = k * 400, pz = 600;
            l.getChunk(px >> 4, pz >> 4);
            int gy = l.getHeight(net.minecraft.world.level.levelgen.Heightmap.Types.WORLD_SURFACE, px, pz);
            var src = srv.createCommandSourceStack().withLevel(l).withPosition(new net.minecraft.world.phys.Vec3(px, gy, pz)).withSuppressedOutput();
            for (int dx = -2; dx <= 2; dx++) for (int dz = -2; dz <= 2; dz++) l.setChunkForced((px >> 4) + dx * 3, (pz >> 4) + dz * 3, true);
            srv.getCommands().performPrefixedCommand(src, "place structure noctis:" + name(k) + " " + px + " " + gy + " " + pz);
            System.out.println("NOCTIS TOWN PLACED " + name(k) + " at " + px + " " + gy + " " + pz);
            p.teleportTo(l, px + .5, gy + 70, pz - 80, java.util.Set.of(), 0, 38, true);
            return;
          }
          var at = found.getFirst();
          l.getChunk(at.getX() >> 4, at.getZ() >> 4);
          System.out.println("NOCTIS TOWN " + name(k) + " at " + at.getX() + " " + at.getZ());
          int y = l.getHeight(net.minecraft.world.level.levelgen.Heightmap.Types.WORLD_SURFACE, at.getX(), at.getZ());
          p.teleportTo(l, at.getX() + .5, y + 70, at.getZ() - 80, java.util.Set.of(), 0, 38, true);
        });
      if (time == start + 180) shot(mc, "town_" + name(k));
    }
    if (time == 20 + count * 220 + 10) mc.stop();
  }

  /** Hangs the grand chandeliers under a dark ceiling and photographs each from below and the side. */
  static void chandeliers(Minecraft mc, int time) {
    mc.options.hideGui = true;
    if (time == 20)
      run(mc, p -> {
        var l = p.level();
        var src = l.getServer().createCommandSourceStack();
        l.getServer().getCommands().performPrefixedCommand(src, "gamerule advance_time false");
        l.getServer().getCommands().performPrefixedCommand(src, "time set 18000");
        p.setGameMode(GameType.SPECTATOR);
        for (int k = 0; k < Chandeliers.LINES.length; k++) {
          int bx = k * 12;
          for (int x = bx - 5; x <= bx + 5; x++) for (int z = -5; z <= 5; z++) {
            l.setBlockAndUpdate(new BlockPos(x, -44, z), net.minecraft.world.level.block.Blocks.BLACKSTONE.defaultBlockState());
            l.setBlockAndUpdate(new BlockPos(x, -58, z), net.minecraft.world.level.block.Blocks.BLACKSTONE.defaultBlockState());
          }
          for (int y = -45; y >= -51; y--) l.setBlockAndUpdate(new BlockPos(bx, y, 0), net.minecraft.world.level.block.Blocks.IRON_CHAIN.defaultBlockState());
          l.setBlockAndUpdate(new BlockPos(bx, -52, 0), Flora.block(Chandeliers.LINES[k] + "_grand_chandelier").defaultBlockState());
        }
      });
    for (int k = 0; k < Chandeliers.LINES.length; k++) {
      int start = 50 + k * 50, kk = k;
      if (time == start) run(mc, p -> p.teleportTo(p.level(), kk * 12 + .5, -55.6, 7.5, java.util.Set.of(), 180, -22, true));
      if (time == start + 25) shot(mc, "chandelier_" + Chandeliers.LINES[k]);
    }
    if (time == 50 + Chandeliers.LINES.length * 50 + 10) mc.stop();
  }

  /** A fresh vampire binds a pact, lands in the Hall of Oaths, looks at the altars, previews one and swears. */
  static void hall(Minecraft mc, int time) {
    mc.options.hideGui = true;
    int pact = Integer.parseInt(System.getenv().getOrDefault("NOCTIS_HALL_PACT", "1"));
    if (time == 20)
      run(mc, p -> {
        put(p, "nohall", 0);
        put(p, "path", pact);
        put(p, "line", 0);
        data(p).remove("hallDim");
        p.setGameMode(GameType.SURVIVAL);
        System.out.println("NOCTIS HALL ENTER " + Hall.enter(p) + " from " + p.blockPosition());
      });
    if (time == 70) mc.options.setCameraType(net.minecraft.client.CameraType.FIRST_PERSON);
    if (time == 90) shot(mc, "hall_entry" + pact);
    // The cross from above, then each of two arms from the crossing, then a mural up close.
    if (time == 95) run(mc, p -> { p.setGameMode(GameType.SPECTATOR); p.teleportTo((net.minecraft.server.level.ServerLevel) p.level(), Hall.originX(pact) + .5, Hall.FLOOR + 48, 61.5, java.util.Set.of(), 180, 28, true); });
    if (time == 135) shot(mc, "hall_aerial" + pact);
    if (time == 140) run(mc, p -> p.teleportTo((net.minecraft.server.level.ServerLevel) p.level(), Hall.originX(pact) + .5, Hall.FLOOR + 6, 14.5, java.util.Set.of(), 180, -2, true));
    if (time == 170) shot(mc, "hall_altars" + pact);
    if (time == 175) run(mc, p -> p.teleportTo((net.minecraft.server.level.ServerLevel) p.level(), Hall.originX(pact) - 3.5, Hall.FLOOR + 3, 1.5, java.util.Set.of(), -90, -2, true));
    if (time == 205) shot(mc, "hall_nave" + pact);
    if (time == 210) run(mc, p -> p.teleportTo((net.minecraft.server.level.ServerLevel) p.level(), Hall.originX(pact) + .5, Hall.FLOOR + 4, -16.5, java.util.Set.of(), 180, -22, true));
    if (time == 240) shot(mc, "hall_mural" + pact);
    if (time == 245) run(mc, p -> { p.setGameMode(GameType.SURVIVAL); p.teleportTo((net.minecraft.server.level.ServerLevel) p.level(), Hall.originX(pact) + .5, Hall.FLOOR + 1, Hall.SPAWN_Z, java.util.Set.of(), 180, 0, true); });
    if (time == 255) mc.setScreen(new HallScreen((pact - 1) * 4 + 1));
    if (time == 270) shot(mc, "hall_preview" + pact);
    if (time == 275) mc.setScreen(null);
    if (time == 280) run(mc, p -> Hall.choose(p, (pact - 1) * 4 + 1));
    if (time == 310) {
      System.out.println("NOCTIS HALL BACK dim=" + mc.level.dimension() + " pos=" + mc.player.blockPosition() + " line=" + (mc.player != null));
      shot(mc, "hall_return" + pact);
    }
    if (time == 318) {
        mc.options.hideGui=false;
        mc.setScreen(new net.minecraft.client.gui.screens.inventory.InventoryScreen(mc.player));
      }
      if(time==332){
        if(pact==1 && mc.player.isOnFire())throw new IllegalStateException("Oath shelter failed");
        shot(mc,"inventory"+pact);
      }
      if(time==335) {
        var buttons=mc.screen.children().stream().filter(b->b instanceof PactShortcuts.Tab).toList();
        if(buttons.size()!=4)throw new IllegalStateException("Missing pact buttons");
        ((PactShortcuts.Tab)buttons.get(1)).onPress(null);
      }
      if(time==348){
        if(!(mc.screen instanceof WebScreen))throw new IllegalStateException("Web shortcut");
        shot(mc,"shortcut_web"+pact);
        PactShortcuts.press(2);
      }
      if(time==361){
        if(!(mc.screen instanceof ArtScreen))throw new IllegalStateException("Arts shortcut");
        shot(mc,"shortcut_arts"+pact);
        PactShortcuts.press(3);
      }
      if(time==386){
        if(!(mc.screen instanceof Grimoire g && g.wheel))throw new IllegalStateException("Wheel shortcut");
        System.out.println("SHORTCUTS VERIFIED "+pact);
        PactShortcuts.press(0);
      }
      if(time==410){
        if(!(mc.screen instanceof Grimoire g && !g.wheel && g.f()==pact))throw new IllegalStateException("Book shortcut");
        System.out.println("BOOK VERIFIED "+pact);
        mc.stop();
      }
  }

  static final String[] TOWNS_DYN = new String[40];
  static int DYN = 0;

  static String name(int k) {
    return DYN > 0 ? TOWNS_DYN[k] : TOWNS[k];
  }

  /** Opens the Blood Web at several zooms and lets the screen log its own draw time. */
  static void webperf(Minecraft mc, int time) {
    if (time == 5) {
      mc.options.enableVsync().set(false);
      mc.options.framerateLimit().set(260);
    }
    if (time == 20)
      run(mc, p -> {
        put(p, "path", 1);
        put(p, "line", 3);
        Web.gainXp(p, 30000);
        for (int n = 1; n < 120; n++) Web.take(p, n);
        Web.sync(p);
        Arts.sync(p);
      });
    if (time == 70) System.out.println("NOCTIS FPS world " + mc.getFps());
    if (time == 90) mc.setScreen(new WebScreen());
    if (time == 200) System.out.println("NOCTIS FPS web zoom1 " + mc.getFps());
    if (time == 210 && mc.screen instanceof WebScreen w) w.fitMap();
    if (time == 320) System.out.println("NOCTIS FPS web overview " + mc.getFps());
    if (time == 330 && mc.screen instanceof WebScreen w) w.zoom = 2.2;
    if (time == 440) System.out.println("NOCTIS FPS web zoom2.2 " + mc.getFps());
    if (time == 450) mc.setScreen(new ArtScreen(1));
    if (time == 560) System.out.println("NOCTIS FPS arts " + mc.getFps());
    if (time == 570) mc.setScreen(null);
    if (time == 600) mc.stop();
  }

  /** Every bloodline's traits on the player, front and back, not transformed. */
  /** Photographs the in-world HUD of three bloodlines with the GUI on, first person, in survival. */
  static void hud(Minecraft mc, int time) {
    mc.options.hideGui = false;
    if (time == 20)
      run(mc, p -> {
        var src = p.level().getServer().createCommandSourceStack();
        var cmd = p.level().getServer().getCommands();
        cmd.performPrefixedCommand(src, "gamerule advance_time false");
        cmd.performPrefixedCommand(src, "time set 18000");
        cmd.performPrefixedCommand(src, "difficulty peaceful");
        p.setGameMode(GameType.SURVIVAL);
        p.teleportTo(p.level(), .5, -60, .5, java.util.Set.of(), 200, 10, true);
      });
    int[] lines = {0, 4, 8};
    for (int k = 0; k < lines.length; k++) {
      int start = 50 + k * 90, line = lines[k];
      if (time == start)
        run(mc, p -> {
          put(p, "path", Bloodline.pact(line));
          put(p, "line", line + 1);
          put(p, "power", 60);
          put(p, "blevel", 4);
          data(p).remove("end");
          Web.sync(p);
          Ledger.screen(p, -3);
        });
      if (time == start + 50) shot(mc, "hud_" + Bloodline.LINES[line].id());
    }
    if (time == 50 + lines.length * 90 + 5) mc.stop();
  }

  static void traits(Minecraft mc, int time) {
    mc.options.hideGui = true;
    setup(mc, time);
    for (int k = 0; k < Bloodline.LINES.length; k++) {
      int start = 60 + k * 90, line = k;
      if (time == start)
        run(mc, p -> {
          for (var e : net.minecraft.world.entity.EquipmentSlot.values()) p.setItemSlot(e, net.minecraft.world.item.ItemStack.EMPTY);
          p.setGameMode(GameType.CREATIVE);
          p.level().getServer().getCommands().performPrefixedCommand(p.level().getServer().createCommandSourceStack(), "time set 18000");
          put(p, "path", Bloodline.pact(line));
          put(p, "line", line + 1);
          data(p).remove("end");
          p.setYRot(200);
        });
      if (time == start) mc.options.setCameraType(net.minecraft.client.CameraType.THIRD_PERSON_FRONT);
      if (time == start + 45) shot(mc, "trait_" + Bloodline.LINES[line].id() + "_front");
      if (time == start + 48) mc.options.setCameraType(net.minecraft.client.CameraType.THIRD_PERSON_BACK);
      if (time == start + 75) shot(mc, "trait_" + Bloodline.LINES[line].id() + "_back");
    }
    if (time == 60 + Bloodline.LINES.length * 90 + 5) mc.stop();
  }

  static boolean i0(int k) {
    return DYN > 0 ? !GEHENA_GIANTS.contains(TOWNS_DYN[k]) : k < 4;
  }

  static final java.util.Set<String> GEHENA_GIANTS = java.util.Set.of("flesh_labyrinth", "ivory_colossus", "glacial_catacombs");

  static final String[] GEAR_SETS = {"vesper", "frost", "dawn", "gunwarden"};
  static final String[] GEAR_HELD = {"crimson_scythe", "moonclaw", "sunlance", "silver_flintlock"};
  static final String[] GEAR_OFF = {"vesper_aegis", "bone_recurve", "dawn_pavise", "flintlock_pistol"};

  /** Wears every tier of four sets with a weapon in each hand and photographs it in F5. */
  /** Twin Kukris: one dagger per hand, in third person and first person, idle and mid-swing. */
  static void duel(Minecraft mc, int time) {
    mc.options.hideGui = time < 100;
    setup(mc, time);
    if (time == 40)
      run(mc, p -> {
        for (var e : net.minecraft.world.entity.EquipmentSlot.values()) p.setItemSlot(e, net.minecraft.world.item.ItemStack.EMPTY);
        put(p, "path", 3);
        put(p, "line", 12);
        p.setItemSlot(net.minecraft.world.entity.EquipmentSlot.MAINHAND, new net.minecraft.world.item.ItemStack(Foundry.item("twin_kukris")));
        p.setYRot(200);
      });
    if (time == 45) mc.options.setCameraType(net.minecraft.client.CameraType.THIRD_PERSON_FRONT);
    if (time == 70) shot(mc, "duel_front");
    if (time == 72)
      run(mc, p -> p.setItemSlot(net.minecraft.world.entity.EquipmentSlot.MAINHAND, new net.minecraft.world.item.ItemStack(net.minecraft.world.item.Items.IRON_SWORD)));
    if (time == 90) shot(mc, "duel_ref_sword");
    if (time == 92)
      run(mc, p -> p.setItemSlot(net.minecraft.world.entity.EquipmentSlot.MAINHAND, new net.minecraft.world.item.ItemStack(Foundry.item("twin_kukris"))));
    if (time == 95) mc.options.setCameraType(net.minecraft.client.CameraType.FIRST_PERSON);
    if (time == 125) shot(mc, "duel_first");
    if (time == 130) run(mc, p -> p.swing(net.minecraft.world.InteractionHand.MAIN_HAND));
    if (time == 134) shot(mc, "duel_swing1");
    if (time == 138) shot(mc, "duel_swing2");
    if (time == 160) mc.stop();
  }

  static void gear(Minecraft mc, int time) {
    mc.options.hideGui = true;
    setup(mc, time);
    for (int k = 0; k < GEAR_SETS.length * 5; k++) {
      int start = 40 + k * 30, set = k / 5, tier = k % 5;
      if (time == start)
        run(mc, p -> {
          String id = Foundry.TIERS[tier] + GEAR_SETS[set];
          var slots = new net.minecraft.world.entity.EquipmentSlot[] {
            net.minecraft.world.entity.EquipmentSlot.HEAD, net.minecraft.world.entity.EquipmentSlot.CHEST,
            net.minecraft.world.entity.EquipmentSlot.LEGS, net.minecraft.world.entity.EquipmentSlot.FEET};
          String[] parts = {"_helmet", "_chestplate", "_leggings", "_boots"};
          for (int i = 0; i < 4; i++) p.setItemSlot(slots[i], new net.minecraft.world.item.ItemStack(Foundry.item(id + parts[i])));
          p.setItemSlot(net.minecraft.world.entity.EquipmentSlot.MAINHAND, new net.minecraft.world.item.ItemStack(Foundry.item(tier == 0 ? GEAR_HELD[set] : id + "_blade")));
          p.setItemSlot(net.minecraft.world.entity.EquipmentSlot.OFFHAND, new net.minecraft.world.item.ItemStack(Foundry.item(GEAR_OFF[set])));
          p.setYRot(200 + tier * 8);
        });
      if (time == start + 20) shot(mc, "gear_" + GEAR_SETS[set] + "_" + tier);
    }
    if (time == 40 + GEAR_SETS.length * 5 * 30 + 10) mc.stop();
  }

  /** Swears each bloodline, transforms at stages I, II and III and photographs the form. */
  static void forms(Minecraft mc, int time) {
    mc.options.hideGui = true;
    setup(mc, time);
    // NOCTIS_FORM=<line id> limits the scene to one bloodline.
    String only = System.getenv("NOCTIS_FORM");
    int first = 0;
    for (int i = 0; i < Bloodline.LINES.length; i++) if (Bloodline.LINES[i].id().equals(only)) first = i;
    int n = only == null ? Bloodline.LINES.length * 3 : 3;
    for (int k = 0; k < n; k++) {
      int start = 40 + k * 40, line = first + k / 3, stage = k % 3 + 1;
      if (time == start)
        run(mc, p -> {
          for (var e : net.minecraft.world.entity.EquipmentSlot.values()) p.setItemSlot(e, net.minecraft.world.item.ItemStack.EMPTY);
          put(p, "path", line / 4 + 1);
          put(p, "line", line + 1);
          put(p, "xp", stage == 1 ? 0 : stage == 2 ? 20 : 50);
          put(p, "trials", stage >= 2 ? 1 : 0);
          put(p, "wins", stage == 3 ? 7 : 0);
          put(p, "power", 200);
          data(p).remove("cool");
          data(p).remove("end");
          transform(p);
          p.setYRot(200);
        });
      if (time == start + 26) shot(mc, "form_" + Bloodline.LINES[line].id() + "_" + stage);
    }
    if (time == 40 + n * 40 + 10) mc.stop();
  }

  static volatile Rotation turn=Rotation.NONE;
  static void wardView(int x,int dx,int y,int dz,float yaw,float pitch){
    var v=new BlockPos(dx,0,dz).rotate(turn);
    Preview.view(x+v.getX()+.5,y,v.getZ()+.5,yaw+turn.rotate(net.minecraft.core.Direction.SOUTH).toYRot(),pitch);
  }
  static void wards(Minecraft mc,int t){
    mc.options.hideGui=true;
    if(t==10)run(mc,p->{
      var s=p.level().getServer();
      s.getCommands().performPrefixedCommand(s.createCommandSourceStack(),"time set 11500");
      s.getCommands().performPrefixedCommand(s.createCommandSourceStack(),"difficulty peaceful");
      p.setGameMode(GameType.SPECTATOR);
    });
    for(int i=0;i<6;i++){
      int x=128*(i+1),at=t-32-i*122;
      String site=new String[]{"vesper_city","fang_hold","hunter_village"}[i%3],key=site+i;
      if(at==0)run(mc,p->{
        var l=p.level();var gen=l.getChunkSource().getGenerator();
        var pos=new BlockPos(x,-59,0);
        var pool=l.registryAccess().lookupOrThrow(Registries.TEMPLATE_POOL).getOrThrow(ResourceKey.create(Registries.TEMPLATE_POOL,Identifier.fromNamespaceAndPath("noctis",site)));
        var ctx=new Structure.GenerationContext(l.registryAccess(),gen,gen.getBiomeSource(),l.getChunkSource().randomState(),l.getStructureManager(),l.getSeed(),ChunkPos.containing(pos),l,b->true);
        var stub=JigsawPlacement.addPieces(ctx,pool,Optional.of(Identifier.fromNamespaceAndPath("noctis","heart")),1,pos,false,Optional.empty(),new JigsawStructure.MaxDistance(128),PoolAliasLookup.EMPTY,JigsawStructure.DEFAULT_DIMENSION_PADDING,JigsawStructure.DEFAULT_LIQUID_SETTINGS).orElseThrow();
        var pieces=stub.getPiecesBuilder().build().pieces();
        turn=pieces.getFirst().getRotation();
        System.out.println("NOCTIS DISTRICT "+key+" "+pieces.size()+" "+turn);
        for(var part:pieces)if(part instanceof PoolElementStructurePiece piece){
          System.out.println("NOCTIS LOT "+piece.getElement());
          piece.place(l,l.structureManager(),gen,l.getRandom(),BoundingBox.infinite(),pos,false);
        }
        p.teleportTo(l,x+.5,-23,38.5,java.util.Set.of(),180,28,true);
      });
      if(at==34)wardView(x,32,-21,48,149,29);
      if(at==67)shot(mc,key);
      if(at==69)wardView(x,6,-54,10,170,-12);
      if(at==90)shot(mc,key+"_square");
      if(at==93)wardView(x,0,-49,4,180,-15);
      if(at==116)shot(mc,key+"_seat");
    }
    if(t==775)mc.stop();
  }
  static void abbey(Minecraft mc,int t){
 mc.options.hideGui=true;
 if(t==12){Preview.place(0);run(mc,p->{
 var s=p.level().getServer();
 s.getCommands().performPrefixedCommand(s.createCommandSourceStack(),"time set 12000");
 s.getCommands().performPrefixedCommand(s.createCommandSourceStack(),"difficulty peaceful");
 });}
 if(t==44)Preview.view(-12,-50,-27,-18,-14);
 if(t==73)shot(mc,"abbey");
 if(t==78)Preview.view(.5,-58,9,0,-14);
 if(t==101)shot(mc,"pews");
 if(t==104)Preview.view(7,-55,16.5,-90,-9);
 if(t==123)shot(mc,"chalice");
 if(t==126)Preview.view(7,-55,24.5,-90,-9);
 if(t==145)shot(mc,"keep");
 if(t==150)Preview.view(-16,-55,25,90,0);
 if(t==154)Preview.view(.5,-58,14,-42,-12);
 if(t==180)shot(mc,"transept");
 if(t==182)Preview.view(43,-26,-9,54,18);
 if(t==222)shot(mc,"crossing");
 for(int i=0;i<3;i++){
 int at=t-240-i*105, x=(i+1)*80;
 String key=new String[]{"velvet_caravan","winter_moot","lantern_hospice"}[i];
 if(at==0)run(mc,p->{
 var l=p.level();
 var a=l.getStructureManager().get(net.minecraft.resources.Identifier.fromNamespaceAndPath("noctis",key)).orElseThrow();
 var pos=new BlockPos(x-14,-63,0);
 a.placeInWorld(l,pos,pos,new net.minecraft.world.level.levelgen.structure.templatesystem.StructurePlaceSettings(),l.getRandom(),2);
 p.teleportTo(l,x+.5,-52,-5,java.util.Set.of(),0,25,true);
 });
 if(at==28)Preview.view(x-14,-47,-12,-29,25);
 if(at==56)shot(mc,key);
 if(at==59)Preview.view(x+.5,-58,2,0,1);
 if(at==83)shot(mc,key+"_walk");
 if(at==85 && i==0)Preview.view(x+.5,-58,17,0,5);
 if(at==102 && i==0)shot(mc,"tent");
 }
 if(t==565)mc.stop();
 }

  static void courts(Minecraft mc,int t){
    mc.options.hideGui=true;
    if(t==10){
      run(mc,p->{
        var server=p.level().getServer();
        server.getCommands().performPrefixedCommand(server.createCommandSourceStack(),"time set 12600");
        server.getCommands().performPrefixedCommand(server.createCommandSourceStack(),"difficulty peaceful");
      });
      Preview.place(0);
    }
    if(t==45)Preview.view(-12,-52,-25,-18,-14);
    if(t==80)shot(mc,"rose");
    if(t==85)Preview.view(.5,-58,9,0,-16);
    if(t==115)shot(mc,"choir");
    if(t==120)Preview.view(.5,-53,10,0,37);
    String[] spells={"boiling_blood","avalanche","judgment"};
    for(int k=0;k<spells.length;k++){
      String id=spells[k];
      int start=150+k*39;
      if(t==start)run(mc,p->{
        var spell=Spellcraft.of(id);
        put(p,"path",Bloodline.pact(spell.line()));
        put(p,"line",spell.line()+1);
        Spellcraft.cast(p,spell,null);
      });
      if(t==start+9)shot(mc,id);
      if(t==start+5)shot(mc,id+"_rise");
      if(t==start+13)shot(mc,id+"_fade");
    }
    if(t==267)run(mc,p->Spellcraft.cast(p,Spellcraft.of("coven_circle"),null));
    if(t==285)shot(mc,"circle");
    if(t==300)Preview.view(.5,-58.95,17,0,31);
    if(t==310)mc.options.setCameraType(net.minecraft.client.CameraType.THIRD_PERSON_BACK);
    if(t==323)run(mc,p->Spellcraft.cast(p,Spellcraft.of("noble_blood"),null));
    if(t==339)shot(mc,"ascend");
    if(t==350)mc.options.setCameraType(net.minecraft.client.CameraType.FIRST_PERSON);
    for(int i=1;i<=3;i++){
      int time=t-360-(i-1)*120;
      if(time==0)Preview.place(i);
      if(time==30)Preview.view(i*100+.5,-56,-10,0,-8);
      if(time==58)shot(mc,"gate"+i);
      if(time==60)Preview.view(i*100-5,-55,19,-23,18);
      if(time==90)shot(mc,"square"+i);
      if(time==92)Preview.view(i*100+1,-56,23,49,9);
      if(time==115)shot(mc,"market"+i);
    }
    if(t==730)mc.stop();
  }

  static void bosses(Minecraft mc, int time) {
    int n = Dread.KINDS.length;
    if (time == 20)
      run(mc, p -> {
        var l = p.level();
        l.getServer().getCommands().performPrefixedCommand(l.getServer().createCommandSourceStack(), "gamerule advance_time false");
        l.getServer().getCommands().performPrefixedCommand(l.getServer().createCommandSourceStack(), "time set 6000");
        l.getServer().getCommands().performPrefixedCommand(l.getServer().createCommandSourceStack(), "difficulty normal");
        p.setGameMode(GameType.SPECTATOR);
      });
    // One boss at a time: spawn, frame it, capture idle, force an attack, capture the tell.
    for (int k = 0; k < n; k++) {
      int start = 40 + k * 90, kind = k;
      if (time == start)
        run(mc, p -> {
          var l = p.level();
          l.getEntitiesOfClass(Dread.Boss.class, p.getBoundingBox().inflate(200)).forEach(b -> b.discard());
          var at = new BlockPos(kind * 40, -60, 0);
          var boss = Dread.spawn(l, at, kind, null);
          boss.setNoAi(true);
          boss.setYRot(-25);
          boss.yBodyRot = -25;
          boss.yHeadRot = -25;
          double dist = 3.5 + Dread.KINDS[kind].scale() * 3.2;
          p.teleportTo(l, kind * 40 + .5 + dist * .35, -59 + Dread.KINDS[kind].scale() * 1.4, dist, java.util.Set.of(), 160, 8, true);
        });
      if (time == start + 30) shot(mc, "boss_" + k + "_idle");
      if (time == start + 34)
        run(mc, p -> p.level().getEntitiesOfClass(Dread.Boss.class, p.getBoundingBox().inflate(200)).forEach(b -> {
          int[] pool = b.kindData().pools()[2];
          b.getEntityData().set(Dread.Boss.ATTACK, pool[pool.length - 1]);
        }));
      if (time == start + 34 + 22) shot(mc, "boss_" + k + "_attack");
    }
    if (time == 40 + n * 90 + 10) mc.stop();
  }

  /** Each Gehena fiend at dusk, framed from the front, then mid-strike. */
  static void fiends(Minecraft mc, int time) {
    mc.options.hideGui = true;
    int n = Fiends.KINDS.length;
    if (time == 20)
      run(mc, p -> {
        var src = p.level().getServer().createCommandSourceStack();
        p.level().getServer().getCommands().performPrefixedCommand(src, "gamerule advance_time false");
        p.level().getServer().getCommands().performPrefixedCommand(src, "time set 13500");
        p.level().getServer().getCommands().performPrefixedCommand(src, "difficulty normal");
        p.setGameMode(GameType.SPECTATOR);
      });
    for (int k = 0; k < n; k++) {
      int start = 40 + k * 60, kind = k;
      if (time == start)
        run(mc, p -> {
          var l = p.level();
          l.getEntitiesOfClass(Fiends.Fiend.class, p.getBoundingBox().inflate(300)).forEach(f -> f.discard());
          var f = Fiends.HOLDERS.get(kind).get().create(l, net.minecraft.world.entity.EntitySpawnReason.TRIGGERED);
          f.snapTo(kind * 30 + .5, -60, .5, -25, 0);
          f.setNoAi(true);
          f.yBodyRot = -25;
          f.yHeadRot = -25;
          l.addFreshEntity(f);
          p.teleportTo(l, kind * 30 + 1.6, -58.4, 3.8, java.util.Set.of(), 160, 12, true);
        });
      if (time == start + 26) shot(mc, "fiend_" + k + "_idle");
      if (time == start + 30)
        run(mc, p -> p.level().getEntitiesOfClass(Fiends.Fiend.class, p.getBoundingBox().inflate(300)).forEach(f -> f.swing(net.minecraft.world.InteractionHand.MAIN_HAND)));
      if (time == start + 34) shot(mc, "fiend_" + k + "_strike");
    }
    if (time == 40 + n * 60 + 10) mc.stop();
  }

  static final String[] BIOMES = {
    "thornlands", "weeping_grove", "sanguine_sea", "ivory_wastes", "mirror_lakes", "ember_fen",
    "obsidian_spires", "glacier_of_sorrow", "salt_of_ashes", "penitent_dunes", "charnel_fields",
    "flesh_maw", "vein_caverns", "hollow_deeps", "frozen_catacombs"
  };
  static final java.util.Set<String> CAVES = java.util.Set.of("flesh_maw", "vein_caverns", "hollow_deeps", "frozen_catacombs");

  /** Flies to each Gehena surface biome and photographs it from above the treeline. */
  static void gehena(Minecraft mc, int time) {
    mc.options.hideGui = true;
    if (time == 1 && "caves".equals(System.getProperty("noctis.only"))) {}
    for (int i = 0; i < BIOMES.length; i++) {
      int start = 20 + i * 140, b = i;
      if (time == start)
        run(mc, p -> {
          var srv = p.level().getServer();
          var l = srv.getLevel(Gehena.KEY);
          p.setGameMode(GameType.SPECTATOR);
          var found = l.findClosestBiome3d(h -> h.unwrapKey().map(k -> k.identifier().getPath().equals(BIOMES[b])).orElse(false), new BlockPos(b * 900, 80, 0), 6400, 32, 64);
          if (found == null) {
            System.out.println("NOCTIS BIOME MISSING " + BIOMES[b]);
            return;
          }
          var at = found.getFirst();
          l.getChunk(at.getX() >> 4, at.getZ() >> 4);
          boolean cave = CAVES.contains(BIOMES[b]);
          int y = cave ? at.getY() : l.getHeight(net.minecraft.world.level.levelgen.Heightmap.Types.MOTION_BLOCKING, at.getX(), at.getZ());
          System.out.println("NOCTIS BIOME " + BIOMES[b] + " at " + at.getX() + " " + y + " " + at.getZ());
          // Cave biomes: stand in the open air of the cave, looking along it.
          if (cave) {
            // Find a dry pocket with a floor and headroom near the biome sample.
            BlockPos spot = null;
            search:
            for (int r = 0; r <= 48 && spot == null; r += 4)
              for (int dx = -r; dx <= r; dx += 4)
                for (int dz = -r; dz <= r; dz += 4) {
                  if (Math.max(Math.abs(dx), Math.abs(dz)) != r) continue;
                  l.getChunk((at.getX() + dx) >> 4, (at.getZ() + dz) >> 4);
                  for (int yy = y - 24; yy <= y + 24; yy++) {
                    var q = new BlockPos(at.getX() + dx, yy, at.getZ() + dz);
                    if (l.getBlockState(q.below()).isSolid() && l.getBlockState(q).isAir() && l.getBlockState(q.above()).isAir()
                        && l.getBlockState(q.above(2)).isAir() && l.getBlockState(q.above(3)).isAir()) {
                      spot = q;
                      break search;
                    }
                  }
                }
            var pos = spot == null ? new BlockPos(at.getX(), y, at.getZ()) : spot;
            System.out.println("NOCTIS CAVE SPOT " + BIOMES[b] + " " + pos + (spot == null ? " (none)" : ""));
            p.teleportTo(l, pos.getX() + .5, pos.getY() + 1.6, pos.getZ() + .5, java.util.Set.of(), 35, 8, true);
            p.addEffect(new net.minecraft.world.effect.MobEffectInstance(net.minecraft.world.effect.MobEffects.NIGHT_VISION, 400, 0, true, false));
          } else p.teleportTo(l, at.getX() + .5, y + 14, at.getZ() + .5, java.util.Set.of(), 35, 28, true);
        });
      if (time == start + 120) shot(mc, "gehena_" + BIOMES[b]);
    }
    if (time == 20 + BIOMES.length * 140 + 10) mc.stop();
  }

  static void menus(Minecraft mc, int time) {
    for (int line = 0; line < Bloodline.LINES.length; line++) {
      int start = 30 + line * 24, l = line;
      if (time == start)
        run(mc, p -> {
          put(p, "path", Bloodline.pact(l));
          put(p, "line", l + 1);
          put(p, "xp", 63);
          put(p, "trials", 1);
          put(p, "wins", 7);
          put(p, "tree", 0xF4F);
          put(p, "power", 90);
          Arts.sync(p); Web.sync(p); menu(p);
        });
      if(l==1 && time==start+16 && mc.screen instanceof Grimoire book)book.page=3;
      if(l==1 && time==start+21)shot(mc,"oath_standings");
      if (time == start + 14) shot(mc, "menu_" + Bloodline.LINES[l].id());
    }
    int c = 30 + Bloodline.LINES.length * 24;
    for (int clan = 1; clan <= 3; clan++) {
      int at = c + (clan - 1) * 20, k = clan;
      if (time == at) {
        mc.setScreen(null);
        CodexScreen.open(k);
      }
      if (time == at + 4 && mc.screen instanceof CodexScreen s) {
        s.chapter = 2;
        s.entry = 1;
      }
      if (time == at + 10) shot(mc, "codex" + k);
    }
    int w = c + 70;
    if (time == w) {
      mc.setScreen(null);
      run(mc, p -> {
        put(p, "path", 1);
        put(p, "line", 3);
        Web.gainXp(p, 30000);
        for (int n = 1; n < 40; n++) Web.take(p, n);
        // Learn a few arts in the web so both seal states show.
        for (int k = 0; k < 24; k += 3) Web.grant(p, Web.SLOT_NODE[k]);
        for (var t : Web.TALENT_OF.keySet()) if (Web.TALENT_OF.get(t) < 12) Web.grant(p, t);
        Arts.equip(p, 0, Arts.index("blood_rapier"));
        Arts.equip(p, 1, Arts.index("hemorrhage_lance"));
        Arts.sync(p);
      });
    }
    if(time==w+2)CodexScreen.open(0);
    if(time==w+7)shot(mc,"atlas");
    if (time == w + 10) mc.setScreen(new WebScreen());
    if (time == w + 20) shot(mc, "web");
    if (time == w + 19) System.out.println("NOCTIS FPS web " + mc.getFps());
    if (time == w + 24) mc.setScreen(new ArtScreen(1));
    if (time == w + 34) shot(mc, "arts");
    if(time==w+38){var map=new WebScreen();mc.setScreen(map);map.fitMap();}
    if(time==w+46)shot(mc,"overview");
    if(time==w+45)System.out.println("NOCTIS FPS overview " + mc.getFps());
    if(time==w+50 && mc.screen instanceof WebScreen map)map.zoom=.65;
    if(time==w+56)shot(mc,"midzoom");
    if(time==w+60 && mc.screen instanceof WebScreen map)map.zoom=2.2;
    if(time==w+66)shot(mc,"closeup");
    // Just Enough Items, when present: the Noctis categories and the item list beside the inventory.
    String[] jei = {"hemomancy", "cauldron", "bench", "rites", "press"};
    for (int k = 0; k < jei.length; k++) {
      int at = w + 72 + k * 12, idx = k;
      if (time == at) {
        mc.setScreen(null);
        try { Class.forName("br.noctis.NoctisJei").getMethod("show", String.class).invoke(null, jei[idx]); } catch (ReflectiveOperationException ex) { System.out.println("NOCTIS NO JEI " + ex); }
      }
      if (time == at + 8) shot(mc, "jei_" + jei[idx]);
    }
    if (time == w + 132) mc.setScreen(new net.minecraft.client.gui.screens.inventory.InventoryScreen(mc.player));
    if (time == w + 140) shot(mc, "jei_inventory");
    if(time==w+146)mc.stop();
  }
}
