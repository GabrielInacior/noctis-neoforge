package br.noctis;

import net.minecraft.network.chat.Component;

/**
 * What the four Seats say in the game's own voice (chat lines and overlays). One method per moment, one literal per Elder, so that each
 * House sounds like itself and the translators can see every sentence. Maren's lines are the ones of Phases 1 and 2, unchanged.
 */
final class SeatText {
  private SeatText() {}

  /** She is expecting the visitor and will talk. */
  static Component expect(Seat.Spec s) {
    return switch (s.slug()) {
      case "rada" -> T.tr("§6Baba Rada has put the kettle on. She is sitting on the hearthstone, and she is expecting you. Use her to speak.");
      case "naamah" -> T.tr("§6Mother Naamah has turned a fresh page for you. She is expecting you at her lectern. Use her to speak.");
      case "steinar" -> T.tr("§6Steinar Unpaid has entered you in the docket as a witness. He is expecting you. Use him to speak.");
      default -> T.tr("§6Countess Maren is expecting you. Use her to speak.");
    };
  }

  /** The House knows the visitor and defends itself. */
  static Component awake(Seat.Spec s) {
    return switch (s.slug()) {
      case "rada" -> T.tr("§cBaba Rada knows whose boots those are. The floor is listening, and the roots are awake.");
      case "naamah" -> T.tr("§cMother Naamah has read you already. The sentence she has written about you is short.");
      case "steinar" -> T.tr("§cSteinar Unpaid has entered a claim against you. The court is in session, and the bailiffs are standing.");
      default -> T.tr("§cCountess Maren knows your face. Her House is awake.");
    };
  }

  /** The Prince has sent the Court home: the Elder sleeps with the Tessera. */
  static Component sleeping(Seat.Spec s) {
    return switch (s.slug()) {
      case "rada" -> T.tr("§dThe Court has gone up the stairs. Baba Rada sleeps under the hearthstone with a glass tile on her chest. Kneel by her, and be very quiet.");
      case "naamah" -> T.tr("§dThe Court has been sent home. Mother Naamah sleeps over her page, still writing, with a glass tile pressed under her palm. Use her to read it.");
      case "steinar" -> T.tr("§dThe Court has been sent home. Steinar Unpaid sleeps with his head on the docket, a glass tile pinned under his page. Use him to read it.");
      default -> T.tr("§dThe Court has been sent home. Countess Maren sleeps in her chair with a glass tile in her open hand. Use her to lift it.");
    };
  }

  /** The siege begins: who stands with the Elder, and what that does. */
  static Component court(Seat.Spec s, String names) {
    return switch (s.slug()) {
      case "rada" -> T.tr("§cThe Pale Court stands over the cellar: %s. While they live she will not stay above the floor, and every one who falls lengthens her time in the light.", names);
      case "naamah" -> T.tr("§cThe Lilin Court takes the lecterns: %s. Every reader who stands adds a ring to her sentence.", names);
      case "steinar" -> T.tr("§cThe Cinder Court takes the bench: %s. Their weight turns away every small blow.", names);
      default -> T.tr("§cThe Court of Vesper stands with her: %s. Her ward holds while they live.", names);
    };
  }

  /** The siege begins and nobody is left to stand for the Elder. */
  static Component courtless(Seat.Spec s) {
    return switch (s.slug()) {
      case "rada" -> T.tr("§cThe cellar is empty of her kin. She has nobody to dig for her, and she must stay up in the light.");
      case "naamah" -> T.tr("§cThe lecterns stand empty. Her sentence has no readers, and it has no ring to hide in.");
      case "steinar" -> T.tr("§cThe bench is empty. Nothing turns your blows away.");
      default -> T.tr("§cThe House has no one left to stand for her.");
    };
  }

  /** The alarm ran out: she wakes and her hand is empty. */
  static Component rouse(Seat.Spec s) {
    return switch (s.slug()) {
      case "rada" -> T.tr("§cBaba Rada sits up in the dark, and her chest is bare.");
      case "naamah" -> T.tr("§cMother Naamah lifts her pen. Her palm is empty, and her sentence has been interrupted.");
      case "steinar" -> T.tr("§cSteinar Unpaid opens his eyes. The docket is balanced, and he is terrified.");
      default -> T.tr("§cCountess Maren opens her eyes, and her hand is empty.");
    };
  }

