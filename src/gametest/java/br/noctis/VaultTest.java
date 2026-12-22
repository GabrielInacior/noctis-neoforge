package br.noctis;

import static br.noctis.Noctis.*;

import net.minecraft.core.BlockPos;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.level.block.Blocks;

/**
 * The Vault, its three deeds, the heirlooms and the passives of the Elders' kin (docs/PLAN_NEMESIS_CORE.md, Phase 4 leftovers): who may
 * enter, what each deed writes into the record, the world and the player, that a deed is done once, and what each Elder's friend carries.
 */
final class VaultTest {
  private VaultTest() {}

  static void run(GameTestHelper test) {
    scripts(test);
    room(test);
    deeds(test);
    kin(test);
  }

  private static void scripts(GameTestHelper test) {
    var throne = DialogueScripts.get("vault_throne");
    test.assertTrue(throne != null && throne.has("wired:vault"), "The Vault's throne scene is wired");
    var steps = throne.nodes().get("steps");
    var goes = new java.util.TreeSet<String>();
    for (var o : steps.options()) if (o.weight() == QuestData.Weight.DEFINING) goes.add(o.go());
    test.assertTrue(goes.equals(java.util.Set.of("reign", "release", "mend")), "Three deeds, each a defining choice: " + goes);
    for (var n : new String[] {"reign", "release", "mend"}) test.assertTrue(throne.nodes().get(n).end(), n + " ends the scene");
    for (var id : new String[] {"vault_after_reign", "vault_after_release", "vault_after_mend", "gehena_homecoming", "gehena_expedition", "gehena_crusade"}) test.assertTrue(DialogueScripts.get(id) != null, id + " exists");
  }

  private static void room(GameTestHelper test) {
    var hall = test.getLevel().getServer().getLevel(Hall.KEY);
    if (hall == null) return;
    test.assertTrue(Vault.at(Vault.originX(1)) && Vault.at(Vault.originX(3)) && !Vault.at(Hall.CENTRE.getX() + 110) && !Vault.at(SeatArena.originX(Seat.STEINAR)), "The Vaults lie apart from the Hall and the Seats");
    test.assertTrue(SeatArena.at(Vault.originX(1)), "A Vault is a room, not the Hall: the Hall's rules do not hold in it");
    for (int pact = 1; pact <= 3; pact++) {
      Vault.build(hall, pact);
      int ox = Vault.originX(pact), F = Hall.FLOOR;
      test.assertTrue(hall.getBlockState(new BlockPos(ox, F - 3, 0)).is(Blocks.LODESTONE), "Vault " + pact + " is marked as built");
      test.assertTrue(hall.getBlockState(new BlockPos(ox, F + 1, Vault.R - 1)).is(Flora.block("hall_return_stone")), "Vault " + pact + " has its way out");
      test.assertTrue(hall.getBlockState(new BlockPos(ox, F + 3, -(Vault.R - 4))).is(Blocks.GILDED_BLACKSTONE), "Vault " + pact + " has its throne");
      boolean air = true;
      for (int y = 1; y <= 3; y++) air &= hall.getBlockState(new BlockPos(ox, F + y, Vault.R - 3)).isAir();
      test.assertTrue(air && hall.getBlockState(new BlockPos(ox, F, Vault.R - 3)).blocksMotion(), "Vault " + pact + ": floor to stand on and room above it");
    }
  }

  private static ServerPlayer crowned(GameTestHelper test) {
    var p = test.makeMockServerPlayerInLevel();
    p.setGameMode(net.minecraft.world.level.GameType.SURVIVAL);
    put(p, "path", 1);
    put(p, "line", 1);
    data(p).remove("tess");
    for (var k : new String[] {Verdict.ORPHANED, Verdict.DEAF, Verdict.ENDING, Vault.DEED}) data(p).remove(k);
    return p;
  }

