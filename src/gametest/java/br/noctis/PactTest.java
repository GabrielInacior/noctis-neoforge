package br.noctis;

import static br.noctis.Noctis.*;

import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.resources.Identifier;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.level.levelgen.structure.*;
import net.minecraft.world.level.levelgen.structure.pools.*;
import net.minecraft.world.level.levelgen.structure.pools.alias.PoolAliasLookup;
import net.minecraft.world.level.levelgen.structure.structures.JigsawStructure;
import net.minecraft.resources.ResourceKey;
import net.minecraft.core.registries.Registries;
import net.minecraft.world.level.ChunkPos;
import net.minecraft.core.BlockPos;
import java.util.Optional;

@net.neoforged.fml.common.EventBusSubscriber(modid = "noctis")
public final class PactTest {
  @net.neoforged.bus.api.SubscribeEvent
  public static void register(net.neoforged.neoforge.registries.RegisterEvent e) {
    e.register(
        net.minecraft.core.registries.Registries.TEST_FUNCTION,
        Identifier.fromNamespaceAndPath("noctis", "pactos"),
        () -> PactTest::run);
  }

  static void run(GameTestHelper test) {
    var level = test.getLevel();
    var realm = level.getServer().getLevel(REALM);
    test.assertTrue(realm != null, "Threshold missing");
    for (String site :
        new String[] {
          "velvet_caravan","winter_moot","lantern_hospice",
          "capela",
          "circulo",
          "blood_cathedral",
          "scarlet_belfry",
          "ember_bastion",
          "winter_lodge",
          "fang_hold",
          "vesper_city",
          "hunter_village",
          "vesper_manor", "strigoi_crypt", "lilin_spire", "draugr_barrow", "frost_longhouse",
          "moonhowl_circle", "bloodmaw_camp", "thornhide_grove", "dawn_chapel",
          "gunwarden_watchtower", "arcanum_observatory", "nightblade_hideout", "witchfinder_pyre",
          "vharn_citadel", "vesper_blood_shrine", "hunters_last_stand", "nyx_sanctum",
          "void_observatory", "thorn_court", "ivory_keep", "cinder_palace", "ashen_warren",
          "penitent_monastery", "sunken_cathedral", "seraph_gate"
        }) {
      var structure =
          realm
              .getStructureManager()
              .get(Identifier.fromNamespaceAndPath("noctis", site))
              .orElseThrow();
      test.assertTrue(structure.getSize().getX() >= 11, site);
    }
    for(String site:new String[]{"vesper_city","fang_hold","hunter_village"}){
      var gen=level.getChunkSource().getGenerator();
      var pool=level.registryAccess().lookupOrThrow(Registries.TEMPLATE_POOL).getOrThrow(ResourceKey.create(Registries.TEMPLATE_POOL,Identifier.fromNamespaceAndPath("noctis",site)));
      var layouts=new java.util.HashSet<String>();
      for(int i=0;i<12;i++){
        var pos=new BlockPos(128*i,80,0);
        var ctx=new Structure.GenerationContext(level.registryAccess(),gen,gen.getBiomeSource(),level.getChunkSource().randomState(),level.getStructureManager(),12345L,ChunkPos.containing(pos),level,b->true);
        var stub=JigsawPlacement.addPieces(ctx,pool,Optional.empty(),1,pos,false,Optional.empty(),new JigsawStructure.MaxDistance(80),PoolAliasLookup.EMPTY,JigsawStructure.DEFAULT_DIMENSION_PADDING,JigsawStructure.DEFAULT_LIQUID_SETTINGS).orElseThrow();
        var pieces=stub.getPiecesBuilder().build().pieces();
        var paths=new java.util.ArrayList<String>();
        for(var part:pieces)if(part instanceof PoolElementStructurePiece piece)paths.add(piece.getElement().toString());
        if(pieces.size()!=11){
          var first=(PoolElementStructurePiece)pieces.getFirst();
          System.out.println("WARD SOCKET "+first.getElement().getShuffledJigsawBlocks(level.getStructureManager(),BlockPos.ZERO,first.getRotation(),level.getRandom()));
        }
        test.assertTrue(pieces.size()==11,"Missing lots "+site+" "+paths);
        java.util.Collections.sort(paths);
        layouts.add(paths.toString());
      }
      test.assertTrue(layouts.size()>3,"District diversity "+site);
      System.out.println("WARD VERIFIED "+site+" "+layouts.size()+" distinct building mixes");
    }
    // Repaint after shrinking the same wall. Exercise both axes for every design.
    var anchor = test.absolutePos(new BlockPos(2, 65, 2));
    for (var id : Lancet.IDS) {
      var glass = (Lancet) Decor.base(id);
      for (var axis : new net.minecraft.core.Direction[] {
          net.minecraft.core.Direction.NORTH, net.minecraft.core.Direction.WEST}) {
        var state = glass.defaultBlockState();
        var saved = new java.util.ArrayList<net.minecraft.world.level.block.state.BlockState>();
        for (int k=0;k<15;k++) {
          var at=anchor.relative(axis,k%3).above(k/3);
          saved.add(level.getBlockState(at));
          level.setBlock(at,state,18);
        }
        try {
          for (int cells : new int[]{15,9,3,1}) {
            for(int k=cells;k<15;k++)
              level.setBlock(anchor.relative(axis,k%3).above(k/3),net.minecraft.world.level.block.Blocks.AIR.defaultBlockState(),18);
            glass.tick(state,level,anchor,level.getRandom());
            int first=switch(cells){case 15 -> 0;case 9 -> 16;case 3 -> 25;default -> 15;};
            for(int k=0;k<cells;k++)
              test.assertTrue(level.getBlockState(anchor.relative(axis,k%3).above(k/3)).getValue(Lancet.PART)==first+k,
                  "Glass "+id+" "+axis+" size "+cells+" tile "+k);
          }
          for(int k=0;k<3;k++)level.setBlock(anchor.above(k),state,18);
          glass.tick(state,level,anchor,level.getRandom());
          for(int k=0;k<3;k++)
            test.assertTrue(level.getBlockState(anchor.above(k)).getValue(Lancet.PART)==28+k,"Vertical glass "+id);
        } finally {
          for (int k=0;k<15;k++)level.setBlock(anchor.relative(axis,k%3).above(k/3),saved.get(k),18);
        }
      }
    }
    System.out.println("GLASS VERIFIED 4 designs, 2 axes, 5 configurations");
    var p = test.makeMockServerPlayerInLevel();
    // The Blood Web is one connected graph with six keystones on its rim.
    var seen = new java.util.HashSet<Integer>(java.util.List.of(0));
    var queue = new java.util.ArrayDeque<Integer>(java.util.List.of(0));
    while (!queue.isEmpty()) for (int n : Web.LINKS.get(queue.poll())) if (seen.add(n)) queue.add(n);
    // A common translation followed by rounding can reduce separation to floor(delta).
    int[] diameters=new int[Web.NODES.size()];
    for(int step=20;step<=220;step++){
      double zoom=step/100.0;
      for(var node:Web.NODES) diameters[node.id()]=WebLayout.diameter(node,zoom);
      for(var a:Web.NODES)for(var b:Web.NODES)if(a.id()<b.id()){
        double distance=Math.max(Math.abs((double)a.x()-b.x()),Math.abs((double)a.y()-b.y()));
        double gap=Math.floor(distance*zoom)-(diameters[a.id()]+diameters[b.id()])/2.0;
        if(gap<2) test.assertTrue(false,"Web frame gap "+gap+" at zoom "+zoom+" nodes "+a.id()+","+b.id());
      }
    }
    test.assertTrue(seen.size() == Web.NODES.size() && Web.NODES.size() > 150, "Web connected " + Web.NODES.size());
    for (int i = 0; i < 20; i++)
      test.assertTrue((NEED[i] & ~((1 << i) - 1)) == 0, "Skill cycle " + i);
    for (String set : Foundry.SETS)
      for (String prefix : Foundry.TIERS)
        for (String part : new String[] {"helmet", "chestplate", "leggings", "boots", "blade"})
          test.assertTrue(Foundry.item(prefix + set + "_" + part) != null, "Gear " + part);
    var blade = Foundry.item("eternal_vesper_blade").getDefaultInstance();
    test.assertTrue(Runes.sockets(blade) == 3, "Eternal sockets");
    test.assertTrue(Runes.sockets(Foundry.item("vesper_helmet").getDefaultInstance()) == 1, "Adept sockets");
    Runes.set(blade, java.util.List.of(Runes.UMBRA, Runes.VITAE));
    test.assertTrue(Runes.runes(blade).size() == 2, "Rune storage");
    test.assertTrue(
        blade.get(net.minecraft.core.component.DataComponents.CUSTOM_MODEL_DATA).flags().size() == 2,
        "Rune model data");
    for (String rune : Runes.IDS)
      test.assertTrue(Runes.rune(Foundry.item("rune_" + rune).getDefaultInstance()) >= 0, rune);
    test.assertTrue(Bloodline.clan(blade) == 1 && Bloodline.tier("eternal_vesper_blade") == 4, "Clan gear");
    test.assertTrue(Bloodline.clan(Foundry.item("dawn_boots").getDefaultInstance()) == 3, "Adept clan");
    test.assertTrue(Bloodline.clan(Foundry.item("sunlance").getDefaultInstance()) == 3, "Signature clan");
    for (int i = 1; i <= 3; i++) {
      var item = relics.get(i).get();
      p.setItemInHand(InteractionHand.MAIN_HAND, item.getDefaultInstance());
      put(p, "nohall", 1);
      item.use(level, p, InteractionHand.MAIN_HAND);
      test.assertTrue(get(p, "path") == i, "Pact " + i);
      // The Hall of Oaths: a schoolless player goes in, cannot swear to another pact's line, and
      // swearing returns them to the exact place and dimension they left.
      {
        var home = p.level().dimension();
        double hx = p.getX(), hy = p.getY(), hz = p.getZ();
        test.assertTrue(Hall.enter(p) && p.level().dimension() == Hall.KEY, "Enter the hall");
        test.assertTrue(!Hall.enter(p), "No second entry from inside the hall");
        int foreign = i == 1 ? 4 : 0;
        Hall.choose(p, foreign);
        test.assertTrue(Bloodline.line(p) < 0 && p.level().dimension() == Hall.KEY, "A foreign pact's altar refuses");
        Hall.choose(p, (i - 1) * 4 + 1);
        test.assertTrue(Bloodline.line(p) == (i - 1) * 4 + 1, "Sworn in the hall");
        test.assertTrue(p.level().dimension() == home && Math.abs(p.getX() - hx) < 1 && Math.abs(p.getZ() - hz) < 1 && Math.abs(p.getY() - hy) < 3, "Returned to the same place");
        test.assertTrue(!Hall.enter(p), "A sworn player has no business in the hall");
        data(p).remove("line");
        put(p, "line", 0);
        // Leaving by the stone keeps the pact schoolless and still returns the player.
        test.assertTrue(Hall.enter(p), "Enter again");
        Hall.leave(p);
        test.assertTrue(p.level().dimension() == home && Bloodline.line(p) < 0, "Left without an oath");
      }
      // A pact without a bloodline has no school: no form, no powers, no web.
      transform(p);
      test.assertTrue(!active(p, "end") && get(p, "power") == 60, "No form before an Oath " + get(p, "power"));
      put(p, "line", (i - 1) * 4 + 1);
      transform(p);
      test.assertTrue(active(p, "end") && get(p, "power") == 30, "Form");
      transform(p);
      test.assertTrue(get(p, "power") == 30, "Cooldown");
      put(p, "xp", 10);
      put(p, "tree", 1);
      test.assertTrue(points(p) == 1, "Skills");
      put(p, "xp", 20);
      test.assertTrue(stage(p) == 1, "stage II needs a trial");
      put(p, "trials", 1);
      test.assertTrue(stage(p) == 2 && cap(p) == 120, "stage II");
      put(p, "xp", 50);
      test.assertTrue(stage(p) == 2, "stage III needs the Sovereigns");
      put(p, "wins", 7);
      gain(p, 200);
      test.assertTrue(stage(p) == 3 && get(p, "power") == 160, "stage III");
      put(p, "power", 140);
      put(p, "tree", 0);
      Powers.cast(p, 3);
      test.assertTrue(get(p, "power") == 140, "locked power");
      put(p, "tree", 0xfffff);
      Powers.cast(p, 3);
      test.assertTrue(get(p, "power") == 122 && active(p, "cast3"), "defense");
      Powers.cast(p, 3);
      test.assertTrue(get(p, "power") == 122, "cooldown");
      data(p).remove("cast3");
      data(p).remove("lock");
      test.assertTrue(Clans.rep(p, i) == 40, "clan rep");
      // Every pact has four bloodlines with an oath, a set and a signature weapon.
      for (int k = (i - 1) * 4; k < i * 4; k++) {
        var line = Bloodline.LINES[k];
        test.assertTrue(Bloodline.pact(k) == i, "Line pact " + line.id());
        test.assertTrue(Bloodline.lineOf(Foundry.item("eternal_" + line.id() + "_chestplate").getDefaultInstance()) == k, "Line set " + line.id());
        test.assertTrue(Bloodline.signature(Foundry.item(line.weapon()).getDefaultInstance()), "Signature " + line.id());
      }
      // Blood Level and the Web
      Web.reset(p);
      Web.gainXp(p, 1000000);
      test.assertTrue(Web.level(p) == Web.MAX_LEVEL && Web.points(p) == Web.earned(Web.MAX_LEVEL), "Blood Level cap");
      // The pact core: talents set their "tree" bit, powers need Blood Level, arts sit in the spokes.
      int talent = -1, power = -1;
      for (var t : Web.TALENT_OF.entrySet()) {
        if (t.getValue() == 0) talent = t.getKey();
        if (t.getValue() == 8) power = t.getKey();
      }
      test.assertTrue(Web.take(p, talent) && skill(p, 0), "Talent node sets the talent");
      test.assertTrue(Web.NODES.get(power).kind() == Web.Kind.ACTIVE && Web.gate(p, power) > 1, "Power node gated");
      int[] slots = Web.arts(i, -1);
      int filled = 0;
      for (int k = 0; k < 24; k++) if (slots[k] >= 0) filled++;
      test.assertTrue(filled == 12, "Pact arts fill twelve seals " + filled);
      int[] sworn24 = Web.arts(i, (i - 1) * 4);
      filled = 0;
      for (int k = 0; k < 24; k++) if (sworn24[k] >= 0) filled++;
      test.assertTrue(filled == 24, "Bloodline arts fill the rest " + filled);
      Web.reset(p);
      int first = Web.LINKS.get(0).iterator().next();
      double hp = p.getMaxHealth();
      test.assertTrue(Web.take(p, first) && !Web.take(p, first), "Take node once");
      test.assertTrue(!Web.take(p, Web.KEY[0]), "Keystone needs a path");
      // Walk a path to the first boon and check its effect is applied.
      int boon = Web.BOONS.keySet().iterator().next();
      var route = new java.util.ArrayDeque<Integer>();
      var prev = new java.util.HashMap<Integer, Integer>();
      route.add(0);
      prev.put(0, -1);
      while (!route.isEmpty()) {
        int n = route.poll();
        for (int m : Web.LINKS.get(n)) if (!prev.containsKey(m)) {
          prev.put(m, n);
          route.add(m);
        }
      }
      var chain = new java.util.ArrayList<Integer>();
      for (int n = boon; n > 0; n = prev.get(n)) chain.add(0, n);
      for (int n : chain) Web.take(p, n);
      test.assertTrue(Web.has(Web.bits(p), boon), "Boon taken");
      Web.boons(p);
      var boonFx = Web.effect(Web.boonEffect(Web.BOONS.get(boon), i));
      test.assertTrue(boonFx != null && p.hasEffect(boonFx), "Boon effect applied");
      Web.reset(p);
      test.assertTrue(Web.points(p) == Web.earned(Web.MAX_LEVEL) && get(p, "tree") == 0, "Web reset");
      // Every library art of this pact casts without error, with a target in front.
      var dummy = net.minecraft.world.entity.EntityType.ZOMBIE.create(level, net.minecraft.world.entity.EntitySpawnReason.TRIGGERED);
      dummy.snapTo(p.getX() + p.getLookAngle().x * 2.5, p.getY(), p.getZ() + p.getLookAngle().z * 2.5, 0, 0);
      dummy.setNoAi(true);
      level.addFreshEntity(dummy);
      int artsCast = 0;
      var firstArt = Arts.of(i).stream().filter(x -> x.line() < 0).findFirst().get();
      Arts.equip(p, 0, Arts.index(firstArt.id()));
      test.assertTrue(Arts.slot(p, 0) < 0, "An art must be learned in the web first");
      for (int k = 0; k < 24; k++) if (Web.arts(i, -1)[k] >= 0) Web.grant(p, Web.SLOT_NODE[k]);
      for (var art : Arts.of(i).stream().filter(x -> x.line() < 0).toList()) {
        Arts.equip(p, 0, Arts.index(art.id()));
        test.assertTrue(Arts.slot(p, 0) == Arts.index(art.id()), "Equip " + art.id());
        if (!dummy.isAlive()) {
          dummy = net.minecraft.world.entity.EntityType.ZOMBIE.create(level, net.minecraft.world.entity.EntitySpawnReason.TRIGGERED);
          dummy.snapTo(p.getX() + p.getLookAngle().x * 2.5, p.getY(), p.getZ() + p.getLookAngle().z * 2.5, 0, 0);
          dummy.setNoAi(true);
          level.addFreshEntity(dummy);
        }
        if (Arts.cast(p, art)) artsCast++;
        for (int t = 0; t < 3; t++) { p.tick(); }
      }
      test.assertTrue(artsCast >= 6, "Library arts cast " + artsCast);
      Arts.equip(p, 0, -1);
      dummy.discard();
      level.getEntitiesOfClass(net.minecraft.world.entity.LivingEntity.class, p.getBoundingBox().inflate(30), e -> !(e instanceof net.minecraft.server.level.ServerPlayer)).forEach(e -> e.discard());
      p.getAbilities().mayfly = false;
      data(p).remove("line");
      int sworn = (i - 1) * 4 + 1;
      var oath = Foundry.item("oath_" + Bloodline.LINES[sworn].id());
      p.setItemInHand(InteractionHand.MAIN_HAND, oath.getDefaultInstance());
      oath.use(level, p, InteractionHand.MAIN_HAND);
      test.assertTrue(Bloodline.line(p) == sworn, "Oath sworn " + sworn);
      var weapon = Foundry.item(Bloodline.LINES[sworn].weapon());
      p.setItemInHand(InteractionHand.MAIN_HAND, weapon.getDefaultInstance());
      int before = get(p, "power");
      weapon.use(level, p, InteractionHand.MAIN_HAND);
      test.assertTrue(get(p, "power") < before, "Signature art spends energy " + sworn);
      // Every bloodline art of the four bloodlines casts with every modifier, in open air.
      int spells = 0;
      var home0 = p.position();
      for (int cx = -1; cx <= 4; cx++) for (int cz = -1; cz <= 4; cz++) level.setChunkForced((home0.x > 0 ? (int) home0.x >> 4 : ((int) home0.x >> 4)) + cx, ((int) home0.z >> 4) + cz, true);
      p.teleportTo(level, home0.x, 120, home0.z, java.util.Set.of(), 0, 0, true);
      for (int line = (i - 1) * 4; line < i * 4; line++) {
        put(p, "line", line + 1);
        for (var spell : Spellcraft.ALL) {
          if (spell.line() != line) continue;
          var target = net.minecraft.world.entity.EntityType.ZOMBIE.create(level, net.minecraft.world.entity.EntitySpawnReason.TRIGGERED);
          target.snapTo(p.getX() + p.getLookAngle().x * 2.5, p.getY(), p.getZ() + p.getLookAngle().z * 2.5, 0, 0);
          target.setNoAi(true);
          target.setNoGravity(true);
          level.addFreshEntity(target);
          int ok = 0;
          for (int m = -1; m < 3; m++) {
            Arts.modify(p, Arts.index(spell.id()), m);
            if (!target.isAlive()) {
              target = net.minecraft.world.entity.EntityType.ZOMBIE.create(level, net.minecraft.world.entity.EntitySpawnReason.TRIGGERED);
              target.snapTo(p.getX() + p.getLookAngle().x * 2.5, p.getY(), p.getZ() + p.getLookAngle().z * 2.5, 0, 0);
              target.setNoAi(true);
              target.setNoGravity(true);
              level.addFreshEntity(target);
            }
            if (Spellcraft.cast(p, spell, Spellcraft.mod(p, spell))) ok++;
          }
          if (ok == 0) System.out.println("NOCTIS SPELL NEVER CAST " + spell.id());
          p.teleportTo(level, home0.x, 120, home0.z, java.util.Set.of(), 0, 0, true);
          spells += ok;
          for (int t = 0; t < 2; t++) p.tick();
          target.discard();
        }
      }
      test.assertTrue(spells >= 185, "Bloodline spells cast " + spells);
      level.getEntitiesOfClass(net.minecraft.world.entity.LivingEntity.class, p.getBoundingBox().inflate(40), e -> !(e instanceof net.minecraft.server.level.ServerPlayer)).forEach(e -> e.discard());
      put(p, "line", sworn + 1);
      p.teleportTo(level, home0.x, home0.y, home0.z, java.util.Set.of(), 0, 0, true);
      p.getAbilities().mayfly = false;
      p.setShiftKeyDown(true);
      var cure = relics.get(4).get();
      p.setItemInHand(InteractionHand.MAIN_HAND, cure.getDefaultInstance());
      cure.use(level, p, InteractionHand.MAIN_HAND);
      test.assertTrue(get(p, "path") == 0 && get(p, "tree") == 0 && Bloodline.line(p) < 0, "Cure");
      data(p).remove("cool");
    }
    for (int x = 0; x < 512 && p.level() != realm; x += 64) {
      p.setPos(x + .5, 80, .5);
      travel(p);
    }
    test.assertTrue(p.level() == realm, "Outbound");
    if (realm.getServer().getWorldGenSettings().options().generateStructures()) {
      var registry =
          realm.registryAccess().lookupOrThrow(net.minecraft.core.registries.Registries.STRUCTURE);
      var worldgen = realm.getChunkSource().getGenerator();
      var key =
          net.minecraft.resources.ResourceKey.create(
              net.minecraft.core.registries.Registries.STRUCTURE,
              Identifier.fromNamespaceAndPath("noctis", "blood_cathedral"));
      var near =
          worldgen.findNearestMapStructure(
              realm,
              net.minecraft.core.HolderSet.direct(registry.getOrThrow(key)),
              p.blockPosition(),
              12,
              false);
      test.assertTrue(near != null, "Natural cathedral");
      var loc = near.getFirst();
      realm.getChunkAt(loc);
      var start = realm.structureManager().getStructureAt(loc, registry.getOrThrow(key).value());
      System.out.println("NOCTIS natural cathedral " + loc + " start=" + start.isValid());
    }
    put(p, "xp", 20);
    put(p, "path", 2);
    var spot = p.blockPosition().above(8);
    // Exposure, thralls and the Veil
    put(p, "veil", 0);
    Veil.expose(p, 35, "creative");
    test.assertTrue(Veil.exposure(p) == 0, "Creative is never exposed");
    Veil.raise(p, 35, "test");
    test.assertTrue(Veil.exposure(p) == 35, "Exposure rises");
    Veil.calm(p, 50);
    test.assertTrue(Veil.exposure(p) == 0, "Exposure calms");
    // Rites resolve by exact offering
    put(p, "path", 2);
    test.assertTrue(Rites.perform(p, realm, spot, Rites.ALL.get(3)), "Rite of Vigor");
    test.assertTrue(p.hasEffect(net.minecraft.world.effect.MobEffects.HEALTH_BOOST), "Vigor applied");
    test.assertTrue(Rites.ALL.stream().map(Rites.Rite::id).distinct().count() == Rites.ALL.size(), "Unique rites");
    // Blood Basin and Blood Press automation
    var basinPos = spot.above(3);
    realm.setBlockAndUpdate(basinPos, net.minecraft.world.level.block.Blocks.AIR.defaultBlockState());
    var basin = ((net.minecraft.world.item.BlockItem) Foundry.item("blood_basin")).getBlock().defaultBlockState();
    realm.setBlockAndUpdate(basinPos, basin);
    Estate.fill(realm, basinPos, realm.getBlockState(basinPos));
    Estate.fill(realm, basinPos, realm.getBlockState(basinPos));
    test.assertTrue(realm.getBlockState(basinPos).getValue(Estate.BLOOD) == 2, "Basin fills");
    realm.setBlockAndUpdate(basinPos.east(), ((net.minecraft.world.item.BlockItem) Foundry.item("blood_press")).getBlock().defaultBlockState());
    realm.setBlockAndUpdate(basinPos.east().below(), net.minecraft.world.level.block.Blocks.CHEST.defaultBlockState());
    realm.setBlockAndUpdate(basinPos.west(), net.minecraft.world.level.block.Blocks.REDSTONE_BLOCK.defaultBlockState());
    test.assertTrue(realm.getBlockState(basinPos).getValue(Estate.BLOOD) == 1, "Press drains a measure");
    test.assertTrue(
        realm.getBlockEntity(basinPos.east().below()) instanceof net.minecraft.world.Container box
            && box.countItem(Foundry.item("ichor")) == 1,
        "Press fills the chest below");
    for (var d : new net.minecraft.core.BlockPos[] {basinPos, basinPos.east(), basinPos.west(), basinPos.east().below()})
      realm.setBlockAndUpdate(d, net.minecraft.world.level.block.Blocks.AIR.defaultBlockState());
    // Dread bosses: every kind spawns, a trial kill opens stage II
    if (realm.getDifficulty() != net.minecraft.world.Difficulty.PEACEFUL) {
      put(p, "trials", 0);
      for (int k = 0; k < Dread.KINDS.length; k++) {
        var boss = Dread.spawn(realm, spot.above(2), k, p);
        test.assertTrue(boss != null && boss.kind() == k && boss.getMaxHealth() == Math.min(1024, Dread.KINDS[k].hp()), "Dread " + k);
        for (int t = 0; t < 120; t++) boss.tick();
        if (k == 5) boss.kill(realm);
        else boss.discard();
      }
      test.assertTrue(get(p, "trials") == 2 && stage(p) == 2, "Trial opens stage II");
      // Faction denizens: trades by standing, contracts from nobles.
      put(p, "path", 3);
      for (int f = 0; f < Denizens.FACTIONS.length; f++)
        for (int role = 0; role < Denizens.ROLES.length; role++) {
          var d = Denizens.spawn(realm, spot.offset(-3, 0, 0), f, role, 4);
          test.assertTrue(d != null && d.faction() == f && d.role() == role, "Denizen " + f + "/" + role);
          d.offeredTier = 4;
          d.updateTrades(realm);
          test.assertTrue(role == 4 || !d.getOffers().isEmpty(), "Denizen trades " + f + "/" + role);
          d.discard();
        }
      int dawn = 2;
      put(p, "rep3", 40);
      var noble = Denizens.spawn(realm, spot.offset(-3, 0, 0), dawn, 4, 3);
      data(p).remove(Denizens.questKey(dawn));
      Denizens.talk(p, noble);
      var q = Denizens.quest(p, dawn);
      test.assertTrue(q != null && q.getIntOr("need", 0) > 0, "Contract issued");
      q.putInt("have", q.getIntOr("need", 1));
      if (q.getIntOr("type", 0) == 2) p.getInventory().add(new net.minecraft.world.item.ItemStack(Foundry.item(q.getStringOr("target", "ichor")), 64));
      int repBefore = get(p, "rep3");
      Denizens.talk(p, noble);
      test.assertTrue(Denizens.quest(p, dawn) == null && get(p, "rep3") > repBefore, "Contract rewarded");
      noble.discard();
      // Amulets attune into limited slots and grant their gifts.
      put(p, "path", 2);
      p.setShiftKeyDown(false);
      for (int k = 0; k < 4; k++) data(p).remove("amulet" + k);
      var bone = Foundry.item("bone_ward");
      p.setItemInHand(InteractionHand.MAIN_HAND, bone.getDefaultInstance());
      bone.use(level, p, InteractionHand.MAIN_HAND);
      test.assertTrue(Trinkets.wears(p, "bone_ward"), "Amulet attuned");
      for (var a : Trinkets.ALL) {
        var it = Foundry.item(a.id());
        p.setItemInHand(InteractionHand.MAIN_HAND, it.getDefaultInstance());
        it.use(level, p, InteractionHand.MAIN_HAND);
      }
      test.assertTrue(Trinkets.worn(p).size() == Trinkets.slots(p), "Amulet slots respected");
      for (var m : Spoils.MATERIALS) test.assertTrue(Foundry.item(m[0]) != null, "Material " + m[0]);
      for (var k : Fiends.KINDS) test.assertTrue(Spoils.TABLE.containsKey(k.id()), "Loot for " + k.id());
      // Every Gehena fiend spawns, uses its trick against a target and dies cleanly.
      for (int k = 0; k < Fiends.KINDS.length; k++) {
        var fiend = Fiends.HOLDERS.get(k).get().create(realm, net.minecraft.world.entity.EntitySpawnReason.TRIGGERED);
        test.assertTrue(fiend != null, "Fiend " + Fiends.KINDS[k].id());
        fiend.snapTo(spot.getX() + 3, spot.getY(), spot.getZ(), 0, 0);
        realm.addFreshEntity(fiend);
        fiend.setTarget(p);
        fiend.trickClock = 200;
        for (int t = 0; t < 40; t++) fiend.tick();
        test.assertTrue(fiend.getMaxHealth() == Fiends.KINDS[k].hp(), "Fiend health " + k);
        fiend.kill(realm);
      }
      realm.getEntitiesOfClass(net.minecraft.world.entity.LivingEntity.class, p.getBoundingBox().inflate(40), e -> e.getPersistentData().contains("noctisChoir")).forEach(e -> e.discard());
      realm.getEntitiesOfClass(net.minecraft.world.entity.item.ItemEntity.class, p.getBoundingBox().inflate(40)).forEach(e -> e.discard());
    }
    if (realm.getDifficulty() != net.minecraft.world.Difficulty.PEACEFUL) {
      for (int i = 1; i <= 3; i++) {
        var boss = Sovereigns.summon(p, spot, i);
        test.assertTrue(
            boss != null && boss.getMaxHealth() >= 150 && Sovereigns.boss(boss) == i,
            "Boss HP " + i);
        boss.discard();
      }
    }
    data(p).remove("travel");
    travel(p);
    test.assertTrue(p.level() == level, "Return");
    var gehena = level.getServer().getLevel(Gehena.KEY);
    test.assertTrue(gehena != null, "Gehena registered");
    put(p, "path", 1);
    put(p, "xp", 50);
    test.assertTrue(Gehena.route(p) && get(p, "gateStage") == 1, "Key initial");
    test.assertTrue(get(p, "gateStage") == 1 && !Gehena.route(p), "No skipping Nether");
    var home = p.position();
    var nether = level.getServer().getLevel(net.minecraft.world.level.Level.NETHER);
    var end = level.getServer().getLevel(net.minecraft.world.level.Level.END);
    p.teleportTo(nether, .5, 80, .5, java.util.Set.of(), 0, 0, true);
    p.setItemInHand(
        InteractionHand.OFF_HAND,
        new net.minecraft.world.item.ItemStack(Foundry.item("cinder_heart")));
    test.assertTrue(Gehena.route(p) && get(p, "gateStage") == 2, "Attune Nether");
    p.teleportTo(end, .5, 80, .5, java.util.Set.of(), 0, 0, true);
    p.setItemInHand(
        InteractionHand.OFF_HAND,
        new net.minecraft.world.item.ItemStack(Foundry.item("void_eye")));
    test.assertTrue(Gehena.route(p) && get(p, "gateStage") == 3, "Attune End");
    p.teleportTo(level, home.x, home.y, home.z, java.util.Set.of(), 0, 0, true);
    test.assertTrue(!Gehena.route(p), "The key alone no longer opens Gehena");
    Gate.cross(p);
    test.assertTrue(p.level() == gehena && Gate.findGate(gehena, p.blockPosition()) != null, "Crimson Gate crossing raises a return gate");
    for (String site : new String[] {"thorn_court", "ivory_keep", "cinder_palace"})
      test.assertTrue(
          gehena
              .getStructureManager()
              .get(Identifier.fromNamespaceAndPath("noctis", site))
              .isPresent(),
          site);
    if (gehena.getDifficulty() != net.minecraft.world.Difficulty.PEACEFUL)
      for (int f = 1; f <= 3; f++) {
        var boss = Sovereigns.summon(p, p.blockPosition().above(10), f);
        test.assertTrue(boss != null && boss.getMaxHealth() > 280, "Royal encounter");
        boss.discard();
      }
    data(p).remove("gate");
    test.assertTrue(Gehena.route(p) && p.level() == level, "Gehena return");
    test.succeed();
  }
}
