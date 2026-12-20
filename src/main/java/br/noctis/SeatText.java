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
      case "hrodulf" -> T.tr("§6Alpha Hrodulf sits among his cairns with a stone in his lap. He is expecting you. Use him to speak.");
      case "oona" -> T.tr("§6Oona Who Answers has lit the circle for you and is waiting inside it. Use her to speak.");
      case "dagan" -> T.tr("§6Dagan the Lean has set a second bowl on the flat stone, and it is not for the dog. Use him to speak.");
      case "hesper" -> T.tr("§6Hesper Rootbound has let a root lie still across the path, which is her way of saying come in. Use her to speak.");
      case "bjarnulf" -> T.tr("§6Jarl Bjarnulf has filled a second horn and set it on the board. He is expecting you. Use him to speak.");
      case "aldric" -> T.tr("§6Grandmaster Aldric has laid two copies of the same sentence on the chapel table, side by side. He is expecting you. Use him to speak.");
      case "dorcas" -> T.tr("§6Marshal Dorcas Reed is sitting on the sill of the north watch with her rifle across her knees. She has been expecting you since you were a dot on the road. Use her to speak.");
      case "quell" -> T.tr("§6Magister Quell has set a second stool before the examination table and a clean sheet on it. He is expecting you. Use him to speak.");
      case "lamb" -> T.tr("§6Mister Lamb is standing at the end of the corridor, which is where you would have looked last. He is expecting you. Use him to speak.");
      default -> T.tr("§6Countess Maren is expecting you. Use her to speak.");
    };
  }

  /** The House knows the visitor and defends itself. */
  static Component awake(Seat.Spec s) {
    return switch (s.slug()) {
      case "rada" -> T.tr("§cBaba Rada knows whose boots those are. The floor is listening, and the roots are awake.");
      case "naamah" -> T.tr("§cMother Naamah has read you already. The sentence she has written about you is short.");
      case "steinar" -> T.tr("§cSteinar Unpaid has entered a claim against you. The court is in session, and the bailiffs are standing.");
      case "hrodulf" -> T.tr("§cAlpha Hrodulf has smelled you from the ridge. The cairns have gone quiet, and the Pack is standing.");
      case "oona" -> T.tr("§cOona Who Answers has put out her lamp. The hounds of the circle are on their feet, and they know your voice.");
      case "dagan" -> T.tr("§cDagan the Lean has lifted his head. He has not eaten in a long while, and he knows what you smell of.");
      case "hesper" -> T.tr("§cHesper Rootbound has opened her eyes. Every root under the grove has turned toward you.");
      case "bjarnulf" -> T.tr("§cJarl Bjarnulf has put his horn down. His hall is on its feet, and the doors are barred behind you.");
      case "aldric" -> T.tr("§cGrandmaster Aldric has read your name twice. The chapel doors close, and the knights of the Dawn Order draw.");
      case "dorcas" -> T.tr("§cMarshal Dorcas Reed has seen you. The Spotters take the rails of the watch, and the lever of her rifle goes over.");
      case "quell" -> T.tr("§cMagister Quell has set down his chalk. The rings of the orrery begin to turn, and the Arcanum is on its feet.");
      case "lamb" -> T.tr("§cMister Lamb has stopped being pleasant. The Lookouts are at every door, and somebody, somewhere, whistles.");
      default -> T.tr("§cCountess Maren knows your face. Her House is awake.");
    };
  }

  /** The Prince has sent the Court home: the Elder sleeps with the Tessera. */
  static Component sleeping(Seat.Spec s) {
    return switch (s.slug()) {
      case "rada" -> T.tr("§dThe Court has gone up the stairs. Baba Rada sleeps under the hearthstone with a glass tile on her chest. Kneel by her, and be very quiet.");
      case "naamah" -> T.tr("§dThe Court has been sent home. Mother Naamah sleeps over her page, still writing, with a glass tile pressed under her palm. Use her to read it.");
      case "steinar" -> T.tr("§dThe Court has been sent home. Steinar Unpaid sleeps with his head on the docket, a glass tile pinned under his page. Use him to read it.");
      case "hrodulf" -> T.tr("§dThe Pack has gone down the hill. Alpha Hrodulf sleeps on his own cairn with a glass tile under his hand. Kneel by him, and be very quiet.");
      case "oona" -> T.tr("§dThe circle's lamps burn low and blue. Oona Who Answers sleeps sitting up, with a glass tile in her lap. Use her to lift it.");
      case "dagan" -> T.tr("§dThe Pack is sent to hunt and has not come back. Dagan the Lean sleeps the sleep of the over-fed, with a glass tile tucked in his belt. Use him to lift it.");
      case "hesper" -> T.tr("§dThe wights stand rooted and still. Hesper Rootbound sleeps with her eyes closed under the bark, and a glass tile is held in the crook of a root. Use her to lift it.");
      case "bjarnulf" -> T.tr("§dThe hall has been sent to bed. Jarl Bjarnulf sleeps at the head of the board, and a glass tile lies in the dish before him. Use him to lift it.");
      case "aldric" -> T.tr("§dThe knights stand down. Grandmaster Aldric sleeps in the front pew with a book on his chest, and a glass tile is pressed between its pages. Use him to lift it.");
      case "dorcas" -> T.tr("§dThe Spotters sleep at their rails. Marshal Dorcas Reed sleeps sitting up, rifle across her knees, and a glass tile hangs from the chain at her belt. Use her to lift it.");
      case "quell" -> T.tr("§dThe Arcanum sleeps over its desks. Magister Quell dozes at the examination table, and a glass tile lies under the sheet he never finished marking. Use him to lift it.");
      case "lamb" -> T.tr("§dThe Lookouts sleep in their chairs. Mister Lamb sleeps with his cap over his eyes, and a glass tile is pinned under the whistle at his throat. Use him to lift it.");
      default -> T.tr("§dThe Court has been sent home. Countess Maren sleeps in her chair with a glass tile in her open hand. Use her to lift it.");
    };
  }

  /** The siege begins: who stands with the Elder, and what that does. */
  static Component court(Seat.Spec s, String names) {
    return switch (s.slug()) {
      case "rada" -> T.tr("§cThe Pale Court stands over the cellar: %s. While they live she will not stay above the floor, and every one who falls lengthens her time in the light.", names);
      case "naamah" -> T.tr("§cThe Lilin Court takes the lecterns: %s. Every reader who stands adds a ring to her sentence.", names);
      case "steinar" -> T.tr("§cThe Cinder Court takes the bench: %s. Their weight turns away every small blow.", names);
      case "hrodulf" -> T.tr("§cThe Pack of Frostfang stands with him: %s. Nothing touches an alpha from behind, and they guard the front.", names);
      case "oona" -> T.tr("§cThe hounds of the circle rise: %s. The longer they stand, the longer her moon stays veiled.", names);
      case "dagan" -> T.tr("§cThe Hunt of the Ashen Pack comes in behind him: %s. He has not fed, and he is looking at you.", names);
      case "hesper" -> T.tr("§cThe Root-wights of the grove rise: %s. Each one that stands is a heart a second to her.", names);
      case "bjarnulf" -> T.tr("§cThe Bjorn hearth-guard take the doors: %s. The fire answers only those who come to it.", names);
      case "aldric" -> T.tr("§cThe knights of the Dawn Order close the chapel: %s. Each blow of yours is read before it lands.", names);
      case "dorcas" -> T.tr("§cThe Spotters take the rails: %s. Every one that stands shortens her reload.", names);
      case "quell" -> T.tr("§cThe magisters of the Arcanum rise at their desks: %s. The rings learn what you strike with.", names);
      case "lamb" -> T.tr("§cThe Lookouts take the doors: %s. While they stand, a quick flurry is a loud one.", names);
      default -> T.tr("§cThe Court of Vesper stands with her: %s. Her ward holds while they live.", names);
    };
  }

  /** The siege begins and nobody is left to stand for the Elder. */
  static Component courtless(Seat.Spec s) {
    return switch (s.slug()) {
      case "rada" -> T.tr("§cThe cellar is empty of her kin. She has nobody to dig for her, and she must stay up in the light.");
      case "naamah" -> T.tr("§cThe lecterns stand empty. Her sentence has no readers, and it has no ring to hide in.");
      case "steinar" -> T.tr("§cThe bench is empty. Nothing turns your blows away.");
      case "hrodulf" -> T.tr("§cThe cairns are empty of his Pack. He has nobody at his flanks, and nothing to turn.");
      case "oona" -> T.tr("§cThe circle has no hounds. Her moon will not stay veiled for long.");
      case "dagan" -> T.tr("§cThe Hunt has not come. He is alone, and hungry, and quick.");
      case "hesper" -> T.tr("§cNo wight rises. She has nothing to feed her, and she cannot move.");
      case "bjarnulf" -> T.tr("§cThe hall is empty of guards. The fire has nobody to answer for.");
      case "aldric" -> T.tr("§cNo knight answers. The chapel is quiet, and there is nobody to read for him but himself.");
      case "dorcas" -> T.tr("§cNo Spotter stands at the rails. She reloads slowly and sees only what she aims at.");
      case "quell" -> T.tr("§cNo magister rises. He teaches alone, and a lesson alone is a slow one.");
      case "lamb" -> T.tr("§cNo Lookout stirs. Nobody counts your blows but him.");
      default -> T.tr("§cThe House has no one left to stand for her.");
    };
  }

  /** The alarm ran out: she wakes and her hand is empty. */
  static Component rouse(Seat.Spec s) {
    return switch (s.slug()) {
      case "rada" -> T.tr("§cBaba Rada sits up in the dark, and her chest is bare.");
      case "naamah" -> T.tr("§cMother Naamah lifts her pen. Her palm is empty, and her sentence has been interrupted.");
      case "steinar" -> T.tr("§cSteinar Unpaid opens his eyes. The docket is balanced, and he is terrified.");
      case "hrodulf" -> T.tr("§cAlpha Hrodulf lifts his head from the cairn, and his hand is empty.");
      case "oona" -> T.tr("§cOona Who Answers opens her eyes inside the circle, and her lap is bare.");
      case "dagan" -> T.tr("§cDagan the Lean sits up. He pats his belt once, and he does not look surprised.");
      case "hesper" -> T.tr("§cHesper Rootbound opens her eyes. The root is open, and nothing is in it.");
      case "bjarnulf" -> T.tr("§cJarl Bjarnulf wakes at the head of his board, and the dish before him is empty.");
      case "aldric" -> T.tr("§cGrandmaster Aldric wakes in his pew. The book on his chest is open at a page he has not read twice.");
      case "dorcas" -> T.tr("§cMarshal Dorcas Reed wakes with her hand already on the lever. Her belt is lighter by one glass tile.");
      case "quell" -> T.tr("§cMagister Quell wakes with his chalk in his hand. The sheet under it has a gap where the tile was.");
      case "lamb" -> T.tr("§cMister Lamb wakes and does not move. Under his cap, his eyes go to your hands, and then to your boots.");
      default -> T.tr("§cCountess Maren opens her eyes, and her hand is empty.");
    };
  }

  /** The Tessera is taken: the bell rings. */
  static Component bell(Seat.Spec s) {
    return switch (s.slug()) {
      case "rada" -> T.tr("§cThe hatch slams somewhere above you. Baba Rada will rise in ninety seconds, and she knows every board you stepped on.");
      case "naamah" -> T.tr("§cEvery page in the room turns at once. Mother Naamah will wake in ninety seconds, and she will know the word you chose.");
      case "steinar" -> T.tr("§cA gavel falls once, in the dark. Steinar Unpaid will wake in ninety seconds, and he will find his debt paid.");
      case "hrodulf" -> T.tr("§cA horn is blown once from the ridge. Alpha Hrodulf will wake in ninety seconds, and he knows the smell of the hand that was in the cairn.");
      case "oona" -> T.tr("§cEvery lamp in the circle gutters at once. Oona Who Answers will wake in ninety seconds, and she will know the voice you did not use.");
      case "dagan" -> T.tr("§cA hound begins to howl far off in the warren. Dagan the Lean will wake in ninety seconds, and your trail is a thing he can eat.");
      case "hesper" -> T.tr("§cThe whole grove leans, once, and settles. Hesper Rootbound will wake in ninety seconds, and every root remembers the step you took.");
      case "bjarnulf" -> T.tr("§cThe great horn sounds in the rafters. Jarl Bjarnulf will wake in ninety seconds, and the doors of his hold will be shut.");
      case "aldric" -> T.tr("§cThe chapel bell rings itself, once. Grandmaster Aldric will wake in ninety seconds, and the knights will be at the doors.");
      case "dorcas" -> T.tr("§cA rifle shot rings off the watch tower, a long way up. Marshal Dorcas Reed will wake in ninety seconds, and her Spotters will have the road.");
      case "quell" -> T.tr("§cThe rings of the orrery chime, all three, out of step. Magister Quell will wake in ninety seconds, and he will have your measure.");
      case "lamb" -> T.tr("§cA single note, high and thin, from somewhere in the building. Mister Lamb will wake in ninety seconds, and he will know every step you took.");
      default -> T.tr("§cA bell begins to ring somewhere under the manor. Countess Maren will wake in ninety seconds, and she will know who was in the room.");
    };
  }

  /** One night's hunt of the Robbed Elder. */
  static Component hunt(Seat.Spec s, int left) {
    return switch (s.slug()) {
      case "rada" -> T.tr("§cBaba Rada has come up through the ground for what was taken. %s more nights before the cellar gives it up.", left);
      case "naamah" -> T.tr("§cMother Naamah has found you by the word you chose. %s more nights before she lets the sentence rest.", left);
      case "steinar" -> T.tr("§cSteinar Unpaid has come to be paid, and he cannot bear to be. %s more nights before he gives up the case.", left);
      case "hrodulf" -> T.tr("§cAlpha Hrodulf has come down from the ridge for what was taken. %s more nights before the Pack gives it up.", left);
      case "oona" -> T.tr("§cOona Who Answers has found you by the dark of the moon. %s more nights before she lets the circle close.", left);
      case "dagan" -> T.tr("§cDagan the Lean has come out of the warren for what was taken. %s more nights before the Pack calls him in.", left);
      case "hesper" -> T.tr("§cHesper Rootbound has sent a root to find you. %s more nights before the grove lets it go.", left);
      case "bjarnulf" -> T.tr("§cJarl Bjarnulf has come for what was taken. %s more nights before the Hold gives it up.", left);
      case "aldric" -> T.tr("§cGrandmaster Aldric has sent a knight to find you. %s more nights before the Order gives it up.", left);
      case "dorcas" -> T.tr("§cMarshal Dorcas Reed has put your name on the board outside her office. %s more nights before she takes it down.", left);
      case "quell" -> T.tr("§cMagister Quell has set you as the next problem. %s more nights before the Arcanum moves on.", left);
      case "lamb" -> T.tr("§cMister Lamb has taken the contract for what was taken. %s more nights before he lets it lie.", left);
      default -> T.tr("§cCountess Maren has come for what was taken. %s more nights before the House gives it up.", left);
    };
  }

  /** The last night of that hunt. */
  static Component huntLast(Seat.Spec s) {
    return switch (s.slug()) {
      case "rada" -> T.tr("§cBaba Rada comes up for the last time. The cellar has nothing more to send.");
      case "naamah" -> T.tr("§cMother Naamah comes for the last time. The sentence is closed without its verb.");
      case "steinar" -> T.tr("§cSteinar Unpaid comes for the last time. The case is struck from the docket.");
      case "hrodulf" -> T.tr("§cAlpha Hrodulf comes for the last time. The Pack has nothing more to send.");
      case "oona" -> T.tr("§cOona Who Answers comes for the last time. The circle is closed without its answer.");
      case "dagan" -> T.tr("§cDagan the Lean comes for the last time. The Hunt is called in, and he goes without being fed.");
      case "hesper" -> T.tr("§cHesper Rootbound sends her last root. The grove is still.");
      case "bjarnulf" -> T.tr("§cJarl Bjarnulf comes for the last time. The Hold has nothing more to send.");
      case "aldric" -> T.tr("§cGrandmaster Aldric sends his last knight. The Order has nothing more to read.");
      case "dorcas" -> T.tr("§cMarshal Dorcas Reed rides out herself, the last of her posse. The board outside is blank.");
      case "quell" -> T.tr("§cMagister Quell sends the last of his students. The problem is struck from the register.");
      case "lamb" -> T.tr("§cMister Lamb comes himself, on the last night. Nobody will be sent after you after this.");
      default -> T.tr("§cCountess Maren comes for the last time. The House has nothing more to send.");
    };
  }

  /** Who the Seat is quiet for. */
  static Component silence(Seat.Spec s, int why) {
    return switch (s.slug()) {
      case "rada" -> why == 0 ? T.tr("§7The hatch will not turn. The cellar is for those of the blood.") : why == 1 ? T.tr("§7The hatch will not turn. Baba Rada receives no one below Blood Level %s.", s.gate()) : T.tr("§7The hatch will not turn. You hold what Baba Rada had to give.");
      case "naamah" -> why == 0 ? T.tr("§7The lectern stays dark. The Scriptorium is for those of the blood.") : why == 1 ? T.tr("§7The lectern stays dark. Mother Naamah receives no one below Blood Level %s.", s.gate()) : T.tr("§7The lectern stays dark. You hold what Mother Naamah had to give.");
      case "steinar" -> why == 0 ? T.tr("§7The court is not sitting. The docket is for those of the blood.") : why == 1 ? T.tr("§7The court is not sitting. Steinar Unpaid hears no one below Blood Level %s.", s.gate()) : T.tr("§7The court is not sitting. You hold what Steinar Unpaid had to give.");
      case "hrodulf" -> why == 0 ? T.tr("§7The cairns are quiet. This hill is for those of the blood.") : why == 1 ? T.tr("§7Alpha Hrodulf sees no one below Blood Level %s.", s.gate()) : T.tr("§7You hold what Alpha Hrodulf had to give.");
      case "oona" -> why == 0 ? T.tr("§7The circle is dark. Her lamps are lit only for those of the blood.") : why == 1 ? T.tr("§7Oona Who Answers answers no one below Blood Level %s.", s.gate()) : T.tr("§7You hold what Oona Who Answers had to give.");
      case "dagan" -> why == 0 ? T.tr("§7The warren is shut. Dagan the Lean hunts only with those of the blood.") : why == 1 ? T.tr("§7Dagan the Lean eats with no one below Blood Level %s.", s.gate()) : T.tr("§7You hold what Dagan the Lean had to give.");
      case "hesper" -> why == 0 ? T.tr("§7The grove does not part. Hesper Rootbound is for those of the blood.") : why == 1 ? T.tr("§7Hesper Rootbound does not stir for anyone below Blood Level %s.", s.gate()) : T.tr("§7You hold what Hesper Rootbound had to give.");
      case "bjarnulf" -> why == 0 ? T.tr("§7The doors of the hall are barred. The hearth is for those of the blood.") : why == 1 ? T.tr("§7Jarl Bjarnulf feasts no one below Blood Level %s.", s.gate()) : T.tr("§7You hold what Jarl Bjarnulf had to give.");
      case "aldric" -> why == 0 ? T.tr("§7The chapel doors are shut. The Order is for those of the blood.") : why == 1 ? T.tr("§7Grandmaster Aldric reads no one below Blood Level %s.", s.gate()) : T.tr("§7You hold what Grandmaster Aldric had to give.");
      case "dorcas" -> why == 0 ? T.tr("§7The watch tower is shuttered. The Gunwardens are for those of the blood.") : why == 1 ? T.tr("§7Marshal Dorcas Reed deputises no one below Blood Level %s.", s.gate()) : T.tr("§7You hold what Marshal Dorcas Reed had to give.");
      case "quell" -> why == 0 ? T.tr("§7The Arcanum does not admit you. It is for those of the blood.") : why == 1 ? T.tr("§7Magister Quell examines no one below Blood Level %s.", s.gate()) : T.tr("§7You hold what Magister Quell had to give.");
      case "lamb" -> why == 0 ? T.tr("§7Nobody answers the door. The Nightblades are for those of the blood.") : why == 1 ? T.tr("§7Mister Lamb meets no one below Blood Level %s.", s.gate()) : T.tr("§7You hold what Mister Lamb had to give.");
      default -> why == 0 ? T.tr("§7Vesper Manor is quiet. This house is for those of the blood.") : why == 1 ? T.tr("§7Vesper Manor is quiet. The Countess receives no one below Blood Level %s.", s.gate()) : T.tr("§7Vesper Manor is quiet. You hold what the Countess had to give.");
    };
  }

  /** The Elder falls in her own Seat (Dread#die). */
  static Component fellAtSeat(Seat.Spec s) {
    return switch (s.slug()) {
      case "rada" -> T.tr("§6Baba Rada falls in her own cellar. The Pale chart will remember whose hand it was.");
      case "naamah" -> T.tr("§6Mother Naamah falls over her own page. The Lilin chart will remember whose hand it was.");
      case "steinar" -> T.tr("§6Steinar Unpaid falls at his own bench. The Cinder chart will remember whose hand it was.");
      case "hrodulf" -> T.tr("§6Alpha Hrodulf falls among his own cairns. The Frostfang chart will remember whose hand it was.");
      case "oona" -> T.tr("§6Oona Who Answers falls inside her own circle. The lamps go out one by one, and nobody answers.");
      case "dagan" -> T.tr("§6Dagan the Lean falls in his own warren. The Ashen chart will remember whose hand it was.");
      case "hesper" -> T.tr("§6Hesper Rootbound falls in her own grove. The roots let go of the ground, one by one.");
      case "bjarnulf" -> T.tr("§6Jarl Bjarnulf falls at his own board. The chart of Bjornheim will remember whose hand it was.");
      case "aldric" -> T.tr("§6Grandmaster Aldric falls in the pew he built. The chart of the Dawn Order will remember whose hand it was.");
      case "dorcas" -> T.tr("§6Marshal Dorcas Reed falls on her own watch tower. The last Spotter takes off his hat, and nobody fires.");
      case "quell" -> T.tr("§6Magister Quell falls across his own examination table. The Penitent chart will remember whose hand it was, and the rings go out.");
      case "lamb" -> T.tr("§6Mister Lamb falls in the corridor. Nobody heard it, and that was how he would have wanted it.");
      default -> T.tr("§6Countess Maren falls in her own House. The chart of Vesper will remember whose hand it was.");
    };
  }

  /** The Elder falls in the Field (a rite or a night hunt). */
  static Component fellInField(Seat.Spec s, Component clan) {
    return switch (s.slug()) {
      case "rada" -> T.tr("§6Baba Rada falls. %s will not forget who called her up.", clan);
      case "naamah" -> T.tr("§6Mother Naamah falls. %s will not forget who called her out.", clan);
      case "steinar" -> T.tr("§6Steinar Unpaid falls. %s will not forget who called him here.", clan);
      case "hrodulf" -> T.tr("§6Alpha Hrodulf falls. %s will not forget who called him here.", clan);
      case "oona" -> T.tr("§6Oona Who Answers falls. The moon will not forget who called her out.");
      case "dagan" -> T.tr("§6Dagan the Lean falls. %s will not forget who called him out.", clan);
      case "hesper" -> T.tr("§6Hesper Rootbound falls. The grove will not forget who called her out.");
      case "bjarnulf" -> T.tr("§6Jarl Bjarnulf falls. %s will not forget who called him here.", clan);
      case "aldric" -> T.tr("§6Grandmaster Aldric falls. %s will not forget who called him out.", clan);
      case "dorcas" -> T.tr("§6Marshal Dorcas Reed falls. The lodge of the Gunwardens will not forget who called her out.");
      case "quell" -> T.tr("§6Magister Quell falls. %s will not forget who called him out.", clan);
      case "lamb" -> T.tr("§6Mister Lamb falls. The lodge of the Nightblades will not forget who called him out.");
      default -> T.tr("§6Countess Maren falls. %s will not forget who called her here.", clan);
    };
  }

  /** A line under a bond: stage reached. */
  static Component bond(Seat.Spec s, int stage) {
    return T.tr("§dBond with %s • stage %s of 3", T.tr(s.name()), stage);
  }
}
