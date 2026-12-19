package br.noctis;

import br.noctis.NemesisData.Chron;
import br.noctis.NemesisData.Rec;
import br.noctis.NemesisVerbs.Verb;
import java.util.UUID;
import net.minecraft.gametest.framework.GameTestHelper;

/**
 * What the chart does about an Elder after a gift (docs/PLAN_NEMESIS_CORE.md, Phase 3 slice): the abdication after seven days, the
 * heir among the captains of rank 5 (a Mole's patronage counts), the blessing in the contest for the Prince's seat, the save,
 * the ledger lines, and the days that have not passed yet.
 */
final class SuccessionTest {
  private static final long DAY = Nemesis.DAY;

  private SuccessionTest() {}

  static void run(GameTestHelper test) {
    var d = new NemesisData();
    d.seeded[Seat.FACTION] = true;
    var owner = UUID.randomUUID();
    var strong = rec(d, 5, "Strong", 700);
    var mole = rec(d, 5, "Mole", 600);
    Nemesis.know(mole, owner, 3);
    NemesisVerbs.resolve(d, mole, Verb.TURN, owner, "tester", DAY, 0);
    rec(d, 6, "Prince", 900);
    rec(d, 4, "Knight", 400);
    test.assertTrue(!Seat.succession(d, 20 * DAY), "Nothing happens while the Elder is alive");
    d.elder[Seat.FACTION] = Seat.KIN;
    d.elderAt[Seat.FACTION] = 10 * DAY;
    test.assertTrue(!Seat.succession(d, 16 * DAY + 23999), "Six days are not seven");
    test.assertTrue(d.elder[Seat.FACTION] == Seat.KIN && Seat.heir(d, Seat.FACTION) == null, "She still waits at her table");
    var expected = Nemesis.claim(mole) > Nemesis.claim(strong) ? mole : strong;
    test.assertTrue(Seat.succession(d, 17 * DAY), "On the seventh day she abdicates");
    var heir = Seat.heir(d, Seat.FACTION);
    test.assertTrue(heir == expected && d.elder[Seat.FACTION] == Seat.ABDICATED, "The strongest claim, a Mole's patronage included, is named heir: " + (heir == null ? "nobody" : heir.name));
    test.assertTrue(d.chronicle.stream().anyMatch(e -> e.kind == Chron.ELDER_ABDICATED && e.b.equals(heir.name)), "The chronicle names the heir");
    test.assertTrue(Nemesis.claim(heir) == Nemesis.power(heir) + Mole.bonus(heir) + Seat.HEIR_BONUS, "The heir counts a blessing");
    test.assertTrue(!Seat.succession(d, 30 * DAY) && d.chronicle.stream().filter(e -> e.kind == Chron.ELDER_ABDICATED).count() == 1, "Only once");
    test.assertTrue(Compact.elderLine(d, Seat.FACTION).getString().length() > 10, "The Elder's line is written");
    // the save keeps the heir and the new state
    var loaded = NemesisData.fromTag(NemesisData.toTag(d));
    test.assertTrue(loaded.elder[Seat.FACTION] == Seat.ABDICATED && Seat.heir(loaded, Seat.FACTION) != null && Seat.heir(loaded, Seat.FACTION).name.equals(heir.name), "The heir and the abdication survive a save");
    // an heir who falls is no longer the heir
    heir.state = NemesisData.State.DEAD;
    test.assertTrue(Seat.heir(d, Seat.FACTION) == null, "A dead heir is nobody's");
  }

  private static Rec rec(NemesisData d, int rank, String name, int xp) {
    var r = new Rec();
    r.faction = Seat.FACTION;
    r.rank = rank;
    r.name = name;
    r.xp = xp;
    return d.add(r);
  }
}
