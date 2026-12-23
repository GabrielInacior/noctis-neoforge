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
    if (mode.equals("nemesisplay")) {
      NemesisPlay.tick(mc, time);
      return;
    }
    if (mode.equals("clientperf")) {
      PerfShowcase.tick(mc, time);
      return;
    }
    if (mode.equals("people")) {
      PeopleShowcase.tick(mc, time);
      return;
    }
    if (mode.equals("looks")) {
      LookShowcase.tick(mc, time);
      return;
    }
    if (mode.equals("nemesis2")) {
      Nemesis2Showcase.tick(mc, time);
      return;
    }
    if (mode.equals("nemlife")) {
      NemesisLifeShowcase.tick(mc, time);
      return;
    }
    if (mode.equals("nemesis")) {
      NemesisShowcase.tick(mc, time);
      return;
    }
    if (mode.equals("raids")) {
      RaidShowcase.tick(mc, time);
      return;
    }
    if (mode.equals("realm")) {
      RealmShowcase.tick(mc, time);
      return;
    }
    if (mode.equals("places")) {
      PlacesShowcase.tick(mc, time);
      return;
    }
    mc.options.hideGui = mode.equals("bosses") || mode.equals("hall");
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
    else if (mode.equals("guide")) guide(mc, time);
    else if (mode.equals("retouch")) RetouchShowcase.tick(mc, time);
    else if (mode.equals("structs")) StructShowcase.tick(mc, time);
    else if (mode.equals("genscan")) GenScan.tick(mc, time);
    else if (mode.equals("castlewalk")) CastleWalk.tick(mc, time);
    else if (mode.equals("ground")) GroundShots.tick(mc, time);
    else if (mode.equals("stalls")) StallShots.tick(mc, time);
    else if (mode.equals("benchwalk")) BenchWalk.tick(mc, time);
    else if (mode.equals("gehena")) gehena(mc, time);
    else if (mode.equals("lstructs")) limiarStructs(mc, time);
    else if (mode.equals("mobs")) MobsShowcase.tick(mc, time);
    else if (mode.equals("fiends")) fiends(mc, time);
    else if (mode.equals("allies")) allies(mc, time);
    else if (mode.equals("bossprops")) bossprops(mc, time);
    else if (mode.equals("gear")) gear(mc, time);
    else if (mode.equals("duel")) duel(mc, time);
    else if (mode.equals("towns")) towns(mc, time);
    else if (mode.equals("interiors")) interiors(mc, time);
    else if (mode.equals("chandeliers")) chandeliers(mc, time);
    else if (mode.equals("oathflow")) hall(mc, time);
    else if (mode.equals("webperf")) webperf(mc, time);
    else if (mode.equals("webrpg")) WebShowcase.tick(mc, time);
    else if (mode.equals("might")) MightShowcase.tick(mc, time);
    else if (mode.equals("path")) PathShowcase.tick(mc, time);
    else if (mode.equals("ui3")) Ui3Showcase.tick(mc, time);
    else if (mode.equals("verbs")) VerbsShowcase.tick(mc, time);
    else if (mode.equals("traits")) traits(mc, time);
    else if (mode.equals("sky")) SkyShowcase.sky(mc, time);
    else if (mode.equals("hud")) hud(mc, time);
    else if (mode.equals("forms")) forms(mc, time);
    else if (mode.equals("formcheck")) FormShowcase.tick(mc, time);
    else if (mode.equals("spells")) SpellShowcase.tick(mc, time);
    else if (mode.equals("soundcheck")) SoundShowcase.tick(mc, time);
    else if (mode.equals("dialogue")) DialogueShowcase.tick(mc, time);
    else if (mode.equals("story")) StoryShowcase.tick(mc, time);
    else if (mode.equals("prologue")) PrologueShowcase.tick(mc, time);
    else if (mode.equals("elders")) ElderShowcase.tick(mc, time);
    else if (mode.equals("compact")) CompactShowcase.tick(mc, time);
    else if (mode.equals("seats")) SeatsShowcase.tick(mc, time);
    else if (mode.equals("realms")) RealmsShowcase.tick(mc, time);
    else if (mode.equals("caves")) CaveShowcase.tick(mc, time);
    else if (mode.equals("woods")) WoodsShowcase.tick(mc, time);
    else if (mode.equals("night")) NightShowcase.tick(mc, time);
    else if (mode.equals("verdict")) VerdictShowcase.tick(mc, time);
    else if (mode.equals("vault")) VaultShowcase.tick(mc, time);
    else if (mode.equals("hall")) HallShowcase.tick(mc, time);
    else if (mode.equals("lodges")) LodgeShowcase.tick(mc, time);
    else if (mode.equals("lairs")) LairShowcase.tick(mc, time);
    else if (mode.equals("mole")) CompactShowcase.mole(mc, time);
    else if (mode.equals("succession")) CompactShowcase.succession(mc, time);
    else if (mode.equals("lessons")) LessonsShowcase.tick(mc, time);
    else if (mode.equals("trade")) TradeShowcase.tick(mc, time);
    else if (mode.equals("artfx")) artfx(mc, time);
    else if (mode.equals("artdefs")) artdefs(mc, time);
    else if (mode.equals("artcommon")) artcommon(mc, time);
    else if (mode.equals("craft")) PolishShowcase.craft(mc, time);
    else if (mode.equals("plaingear")) GearShowcase.tick(mc, time);
    else if (mode.equals("plaingear2")) GearShowcase.tick2(mc, time);
    else if (mode.equals("plaingear3")) GearShowcase.tick3(mc, time);
    else if (mode.equals("armourart") || mode.equals("armourartquick")) ArmourArtShowcase.tick(mc, time, mode.equals("armourartquick"));
    else if (mode.equals("woods")) WoodShowcase.tick(mc, time);
    else if (mode.equals("tex")) TexShowcase.tick(mc, time);
    else if (mode.equals("tex5")) Tex5Showcase.tick(mc, time);
    else if (mode.equals("atlas")) AtlasShowcase.tick(mc, time);
    else if (mode.equals("atlasmap")) AtlasShowcase.map(mc, time);
    else if (mode.equals("atlasminis")) AtlasShowcase.minis(mc, time);
    else if (mode.equals("atlasminibench")) AtlasShowcase.miniBench(mc, time);
    else if (mode.equals("atlaspolish")) AtlasPolishShowcase.tick(mc, time);
    else if (mode.equals("atlasbench")) AtlasShowcase.bench(mc, time);
    else if (mode.equals("atlasworld")) AtlasShowcase.world(mc, time);
    else if (mode.equals("atlasoptions")) AtlasShowcase.options(mc, time);
    else if (mode.equals("atlascompass")) AtlasShowcase.styles(mc, time);
    else if (mode.equals("map3d")) Map3dShowcase.tick(mc, time);
    else if (mode.equals("map3drealms")) Map3dShowcase.realms(mc, time);
    else if (mode.equals("map3dfar")) Map3dShowcase.far(mc, time);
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
      var wheel=new net.neoforged.neoforge.client.event.InputEvent.MouseScrollingEvent(0,-1,new org.joml.Vector2i(0,-1),false,false,false,0,0);
      QuickCast.scroll(wheel);
      if(!wheel.isCanceled()||QuickCast.selected!=1)throw new IllegalStateException("Art scroll");
      QuickCast.toggle();
      var items=new net.neoforged.neoforge.client.event.InputEvent.MouseScrollingEvent(0,-1,new org.joml.Vector2i(0,-1),false,false,false,0,0);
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

  /** Places one settlement, then stands inside its furnished rooms: one shot per kind of furniture, 4 blocks back, eye height. */
  static void interiors(Minecraft mc, int time) {
    mc.options.hideGui = true;
    String town = System.getenv().getOrDefault("NOCTIS_STRUCTS", "vesper_town").split(",")[0];
    String[] kinds = System.getenv().getOrDefault("NOCTIS_FURNITURE", "dining_table,bookcase,canopy_bed,desk,wardrobe,armchair,candelabra,tea_table").split(",");
    int px = 0, pz = 1600;
    if (time == 20)
      run(mc, p -> {
        var srv = p.level().getServer();
        var l = srv.getLevel(net.minecraft.world.level.Level.OVERWORLD);
        p.setGameMode(GameType.SPECTATOR);
        l.getChunk(px >> 4, pz >> 4);
        int gy = l.getHeight(net.minecraft.world.level.levelgen.Heightmap.Types.WORLD_SURFACE, px, pz);
        var src = srv.createCommandSourceStack().withLevel(l).withPosition(new net.minecraft.world.phys.Vec3(px, gy, pz)).withSuppressedOutput();
        for (int dx = -8; dx <= 8; dx++) for (int dz = -8; dz <= 8; dz++) l.setChunkForced((px >> 4) + dx, (pz >> 4) + dz, true);
        srv.getCommands().performPrefixedCommand(src, "gamerule advance_time false");
        srv.getCommands().performPrefixedCommand(src, "time set 6000");
        srv.getCommands().performPrefixedCommand(src, "place structure noctis:" + town + " " + px + " " + gy + " " + pz);
        System.out.println("NOCTIS INTERIORS PLACED " + town + " at " + px + " " + gy + " " + pz);
      });
    for (int k = 0; k < kinds.length; k++) {
      int start = 140 + k * 70, kk = k;
      if (time == start)
        run(mc, p -> {
          var l = (net.minecraft.server.level.ServerLevel) p.level();
          int gy = l.getHeight(net.minecraft.world.level.levelgen.Heightmap.Types.WORLD_SURFACE, px, pz);
          String want = kinds[kk];
          java.util.List<BlockPos> hits = new java.util.ArrayList<>();
          for (int x = px - 70; x <= px + 70 && hits.size() < 60; x++)
            for (int z = pz - 70; z <= pz + 70; z++)
              for (int y = gy - 3; y <= gy + 12; y++) {
                var q = new BlockPos(x, y, z);
                var st = l.getBlockState(q);
                if (net.minecraft.core.registries.BuiltInRegistries.BLOCK.getKey(st.getBlock()).getPath().endsWith(want)) hits.add(q);
              }
          System.out.println("NOCTIS INTERIOR " + want + " hits=" + hits.size());
          // Pick the hit with the most free air to stand in: a floor under us, 2 air above, and the furniture 3 to 5 blocks away.
          BlockPos best = null; float yaw = 0;
          int[][] dirs = {{0, 1}, {0, -1}, {1, 0}, {-1, 0}};
          float[] yaws = {0f, 180f, -90f, 90f};
          search:
          for (var h : hits)
            for (int d = 0; d < 4; d++)
              for (int dist = Integer.parseInt(System.getenv().getOrDefault("NOCTIS_DIST", "4")); dist >= 3; dist--) {
                var me = h.offset(-dirs[d][0] * dist, 0, -dirs[d][1] * dist);
                if ((System.getenv("NOCTIS_OUTDOOR") == null || l.canSeeSky(me.above(2))) && l.getBlockState(me.below()).isSolid() && l.getBlockState(me).isAir() && l.getBlockState(me.above()).isAir() && l.getBlockState(me.above(2)).isAir()
                    && l.clip(new net.minecraft.world.level.ClipContext(net.minecraft.world.phys.Vec3.atCenterOf(me.above()), net.minecraft.world.phys.Vec3.atCenterOf(h.above()), net.minecraft.world.level.ClipContext.Block.COLLIDER, net.minecraft.world.level.ClipContext.Fluid.NONE, p)).getType() == net.minecraft.world.phys.HitResult.Type.MISS) {
                  best = me; yaw = yaws[d]; break search;
                }
              }
          if (best == null) { System.out.println("NOCTIS INTERIOR NONE " + want); return; }
          p.teleportTo(l, best.getX() + .5, best.getY() + 1.0, best.getZ() + .5, java.util.Set.of(), yaw, Float.parseFloat(System.getenv().getOrDefault("NOCTIS_PITCH", "8")), true);
        });
      if (time == start + 40) shot(mc, "interior_" + town + "_" + kinds[k]);
    }
    if (time == 140 + kinds.length * 70 + 20) mc.stop();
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
    if (time == 95) run(mc, p -> { p.setGameMode(GameType.SPECTATOR); p.teleportTo((net.minecraft.server.level.ServerLevel) p.level(), .5, Hall.FLOOR + 48, 61.5, java.util.Set.of(), 180, 28, true); });
    if (time == 135) shot(mc, "hall_aerial" + pact);
    if (time == 140) run(mc, p -> p.teleportTo((net.minecraft.server.level.ServerLevel) p.level(), .5, Hall.FLOOR + 6, 14.5, java.util.Set.of(), 180, -2, true));
    if (time == 170) shot(mc, "hall_altars" + pact);
    if (time == 175) run(mc, p -> p.teleportTo((net.minecraft.server.level.ServerLevel) p.level(), -3.5, Hall.FLOOR + 3, 1.5, java.util.Set.of(), -90, -2, true));
    if (time == 205) shot(mc, "hall_nave" + pact);
    if (time == 210) run(mc, p -> p.teleportTo((net.minecraft.server.level.ServerLevel) p.level(), .5, Hall.FLOOR + 4, -16.5, java.util.Set.of(), 180, -22, true));
    if (time == 240) shot(mc, "hall_mural" + pact);
    if (time == 245) run(mc, p -> { p.setGameMode(GameType.SURVIVAL); p.teleportTo((net.minecraft.server.level.ServerLevel) p.level(), .5, Hall.FLOOR + 1, 4.5, java.util.Set.of(), 180, 0, true); });
    if (time == 255) mc.setScreen(new HallScreen((pact - 1) * 4 + 1, null));
    if (time == 270) shot(mc, "hall_preview" + pact);
    if (time == 275) mc.setScreen(null);
    if (time == 280) run(mc, p -> Bloodline.swear(p, (pact - 1) * 4 + 1));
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
  /** The ten boss-signature props, five per shot, at rest after their entrance animation. */
  static void bossprops(Minecraft mc, int time) {
    mc.options.hideGui = true;
    var shapes = Fx.Shape.values();
    java.util.List<Fx.Shape> sig = new java.util.ArrayList<>();
    for (var sh : shapes) if (sh.signature()) sig.add(sh);
    if (time == 20)
      run(mc, p -> {
        var src = p.level().getServer().createCommandSourceStack();
        p.level().getServer().getCommands().performPrefixedCommand(src, "gamerule advance_time false");
        p.level().getServer().getCommands().performPrefixedCommand(src, "time set 13000");
        p.level().getServer().getCommands().performPrefixedCommand(src, "difficulty peaceful");
        p.setGameMode(GameType.SPECTATOR);
      });
    for (int half = 0; half < 2; half++) {
      int start = 40 + half * 120, h = half;
      if (time == start)
        run(mc, p -> {
          var l = (net.minecraft.server.level.ServerLevel) p.level();
          l.getEntitiesOfClass(Fx.Prop.class, p.getBoundingBox().inflate(300)).forEach(f -> f.discard());
          for (int k = 0; k < 5; k++) {
            var sh = sig.get(h * 5 + k);
            Fx.spawn(l, new net.minecraft.world.phys.Vec3(h * 100 + (k - 2) * 4.2, -60, 0), sh, "violet", 600, 1f, 180);
          }
          p.teleportTo(l, h * 100 + .5, -60, 9.5, java.util.Set.of(), 180, 8, true);
        });
      if (time == start + 45) shot(mc, "bossprops_" + (half + 1));
    }
    if (time == 40 + 2 * 120 + 10) mc.stop();
  }


  /** Casts real bloodline arts (NOCTIS_LINES=0,1,.. ; NOCTIS_MASTERY ignored) in the flat world and photographs the props, one shot per art. */
  static void artfx(Minecraft mc, int time) {
    mc.options.hideGui = true;
    String only = System.getenv("NOCTIS_LINES");
    java.util.List<String> ids = new java.util.ArrayList<>();
    java.util.List<Integer> lines = new java.util.ArrayList<>();
    for (var sp : Spellcraft.ALL) {
      if (sp.shape() == Spellcraft.Shape.FORM) continue;
      if (only != null && !java.util.Arrays.asList(only.split(",")).contains(Integer.toString(sp.line()))) continue;
      ids.add(sp.id());
      lines.add(sp.line());
    }
    if (time == 20)
      run(mc, p -> {
        var src = p.level().getServer().createCommandSourceStack();
        var cmd = p.level().getServer().getCommands();
        cmd.performPrefixedCommand(src, "gamerule advance_time false");
        cmd.performPrefixedCommand(src, "time set 14000");
        cmd.performPrefixedCommand(src, "effect give @s minecraft:night_vision 1000 0 true");
        cmd.performPrefixedCommand(src, "difficulty peaceful");
        p.setGameMode(GameType.CREATIVE);
      });
    if (time == 30) mc.options.setCameraType(net.minecraft.client.CameraType.THIRD_PERSON_BACK);
    for (int i = 0; i < ids.size(); i++) {
      int base = 50 + i * 40, k = i;
      if (time == base)
        run(mc, p -> {
          var l = (net.minecraft.server.level.ServerLevel) p.level();
          l.getEntitiesOfClass(Fx.Prop.class, p.getBoundingBox().inflate(80)).forEach(f -> f.discard());
          l.getEntitiesOfClass(net.minecraft.world.entity.monster.zombie.Zombie.class, p.getBoundingBox().inflate(80)).forEach(f -> f.discard());
          l.getEntitiesOfClass(net.minecraft.world.entity.Mob.class, p.getBoundingBox().inflate(80)).forEach(f -> f.discard());
          l.getEntitiesOfClass(net.minecraft.world.entity.decoration.ArmorStand.class, p.getBoundingBox().inflate(80)).forEach(f -> f.discard());
          ArtFx.clear();
          Spellcraft.zones.clear();
          Spellcraft.traps.clear();
          Spellcraft.waves.clear();
          int line = lines.get(k);
          put(p, "path", Bloodline.pact(line));
          put(p, "line", line);
          p.teleportTo(l, .5, -60, .5, java.util.Set.of(), 0, 6, true);
          for (int z = 0; z < 3; z++) {
            var zb = net.minecraft.world.entity.EntityType.ZOMBIE.create(l, net.minecraft.world.entity.EntitySpawnReason.TRIGGERED);
            if (zb == null) continue;
            zb.setNoAi(true);
            zb.setPersistenceRequired();
            zb.snapTo((z - 1) * 2.5 + .5, -60, 3.5, 180, 0);
            l.addFreshEntity(zb);
          }
          Spellcraft.cast(p, Spellcraft.of(ids.get(k)), Spellcraft.mod(p, Spellcraft.of(ids.get(k))));
        });
      // the camera hangs behind the caster, whose body would hide what stands in front: look from 35 degrees off
      if (time == base + 2) run(mc, p -> p.teleportTo((net.minecraft.server.level.ServerLevel) p.level(), p.getX(), p.getY(), p.getZ(), java.util.Set.of(), 35, 8, true));
      if (time == base + 4)
        run(mc, p -> {
          var sb = new StringBuilder("NOCTIS PROPS " + ids.get(k) + ":");
          for (var f : p.level().getEntitiesOfClass(Fx.Prop.class, p.getBoundingBox().inflate(80)))
            sb.append(String.format(" %s@%.1f,%.1f,%.1f t%d/%d", f.art() == null ? "?" : f.art().id, f.getX() - p.getX(), f.getY() - p.getY(), f.getZ() - p.getZ(), f.tickCount, f.getEntityData().get(Fx.Prop.LIFE)));
          System.out.println(sb);
        });
      if (time == base + 4) shot(mc, "artfx_" + lines.get(i) + "_" + ids.get(i) + "_a");
      if (time == base + 13) shot(mc, "artfx_" + lines.get(i) + "_" + ids.get(i) + "_b");
    }
    if (time == 50 + ids.size() * 40 + 20) mc.stop();
  }



  /**
   * The common arts, the innate powers and the transformations of the pacts (NOCTIS_PACTS=1,2,3; all when unset): each is cast
   * by a player of its pact in front of three zombies and photographed twice (+4 and +13 ticks). Forms are shown arriving
   * ("in") and leaving ("out"). Shots are showcase_artcommon_<pact>_<kind>_<id>_<a|b>.png.
   */
  static void artcommon(Minecraft mc, int time) {
    mc.options.hideGui = true;
    String only = System.getenv("NOCTIS_PACTS");
    java.util.List<String[]> scenes = new java.util.ArrayList<>();   // pact, kind (art|power|in|out), id or slot
    for (int pact = 1; pact <= 3; pact++) {
      if (only != null && !java.util.Arrays.asList(only.split(",")).contains(Integer.toString(pact))) continue;
      for (var a : Arts.ALL) {
        if (a.pact() != pact || a.line() >= 0) continue;
        if (Forms.isInnate(a)) {
          scenes.add(new String[] {"" + pact, "in", a.id()});
          scenes.add(new String[] {"" + pact, "out", a.id()});
        } else if (a.kind() == Arts.Kind.FORM) {
          scenes.add(new String[] {"" + pact, "art", a.id()});
          scenes.add(new String[] {"" + pact, "out", a.id()});
        } else scenes.add(new String[] {"" + pact, "art", a.id()});
      }
      for (int i = 0; i < 5; i++) scenes.add(new String[] {"" + pact, "power", "" + i});
    }
    if (time == 20)
      run(mc, p -> {
        var src = p.level().getServer().createCommandSourceStack();
        var cmd = p.level().getServer().getCommands();
        cmd.performPrefixedCommand(src, "gamerule advance_time false");
        cmd.performPrefixedCommand(src, "time set 14000");
        cmd.performPrefixedCommand(src, "effect give @s minecraft:night_vision 1000 0 true");
        cmd.performPrefixedCommand(src, "difficulty easy");
        p.setGameMode(GameType.CREATIVE);
      });
    if (time == 30) mc.options.setCameraType(net.minecraft.client.CameraType.THIRD_PERSON_BACK);
    for (int i = 0; i < scenes.size(); i++) {
      int base = 50 + i * 40, k = i;
      var sc = scenes.get(i);
      String name = "artcommon_" + sc[0] + "_" + sc[1] + "_" + sc[2];
      if (time == base)
        run(mc, p -> {
          var l = (net.minecraft.server.level.ServerLevel) p.level();
          l.getEntitiesOfClass(Fx.Prop.class, p.getBoundingBox().inflate(80)).forEach(f -> f.discard());
          l.getEntitiesOfClass(net.minecraft.world.entity.monster.zombie.Zombie.class, p.getBoundingBox().inflate(80)).forEach(f -> f.discard());
          l.getEntitiesOfClass(Minions.Minion.class, p.getBoundingBox().inflate(80)).forEach(f -> f.discard());
          l.getEntitiesOfClass(net.minecraft.world.entity.decoration.ArmorStand.class, p.getBoundingBox().inflate(80)).forEach(f -> f.discard());
          ArtFx.clear();
          Spellcraft.zones.clear();
          Spellcraft.traps.clear();
          Spellcraft.waves.clear();
          int pact = Integer.parseInt(sc[0]);
          put(p, "path", pact);
          put(p, "line", Bloodline.linesOf(pact)[0] + 1);
          put(p, "tree", 0xFFFFF);
          put(p, "power", 200);
          for (var key : new String[] {"batform", "mist", "ancient", "primal", "wolfform", "rain", "drain", "maul", "leap", "moonwell", "lock", "cast0", "cast1", "cast2", "cast3", "cast4"}) Noctis.data(p).remove(key);
          p.teleportTo(l, .5, -60, .5, java.util.Set.of(), 0, 6, true);
          for (int z = 0; z < 3; z++) {
            var zb = net.minecraft.world.entity.EntityType.ZOMBIE.create(l, net.minecraft.world.entity.EntitySpawnReason.TRIGGERED);
            if (zb == null) continue;
            zb.setNoAi(true);
            zb.setPersistenceRequired();
            zb.snapTo((z - 1) * 2.5 + .5, -60, 3.5, 180, 0);
            l.addFreshEntity(zb);
          }
          switch (sc[1]) {
            case "art" -> Arts.cast(p, Arts.ALL.get(Arts.index(sc[2])));
            case "in" -> PactFx.form(p, sc[2], true);
            case "out" -> PactFx.form(p, sc[2], false);
            default -> Powers.cast(p, Integer.parseInt(sc[2]));
          }
        });
      if (time == base + 2) run(mc, p -> p.teleportTo((net.minecraft.server.level.ServerLevel) p.level(), p.getX(), p.getY(), p.getZ(), java.util.Set.of(), 35, 8, true));
      if (time == base + 4)
        run(mc, p -> {
          var sb = new StringBuilder("NOCTIS PROPS " + name + ":");
          for (var f : p.level().getEntitiesOfClass(Fx.Prop.class, p.getBoundingBox().inflate(80)))
            sb.append(String.format(" %s@%.1f,%.1f,%.1f t%d/%d", f.art() == null ? "?" : f.art().id, f.getX() - p.getX(), f.getY() - p.getY(), f.getZ() - p.getZ(), f.tickCount, f.getEntityData().get(Fx.Prop.LIFE)));
          System.out.println(sb);
        });
      if (time == base + 4) shot(mc, name + "_a");
      if (time == base + 13) shot(mc, name + "_b");
    }
    if (time == 50 + scenes.size() * 40 + 20) mc.stop();
  }

  /** Every prop of ArtFx.DEFS standing still in rows of eight (size 1, as authored times its Def scale), one shot per row. */
  static void artdefs(Minecraft mc, int time) {
    mc.options.hideGui = true;
    int per = 8, rows = (ArtFx.LIST.size() + per - 1) / per;
    if (time == 20)
      run(mc, p -> {
        var src = p.level().getServer().createCommandSourceStack();
        var cmd = p.level().getServer().getCommands();
        cmd.performPrefixedCommand(src, "gamerule advance_time false");
        cmd.performPrefixedCommand(src, "time set 14000");
        p.setGameMode(GameType.SPECTATOR);
      });
    if (time == 30)
      run(mc, p -> {
        var l = (net.minecraft.server.level.ServerLevel) p.level();
        l.getEntitiesOfClass(Fx.Prop.class, p.getBoundingBox().inflate(300)).forEach(f -> f.discard());
        for (int i = 0; i < ArtFx.LIST.size(); i++) {
          var d = ArtFx.LIST.get(i);
          boolean side = d.anim == ArtFx.Anim.FLY || d.anim == ArtFx.Anim.THRUST;
          int life = d.anim == ArtFx.Anim.EXPAND ? 400 : 3000;
          Fx.spawnArt(l, d, new net.minecraft.world.phys.Vec3((i % per) * 4.5 + .5, -60, 20 + (i / per) * 9.0), 1f, life, side ? -90 : 180, 0f, 0f, 0f);
        }
      });
    for (int r = 0; r < rows; r++) {
      int base = 60 + r * 25, row = r;
      if (time == base)
        run(mc, p -> p.teleportTo((net.minecraft.server.level.ServerLevel) p.level(), 16, -57, 20 + row * 9.0 - 11, java.util.Set.of(), 0, 6, true));
      if (time == base + 12) shot(mc, "artdefs_" + String.format("%02d", row));
    }
    if (time == 60 + rows * 25 + 10) mc.stop();
  }

  /** Every summoned ally, then every boss-attack prop in each palette, photographed in the flat world. */
  static void allies(Minecraft mc, int time) {
    mc.options.hideGui = true;
    int n = Minions.KINDS.length, shapes = Fx.Shape.values().length;
    if (time == 20)
      run(mc, p -> {
        var src = p.level().getServer().createCommandSourceStack();
        p.level().getServer().getCommands().performPrefixedCommand(src, "gamerule advance_time false");
        p.level().getServer().getCommands().performPrefixedCommand(src, "time set 13500");
        p.level().getServer().getCommands().performPrefixedCommand(src, "difficulty peaceful");
        p.setGameMode(GameType.SPECTATOR);
      });
    for (int k = 0; k < n; k++) {
      int start = 40 + k * 50, kind = k;
      if (time == start)
        run(mc, p -> {
          var l = p.level();
          l.getEntitiesOfClass(Minions.Minion.class, p.getBoundingBox().inflate(300)).forEach(f -> f.discard());
          var m = Minions.HOLDERS.get(kind).get().create(l, net.minecraft.world.entity.EntitySpawnReason.TRIGGERED);
          float face = 150;
          m.snapTo(kind * 30 + .5, -60, .5, face, 0);
          m.owner = p.getUUID();
          m.until = l.getGameTime() + 100000;
          m.setNoAi(true);
          m.yBodyRot = face;
          m.yHeadRot = face;
          l.addFreshEntity(m);
          // The flyers hover higher: frame them from the ground, a little further back.
          boolean air = Minions.KINDS[kind].flying();
          var srv = l.getServer();
          srv.getCommands().performPrefixedCommand(srv.createCommandSourceStack(), "time set 6000");
          // Aim at the middle of the body: the pitch is the angle from the eye down to that point.
          double h = Minions.KINDS[kind].h() * Minions.KINDS[kind].scale(), dist = air ? 6.5 : 3.2 + Math.max(h, 1.0) * 1.7;
          double eye = -60 + 1.62, mid = -60 + (air ? 1.8 : h * .5);
          float pitch = (float) Math.toDegrees(Math.atan2(eye - mid, dist));
          p.teleportTo(l, kind * 30 + 0.5, -60, dist, java.util.Set.of(), 180, pitch, true); // feet on the ground; the eye is 1.62 above
        });
      if (time == start + 22) shot(mc, "ally_" + Minions.KINDS[kind].id());
    }
    int base = 40 + n * 50 + 20;
    for (int a = 0; a < Fx.PALETTES.length; a++) {
      int start = base + a * 70, pal = a;
      if (time == start)
        run(mc, p -> {
          var l = p.level();
          l.getEntitiesOfClass(Minions.Minion.class, p.getBoundingBox().inflate(300)).forEach(f -> f.discard());
          for (int k = 0; k < shapes; k++) Fx.spawn((net.minecraft.server.level.ServerLevel) l, new net.minecraft.world.phys.Vec3(pal * 60 + (k - 3) * 3.2, -60, 0), Fx.Shape.values()[k], Fx.PALETTES[pal], 500, k == 4 ? 2.5f : k == 3 ? 1.6f : 1.2f);
          p.teleportTo(l, pal * 60 + 0.5, -57.2, 9.5, java.util.Set.of(), 180, 14, true);
        });
      if (time == start + 14) shot(mc, "props_" + Fx.PALETTES[pal]);
    }
    if (time == base + Fx.PALETTES.length * 70 + 10) mc.stop();
  }

  static void fiends(Minecraft mc, int time) {
    mc.options.hideGui = true;
    // NOCTIS_FIENDS=mirror_double,ferryman limits the scene to those kinds (their real index is kept in the file names)
    String only = System.getenv("NOCTIS_FIENDS");
    java.util.List<Integer> picked = new java.util.ArrayList<>();
    for (int i = 0; i < Fiends.KINDS.length; i++) if (only == null || java.util.Arrays.asList(only.split(",")).contains(Fiends.KINDS[i].id())) picked.add(i);
    int n = picked.size();
    if (time == 20)
      run(mc, p -> {
        var src = p.level().getServer().createCommandSourceStack();
        p.level().getServer().getCommands().performPrefixedCommand(src, "gamerule advance_time false");
        p.level().getServer().getCommands().performPrefixedCommand(src, "time set " + System.getenv().getOrDefault("NOCTIS_TIME", "13500"));
        p.level().getServer().getCommands().performPrefixedCommand(src, "difficulty normal");
        p.setGameMode(GameType.SPECTATOR);
      });
    for (int k = 0; k < n; k++) {
      int start = 40 + k * 60, kind = picked.get(k);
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
      if (time == start + 26) shot(mc, "fiend_" + (only == null ? String.valueOf(kind) : Fiends.KINDS[kind].id()) + "_idle");
      if (time == start + 30)
        run(mc, p -> p.level().getEntitiesOfClass(Fiends.Fiend.class, p.getBoundingBox().inflate(300)).forEach(f -> f.swing(net.minecraft.world.InteractionHand.MAIN_HAND)));
      if (time == start + 34) shot(mc, "fiend_" + (only == null ? String.valueOf(kind) : Fiends.KINDS[kind].id()) + "_strike");
    }
    if (System.getenv("NOCTIS_LINEUP") != null) {
      // A scale lineup: vanilla zombie, villager and enderman beside the Limiar spirits, all asleep, in a row facing the lens.
      int t0 = 40 + n * 60 + 10;
      if (time == t0)
        run(mc, p -> {
          var l = p.level();
          l.getEntitiesOfClass(Fiends.Fiend.class, p.getBoundingBox().inflate(300)).forEach(f -> f.discard());
          String[] order = System.getenv("NOCTIS_LINEUP").split(",");
          double x0 = -(order.length - 1) * 1.7;
          for (int k = 0; k < order.length; k++) {
            net.minecraft.world.entity.Entity e = null;
            double x = x0 + k * 3.4;
            switch (order[k]) {
              case "iron_golem" -> e = net.minecraft.world.entity.EntityType.IRON_GOLEM.create(l, net.minecraft.world.entity.EntitySpawnReason.TRIGGERED);
              case "spider" -> e = net.minecraft.world.entity.EntityType.SPIDER.create(l, net.minecraft.world.entity.EntitySpawnReason.TRIGGERED);
              case "zombie" -> e = net.minecraft.world.entity.EntityType.ZOMBIE.create(l, net.minecraft.world.entity.EntitySpawnReason.TRIGGERED);
              case "villager" -> e = net.minecraft.world.entity.EntityType.VILLAGER.create(l, net.minecraft.world.entity.EntitySpawnReason.TRIGGERED);
              case "enderman" -> e = net.minecraft.world.entity.EntityType.ENDERMAN.create(l, net.minecraft.world.entity.EntitySpawnReason.TRIGGERED);
              default -> {
                for (int q = 0; q < Fiends.KINDS.length; q++)
                  if (Fiends.KINDS[q].id().equals(order[k])) e = Fiends.HOLDERS.get(q).get().create(l, net.minecraft.world.entity.EntitySpawnReason.TRIGGERED);
              }
            }
            if (e == null) continue;
            e.snapTo(x, order[k].equals("lantern_moth") ? -59.0 : -60, 0, 0, 0);
            if (e instanceof net.minecraft.world.entity.Mob m) { m.setNoAi(true); m.setSilent(true); }
            if (order[k].equals("lantern_moth")) e.setNoGravity(true);
            e.setYRot(0);
            if (e instanceof net.minecraft.world.entity.LivingEntity le) { le.yBodyRot = 0; le.yHeadRot = 0; }
            l.addFreshEntity(e);
          }
          p.teleportTo(l, 0.5, -58.2, order.length * 1.7 / 1.05 + 4.5, java.util.Set.of(), 180, 3, true);
        });
      if (time == t0 + 40) shot(mc, "fiend_lineup_" + System.getenv().getOrDefault("NOCTIS_LINEUP_TAG", "a"));
      if (time == t0 + 50) mc.stop();
      return;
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
  /** The Limiar's own structures, found by the real generator (nothing is placed by hand): an aerial three-quarter view and a walker's view of each.
   *  NOCTIS_LSTRUCTS=a,b limits the tour. Output: showcase_lstruct_<id>.png and showcase_lstruct_<id>_ground.png. */
  static final int[][] LBOX = new int[16][6];

  static void limiarStructs(Minecraft mc, int time) {
    mc.options.hideGui = true;
    String only = System.getenv("NOCTIS_LSTRUCTS");
    final String[] IDS = {"ferry_landing", "mirror_shrine", "wraith_ruin", "sovereign_dais", "vigil_chapel", "moon_circle"};
    java.util.List<Integer> tour = new java.util.ArrayList<>();
    for (int i = 0; i < IDS.length; i++) if (only == null || java.util.Arrays.asList(only.split(",")).contains(IDS[i])) tour.add(i);
    final int SPAN = 520;
    for (int slot = 0; slot < tour.size(); slot++) {
      final int i = tour.get(slot);
      int start = 20 + slot * SPAN;
      final int[] box = LBOX[i];
      if (time == start)
        run(mc, p -> {
          var srv = p.level().getServer();
          var l = srv.getLevel(Noctis.REALM);
          p.setGameMode(GameType.SPECTATOR);
          put(p, "path", 1);
          put(p, "line", 1);
          var reg = l.registryAccess().lookupOrThrow(Registries.STRUCTURE);
          var holder = reg.get(ResourceKey.create(Registries.STRUCTURE, Identifier.fromNamespaceAndPath("noctis", IDS[i])));
          if (holder.isEmpty()) { System.out.println("NOCTIS LSTRUCT NO STRUCTURE " + IDS[i]); return; }
          var found = l.getChunkSource().getGenerator().findNearestMapStructure(l, net.minecraft.core.HolderSet.direct(holder.get()), new BlockPos(i * 700, 80, 0), 120, false);
          if (found == null) { System.out.println("NOCTIS LSTRUCT NOT FOUND " + IDS[i]); return; }
          var at = found.getFirst();
          var chunk = l.getChunk(at.getX() >> 4, at.getZ() >> 4);
          var st = chunk.getStartForStructure(holder.get().value());
          int cx = at.getX(), cz = at.getZ(), sx = 24, sz = 24, top = l.getHeight(net.minecraft.world.level.levelgen.Heightmap.Types.WORLD_SURFACE, at.getX(), at.getZ()) + 6;
          if (st != null && st.isValid()) {
            var bb = st.getBoundingBox();
            cx = bb.getCenter().getX(); cz = bb.getCenter().getZ(); sx = bb.getXSpan(); sz = bb.getZSpan(); top = bb.maxY();
          }
          box[0] = cx; box[1] = cz; box[2] = sx; box[3] = sz; box[4] = top;
          System.out.println("NOCTIS LSTRUCT " + IDS[i] + " at " + cx + " " + cz + " size " + sx + "x" + sz + " top " + top + " (nearest " + at.getX() + " " + at.getZ() + ")");
          int r = Math.min(Math.max(sx, sz) / 2, 18) + 9;
          p.teleportTo(l, cx + r * .75 + .5, top + r * .5 + 2, cz + r * .75 + .5, java.util.Set.of(), 135, 30, true);
        });
      if (time == start + 330) shot(mc, "lstruct_" + IDS[i]);
      if (time == start + 332)
        run(mc, p -> {
          var l = p.level();
          if (box[2] == 0) return;
          // a walker's view: the nearest point on a ring round the structure (14 to 30 blocks out) from which a ray from the eye reaches it unobstructed
          int cx = box[0], cz = box[1];
          int gc = l.getHeight(net.minecraft.world.level.levelgen.Heightmap.Types.WORLD_SURFACE, cx, cz);
          double ty = Math.min(box[4] - 3, gc + 6);
          var target = new net.minecraft.world.phys.Vec3(cx + .5, ty, cz + .5);
          double bestX = cx + 22.5, bestY = box[4], bestZ = cz + 22.5;
          boolean found = false;
          search:
          for (int r = 14; r <= 30; r += 4)
            for (int k = 0; k < 8; k++) {
              double a = Math.toRadians(45 + k * 45);
              int x = cx + (int) Math.round(Math.cos(a) * r), z = cz + (int) Math.round(Math.sin(a) * r);
              l.getChunk(x >> 4, z >> 4);
              int gy = l.getHeight(net.minecraft.world.level.levelgen.Heightmap.Types.MOTION_BLOCKING_NO_LEAVES, x, z);
              var eye = new net.minecraft.world.phys.Vec3(x + .5, gy + 1.7, z + .5);
              var hit = l.clip(new net.minecraft.world.level.ClipContext(eye, target, net.minecraft.world.level.ClipContext.Block.COLLIDER, net.minecraft.world.level.ClipContext.Fluid.NONE, p));
              if (hit.getType() == net.minecraft.world.phys.HitResult.Type.MISS || hit.getLocation().distanceTo(target) < 9) {
                bestX = x + .5; bestY = gy + 1.7; bestZ = z + .5; found = true;
                break search;
              }
            }
          System.out.println("NOCTIS LSTRUCT GROUND " + IDS[i] + (found ? " clear view" : " no clear view, fallback") + " from " + (int) bestX + " " + (int) bestY + " " + (int) bestZ);
          double dx = target.x - bestX, dz = target.z - bestZ, dy = target.y - bestY;
          float yaw = (float) Math.toDegrees(Math.atan2(-dx, dz));
          float pitch = (float) -Math.toDegrees(Math.atan2(dy, Math.hypot(dx, dz)));
          p.teleportTo(l, bestX, bestY, bestZ, java.util.Set.of(), yaw, Math.max(-5f, Math.min(25f, pitch)), true);
        });
      if (time == start + 372) shot(mc, "lstruct_" + IDS[i] + "_ground");
    }
    if (time == 20 + tour.size() * SPAN + 10) mc.stop();
  }

  static void gehena(Minecraft mc, int time) {
    mc.options.hideGui = true;
    if (time == 1 && "caves".equals(System.getProperty("noctis.only"))) {}
    // NOCTIS_BIOMES=a,b limits the tour; every biome gets a long wait because Gehena's chunks are heavy to generate and mesh.
    String only = System.getenv("NOCTIS_BIOMES");
    boolean lim = "limiar".equals(System.getenv("NOCTIS_DIM"));
    final String[] BIOMES = lim ? new String[] {"pale_heath", "shrine_downs", "silverwood", "gloam_marsh", "wraith_moors", "glass_cliffs", "spirit_fen", "mirror_shallows", "gloam_caverns", "silverroot_hollows", "moonshaft_caverns", "mirror_grotto", "mist_halls", "bone_warrens", "moon_pinewood", "fang_thicket", "rootfall", "mist_grove"} : Showcase.BIOMES;
    final java.util.Set<String> CAVES = lim ? java.util.Set.of("gloam_caverns", "silverroot_hollows", "moonshaft_caverns", "mirror_grotto", "mist_halls", "bone_warrens") : Showcase.CAVES;
    java.util.List<Integer> tour = new java.util.ArrayList<>();
    for (int i = 0; i < BIOMES.length; i++) if (only == null || java.util.Arrays.asList(only.split(",")).contains(BIOMES[i])) tour.add(i);
    final int WAIT = 360;
    for (int slot = 0; slot < tour.size(); slot++) {
      int i = tour.get(slot);
      int start = 20 + slot * (WAIT + 40), b = i;
      if (time == start)
        run(mc, p -> {
          var srv = p.level().getServer();
          var l = srv.getLevel(lim ? Noctis.REALM : Gehena.KEY);
          p.setGameMode(GameType.SPECTATOR);
          // A mortal sees Gehena through a dense mist (by design); the captures are taken as a vampire, for whom the air is clear.
          put(p, "path", 1);
          put(p, "line", 1);
          var found = l.findClosestBiome3d(h -> h.unwrapKey().map(k -> k.identifier().getPath().equals(BIOMES[b])).orElse(false), new BlockPos(b * 900, 80, 0), 6400, 32, 64);
          if (found == null) {
            System.out.println("NOCTIS BIOME MISSING " + BIOMES[b]);
            return;
          }
          var at = found.getFirst();
          l.getChunk(at.getX() >> 4, at.getZ() >> 4);
          boolean cave = CAVES.contains(BIOMES[b]);
          // the closest sample can be a lake or a river of this biome: take the nearest dry column of the biome instead
          if (!cave && lim) {
            // forests: the candidate with the most canopy over it (leaf height above the bare ground, nine samples); the others: the first dry column
            boolean forestB = java.util.Set.of("silverwood", "moon_pinewood", "fang_thicket", "rootfall", "mist_grove").contains(BIOMES[b]);
            BlockPos dry = null;
            int bestCover = -1;
            for (int r = 0; r <= 192; r += 16)
              for (int k = 0; k < (r == 0 ? 1 : 12); k++) {
                int x = at.getX() + (int) Math.round(Math.cos(k * Math.PI / 6) * r), z = at.getZ() + (int) Math.round(Math.sin(k * Math.PI / 6) * r);
                l.getChunk(x >> 4, z >> 4);
                int h = l.getHeight(net.minecraft.world.level.levelgen.Heightmap.Types.WORLD_SURFACE, x, z);
                if (h <= 66 || !l.getBiome(new BlockPos(x, h - 1, z)).unwrapKey().map(kk -> kk.identifier().getPath().equals(BIOMES[b])).orElse(false)) continue;
                int cover = 0;
                if (forestB)
                  for (int dx = -16; dx <= 16; dx += 16)
                    for (int dz = -16; dz <= 16; dz += 16) {
                      l.getChunk((x + dx) >> 4, (z + dz) >> 4);
                      if (l.getHeight(net.minecraft.world.level.levelgen.Heightmap.Types.MOTION_BLOCKING, x + dx, z + dz) - l.getHeight(net.minecraft.world.level.levelgen.Heightmap.Types.MOTION_BLOCKING_NO_LEAVES, x + dx, z + dz) >= 6) cover++;
                    }
                if (cover > bestCover) {
                  bestCover = cover;
                  dry = new BlockPos(x, h, z);
                }
                if (!forestB && dry != null) break;
              }
            if (dry != null) at = dry;
          }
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
          } else if (lim && BIOMES[b].equals("glass_cliffs")) {
            // the cliffs are shot from beside their highest nearby column, so that the walls show
            int hx = at.getX(), hz = at.getZ(), hy = y;
            for (int dx = -128; dx <= 128; dx += 32)
              for (int dz = -128; dz <= 128; dz += 32) {
                l.getChunk((at.getX() + dx) >> 4, (at.getZ() + dz) >> 4);
                int h2 = l.getHeight(net.minecraft.world.level.levelgen.Heightmap.Types.MOTION_BLOCKING, at.getX() + dx, at.getZ() + dz);
                if (h2 > hy) { hy = h2; hx = at.getX() + dx; hz = at.getZ() + dz; }
              }
            System.out.println("NOCTIS CLIFF TOP " + hx + " " + hy + " " + hz);
            p.teleportTo(l, hx + 28.5, hy + 16, hz + 28.5, java.util.Set.of(), 135, 22, true);
          } else if (lim && java.util.Set.of("silverwood", "moon_pinewood", "fang_thicket", "rootfall", "mist_grove").contains(BIOMES[b])) {
            // the forests are shot from above the crowns (the giants stand a hundred blocks tall): the highest column round the sample plus eight
            int top = y;
            for (int dx = -24; dx <= 24; dx += 8)
              for (int dz = -24; dz <= 24; dz += 8) {
                l.getChunk((at.getX() + dx) >> 4, (at.getZ() + dz) >> 4);
                top = Math.max(top, l.getHeight(net.minecraft.world.level.levelgen.Heightmap.Types.MOTION_BLOCKING, at.getX() + dx, at.getZ() + dz));
              }
            p.teleportTo(l, at.getX() + .5, top + 22, at.getZ() + .5, java.util.Set.of(), 35, 52, true);
          } else p.teleportTo(l, at.getX() + .5, y + (lim ? (BIOMES[b].equals("mirror_shallows") ? 60 : 22) : 14), at.getZ() + .5, java.util.Set.of(), 35, lim ? (BIOMES[b].equals("mirror_shallows") ? 45 : 30) : 28, true);
        });
      if (time == start + WAIT) shot(mc, (lim ? "limiar_" : "gehena_") + BIOMES[b]);
      // Both realm tours also take a walker's view: eye height on the ground ten blocks from the sample, looking back at it.
      if (!CAVES.contains(BIOMES[b])) {
        if (time == start + WAIT + 2)
          run(mc, p -> {
            var l = p.level();
            String want = BIOMES[b];
            java.util.function.BiPredicate<Integer, Integer> inside = (x, z) -> {
              l.getChunk(x >> 4, z >> 4);
              int h = l.getHeight(net.minecraft.world.level.levelgen.Heightmap.Types.WORLD_SURFACE, x, z);
              return h > 63 && l.getBiome(new BlockPos(x, h - 1, z)).unwrapKey().map(k -> k.identifier().getPath().equals(want)).orElse(false);
            };
            int cx = (int) p.getX(), cz = (int) p.getZ(), bestScore = -1, bx = cx, bz = cz;
            double bestYaw = 135;
            // the walker stands where the most of the surrounding ring (radius 16) is dry land of this biome, and faces the open side
            for (int dx = -32; dx <= 32; dx += 8)
              for (int dz = -32; dz <= 32; dz += 8) {
                int x = cx + dx, z = cz + dz;
                if (!inside.test(x, z)) continue;
                int score = 0, bestDir = 0, run = 0, bestRun = 0;
                for (int d = 0; d < 8; d++) {
                  double a = d * Math.PI / 4;
                  boolean ok = inside.test(x + (int) Math.round(Math.cos(a) * 16), z + (int) Math.round(Math.sin(a) * 16)) && inside.test(x + (int) Math.round(Math.cos(a) * 32), z + (int) Math.round(Math.sin(a) * 32));
                  if (ok) score++;
                  if (ok && ++run > bestRun) { bestRun = run; bestDir = d; } else if (!ok) run = 0;
                }
                if (score > bestScore) {
                  bestScore = score;
                  bx = x;
                  bz = z;
                  // yaw so that the camera looks toward direction bestDir (yaw 0 faces +z; direction angle a is measured from +x)
                  double a = bestDir * Math.PI / 4;
                  bestYaw = Math.toDegrees(Math.atan2(-Math.cos(a), Math.sin(a)));
                }
              }
            // keep the lens out of foliage: slide to the nearest spot where the eye and eight blocks ahead are open air
            double ry = Math.toRadians(bestYaw);
            int fx = bx, fz = bz, fgy = 0;
            search:
            for (int r = 0; r <= 24; r += 2)
              for (int k = 0; k < (r == 0 ? 1 : 8); k++) {
                int x = bx + (int) Math.round(Math.cos(k * Math.PI / 4) * r), z = bz + (int) Math.round(Math.sin(k * Math.PI / 4) * r);
                l.getChunk(x >> 4, z >> 4);
                int g2 = l.getHeight(net.minecraft.world.level.levelgen.Heightmap.Types.MOTION_BLOCKING_NO_LEAVES, x, z);
                boolean open = true;
                // the lens (eye 1.7 above the ground) must see ten blocks of clear air, a metre either side: no leaf, trunk or plant in the way
                boolean forest = lim && java.util.Set.of("silverwood", "moon_pinewood", "fang_thicket", "rootfall", "mist_grove").contains(want);   // among the trunks: a short clear lane is enough
                for (int st = 0; st <= (forest ? 4 : 10) && open; st++)
                  for (int lat = forest ? 0 : -1; lat <= (forest ? 0 : 1) && open; lat++) {
                    var q = new BlockPos(x + (int) Math.round(-Math.sin(ry) * st + Math.cos(ry) * lat), g2 + 1, z + (int) Math.round(Math.cos(ry) * st + Math.sin(ry) * lat));
                    open = l.getBlockState(q.above()).isAir() && l.getBlockState(q.above(2)).isAir() && l.getBlockState(q.above(3)).isAir() && !l.getBlockState(q.above()).is(net.minecraft.tags.BlockTags.LEAVES);
                  }
                if (open) { fx = x; fz = z; fgy = g2; break search; }
              }
            bx = fx;
            bz = fz;
            int gy = fgy != 0 ? fgy : l.getHeight(net.minecraft.world.level.levelgen.Heightmap.Types.MOTION_BLOCKING_NO_LEAVES, bx, bz);
            System.out.println("NOCTIS GROUND " + want + " at " + bx + " " + gy + " " + bz + " score " + bestScore);
            p.teleportTo(l, bx + .5, gy + 1.7, bz + .5, java.util.Set.of(), (float) bestYaw, 5, true);
            var feet = new BlockPos(bx, gy, bz);
            StringBuilder sb = new StringBuilder();
            for (int dx = -6; dx <= 6; dx += 3) for (int dz = -6; dz <= 6; dz += 3) sb.append(l.getBlockState(l.getHeightmapPos(net.minecraft.world.level.levelgen.Heightmap.Types.MOTION_BLOCKING_NO_LEAVES, feet.offset(dx, 0, dz)).below()).getBlock().getDescriptionId().replace("block.noctis.", "")).append(' ');
            System.out.println("NOCTIS GROUND BLOCKS " + want + " biome " + l.getBiome(feet).unwrapKey().map(k -> k.identifier().getPath()).orElse("?") + " : " + sb);
          });
        if (time == start + WAIT + 34) shot(mc, (lim ? "limiar_" : "gehena_") + BIOMES[b] + "_ground");
      }
    }
    if (time == 20 + tour.size() * (WAIT + 40) + 10) mc.stop();
  }

  /** The Guide book: a vampire, a werewolf and a hunter each open it on a different page; the rest of the tour is the page list. */
  static void guide(Minecraft mc, int time) {
    String[][] tour = {
      {"1", "vesper", "welcome"}, {"1", "vesper", "first_night"}, {"1", "vesper", "bl_vesper"}, {"2", "bloodmaw", "grudge_ladder"},
      {"3", "dawn", "web_overview"}, {"1", "vesper", "crimson_gate"}, {"1", "vesper", "limiar_biomes"}, {"1", "vesper", "alchemy_overview"},
      {"1", "vesper", "bestiary_overview"}, {"1", "vesper", "first_relic"}
    };
    if (time == 2) {
      // GUI scale 3 is what a 1080p player gets on "auto" with a mid-size window; 4 (the capture default) is the worst case.
      mc.options.guiScale().set(Integer.parseInt(System.getenv().getOrDefault("NOCTIS_GUISCALE", "3")));
      mc.resizeGui();
    }
    for (int i = 0; i < tour.length; i++) {
      int start = 40 + i * 60, k = i;
      if (time == start)
        run(mc, p -> {
          int pact = Integer.parseInt(tour[k][0]);
          put(p, "path", pact);
          int li = 0;
          for (int q = 0; q < Bloodline.LINES.length; q++) if (Bloodline.LINES[q].id().equals(tour[k][1])) li = q;
          put(p, "line", li + 1);
          put(p, "xp", 400);
          mc.execute(() -> GuideScreen.openPage(tour[k][2]));
        });
      if (time == start + 40) shot(mc, "guide_" + tour[i][2]);
    }
    if (time == 40 + tour.length * 60 + 10) mc.stop();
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