  /** The Tessera is taken: the bell rings. */
  static Component bell(Seat.Spec s) {
    return switch (s.slug()) {
      case "rada" -> T.tr("§cThe hatch slams somewhere above you. Baba Rada will rise in ninety seconds, and she knows every board you stepped on.");
      case "naamah" -> T.tr("§cEvery page in the room turns at once. Mother Naamah will wake in ninety seconds, and she will know the word you chose.");
      case "steinar" -> T.tr("§cA gavel falls once, in the dark. Steinar Unpaid will wake in ninety seconds, and he will find his debt paid.");
      default -> T.tr("§cA bell begins to ring somewhere under the manor. Countess Maren will wake in ninety seconds, and she will know who was in the room.");
    };
  }

  /** One night's hunt of the Robbed Elder. */
  static Component hunt(Seat.Spec s, int left) {
    return switch (s.slug()) {
      case "rada" -> T.tr("§cBaba Rada has come up through the ground for what was taken. %s more nights before the cellar gives it up.", left);
      case "naamah" -> T.tr("§cMother Naamah has found you by the word you chose. %s more nights before she lets the sentence rest.", left);
      case "steinar" -> T.tr("§cSteinar Unpaid has come to be paid, and he cannot bear to be. %s more nights before he gives up the case.", left);
      default -> T.tr("§cCountess Maren has come for what was taken. %s more nights before the House gives it up.", left);
    };
  }

  /** The last night of that hunt. */
  static Component huntLast(Seat.Spec s) {
    return switch (s.slug()) {
      case "rada" -> T.tr("§cBaba Rada comes up for the last time. The cellar has nothing more to send.");
      case "naamah" -> T.tr("§cMother Naamah comes for the last time. The sentence is closed without its verb.");
      case "steinar" -> T.tr("§cSteinar Unpaid comes for the last time. The case is struck from the docket.");
      default -> T.tr("§cCountess Maren comes for the last time. The House has nothing more to send.");
    };
  }

  /** Who the Seat is quiet for. */
  static Component silence(Seat.Spec s, int why) {
    return switch (s.slug()) {
      case "rada" -> why == 0 ? T.tr("§7The hatch will not turn. The cellar is for those of the blood.") : why == 1 ? T.tr("§7The hatch will not turn. Baba Rada receives no one below Blood Level %s.", s.gate()) : T.tr("§7The hatch will not turn. You hold what Baba Rada had to give.");
      case "naamah" -> why == 0 ? T.tr("§7The lectern stays dark. The Scriptorium is for those of the blood.") : why == 1 ? T.tr("§7The lectern stays dark. Mother Naamah receives no one below Blood Level %s.", s.gate()) : T.tr("§7The lectern stays dark. You hold what Mother Naamah had to give.");
      case "steinar" -> why == 0 ? T.tr("§7The court is not sitting. The docket is for those of the blood.") : why == 1 ? T.tr("§7The court is not sitting. Steinar Unpaid hears no one below Blood Level %s.", s.gate()) : T.tr("§7The court is not sitting. You hold what Steinar Unpaid had to give.");
      default -> why == 0 ? T.tr("§7Vesper Manor is quiet. This house is for those of the blood.") : why == 1 ? T.tr("§7Vesper Manor is quiet. The Countess receives no one below Blood Level %s.", s.gate()) : T.tr("§7Vesper Manor is quiet. You hold what the Countess had to give.");
    };
  }

  /** The Elder falls in her own Seat (Dread#die). */
  static Component fellAtSeat(Seat.Spec s) {
    return switch (s.slug()) {
      case "rada" -> T.tr("§6Baba Rada falls in her own cellar. The Pale chart will remember whose hand it was.");
      case "naamah" -> T.tr("§6Mother Naamah falls over her own page. The Lilin chart will remember whose hand it was.");
      case "steinar" -> T.tr("§6Steinar Unpaid falls at his own bench. The Cinder chart will remember whose hand it was.");
      default -> T.tr("§6Countess Maren falls in her own House. The chart of Vesper will remember whose hand it was.");
    };
  }

  /** The Elder falls in the Field (a rite or a night hunt). */
  static Component fellInField(Seat.Spec s, Component clan) {
    return switch (s.slug()) {
      case "rada" -> T.tr("§6Baba Rada falls. %s will not forget who called her up.", clan);
      case "naamah" -> T.tr("§6Mother Naamah falls. %s will not forget who called her out.", clan);
      case "steinar" -> T.tr("§6Steinar Unpaid falls. %s will not forget who called him here.", clan);
      default -> T.tr("§6Countess Maren falls. %s will not forget who called her here.", clan);
    };
  }

  /** A line under a bond: stage reached. */
  static Component bond(Seat.Spec s, int stage) {
    return T.tr("§dBond with %s • stage %s of 3", T.tr(s.name()), stage);
  }
}