  private static void deeds(GameTestHelper test) {
    var level = test.getLevel();
    var server = level.getServer();
    var d = Nemesis.data(server);
    var brain = WorldBrain.get(server);
    var p = crowned(test);
    test.assertTrue(!Vault.open(p) && !Vault.done(p, Vault.REIGN) && Vault.deed(p) == Vault.NO, "No deed before the Corona is whole");
    for (int k = 0; k < 4; k++) Compact.set(p, k, Compact.GIVEN);
    Verdict.corona(p);
    test.assertTrue(Vault.open(p) && Compact.whole(p), "A whole Corona opens the Vault");

    // reign
    d.reset();
    d.elder[Seat.RADA.faction()] = Seat.ALIVE;
    d.elder[Seat.STEINAR.faction()] = Seat.ROBBED;
    brain.adjustEsteem(p.getUUID(), p.getPlainTextName(), 4, -50, Quests.clock(server));
    test.assertTrue(Vault.done(p, Vault.REIGN) && Vault.judge(p) && !Vault.unbound(p), "Reign: the Judge");
    test.assertTrue(brain.esteem(p.getUUID(), 4) >= 50 && brain.esteem(p.getUUID(), 3) >= 50, "Reign: the Houses of the pact hold the Judge in the highest regard");
    test.assertTrue(d.elder[Seat.RADA.faction()] == Seat.KIN && d.elder[Seat.STEINAR.faction()] == Seat.KIN, "Reign: the Elders who live sit at the table");
    test.assertTrue(Quests.count(p, "noctis:primordial_core") >= 1, "Reign pays a Primordial Core");
    test.assertTrue(!Vault.done(p, Vault.MEND) && Vault.deed(p) == Vault.REIGN, "A deed is done once");

    // release
    var q = crowned(test);
    for (int k = 0; k < 4; k++) Compact.set(q, k, Compact.SLAIN);
    Verdict.corona(q);
    d.reset();
    d.elder[Seat.RADA.faction()] = Seat.KIN;
    test.assertTrue(Vault.done(q, Vault.RELEASE) && Vault.unbound(q) && Alchemy.sunshield(q), "Release: the sun does not burn the Unbound");
    test.assertTrue(brain.esteem(q.getUUID(), 4) <= -50 && brain.grudge(q.getUUID(), 4) >= 40, "Release: the Houses are enemies");
    test.assertTrue(d.elder[Seat.RADA.faction()] == Seat.ROBBED, "Release: the Elder who lived wakes");
    test.assertTrue(Quests.count(q, "noctis:seraph_feather") >= 3, "Release pays three Seraph Feathers");

    // mend
    var r = crowned(test);
    for (int k = 0; k < 4; k++) Compact.set(r, k, Compact.STOLEN);
    Verdict.corona(r);
    data(r).putInt(Verdict.ORPHANED, 1);
    data(r).putLong(Verdict.DEAF, level.getGameTime() + 100000);
    data(r).putInt(Seat.HUNT, 5);
    d.reset();
    d.elder[Seat.NAAMAH.faction()] = Seat.ROBBED;
    test.assertTrue(Vault.done(r, Vault.MEND) && Vault.warden(r), "Mend: the Warden");
    test.assertTrue(!Verdict.orphaned(r) && !Verdict.deaf(r) && data(r).getIntOr(Seat.HUNT, 0) == 0, "Mend: the Echo is restored and no Elder hunts");
    test.assertTrue(d.elder[Seat.NAAMAH.faction()] == Seat.SPENT, "Mend: the Elders sleep");
    test.assertTrue(Quests.count(r, "noctis:eclipse_shard") >= 4, "Mend pays four Eclipse Shards");
  }

  private static net.neoforged.neoforge.event.entity.living.LivingIncomingDamageEvent ev(net.minecraft.world.entity.LivingEntity who, net.minecraft.world.damagesource.DamageSource source, float amount) {
    return new net.neoforged.neoforge.event.entity.living.LivingIncomingDamageEvent(who, new net.neoforged.neoforge.common.damagesource.DamageContainer(source, amount));
  }

  private static void kin(GameTestHelper test) {
    var level = test.getLevel();
    for (int line = 0; line < 4; line++) {
      var p = crowned(test);
      var elder = Seat.ofLine(line);
      Compact.award(p, line, Compact.SLAIN);
      test.assertTrue(!Kin.kin(p, line) && Quests.count(p, "noctis:heirloom_" + elder.id()) == 0, elder.slug() + ": a kill earns no heirloom");
      var q = crowned(test);
      Compact.award(q, line, Compact.GIVEN);
      test.assertTrue(Kin.kin(q, line) && Quests.count(q, "noctis:heirloom_" + elder.id()) == 1, elder.slug() + ": a gift earns the heirloom");
      Compact.award(q, line, Compact.GIVEN);
      test.assertTrue(Quests.count(q, "noctis:heirloom_" + elder.id()) == 1, elder.slug() + ": the heirloom is given once");
    }
    // The mock player is a creative one and is never hurt, so the passives are driven with the event itself.
    var p = crowned(test);
    Compact.award(p, Bloodline.LILIN, Compact.GIVEN);
    p.setHealth(p.getMaxHealth());
    var blow = ev(p, level.damageSources().generic(), 500f);
    Kin.incoming(blow);
    test.assertTrue(blow.isCanceled() && p.getHealth() > 0 && p.getHealth() <= 6.01f, "The Last Word: the first killing blow is not finished: " + p.getHealth());
    test.assertTrue(data(p).getLongOr(Kin.WORD, 0) > level.getGameTime(), "The Last Word is spent for ten minutes");
    var second = ev(p, level.damageSources().generic(), 500f);
    Kin.incoming(second);
    test.assertTrue(!second.isCanceled(), "The second one is not turned");
    var small = ev(crowned(test), level.damageSources().generic(), 3f);
    Kin.incoming(small);
    test.assertTrue(!small.isCanceled(), "A blow that would not kill is left alone");
    // the Held Mirror: a quarter of the blow comes back
    var m = crowned(test);
    Compact.award(m, Bloodline.VESPER, Compact.GIVEN);
    var zombie = net.minecraft.world.entity.EntityType.ZOMBIE.create(level, net.minecraft.world.entity.EntitySpawnReason.EVENT);
    zombie.snapTo(m.getX(), m.getY(), m.getZ());
    float hp = zombie.getHealth();
    Kin.incoming(ev(m, level.damageSources().mobAttack(zombie), 8f));
    test.assertTrue(zombie.getHealth() < hp, "The Held Mirror: the blow is struck back");
    // the Hatch: a still crouching player takes less
    var h = crowned(test);
    Compact.award(h, Bloodline.STRIGOI, Compact.GIVEN);
    var plain = ev(h, level.damageSources().generic(), 10f);
    Kin.incoming(plain);
    test.assertTrue(plain.getAmount() == 10f || Kin.still(h), "The Hatch does nothing for a player who is moving");
  }
}
