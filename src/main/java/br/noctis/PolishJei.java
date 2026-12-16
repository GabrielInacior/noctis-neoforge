package br.noctis;

import mezz.jei.api.registration.IRecipeRegistration;

/** JEI notes for the polish systems: where to get the stations and what each one does. */
final class PolishJei {
  static void info(IRecipeRegistration r) {
    NoctisJei.info(r, "runeforge", T.n("Right-click to open. Socket a rune into gear, take one out for an Ichor, swap one for another, or merge three runes of one quality into the next (Cracked to Plain is free; Plain to Flawless to Radiant costs an Ichor). Gear holds one to three sockets by tier."));
    NoctisJei.info(r, "sanguine_anvil", T.n("Right-click to open. Pays Blood Vials and Ichor to write a Noctis enchantment onto gear: level I opens at Blood Level 8, II at 18, III at 28, IV at 40 and V at 50."));
    NoctisJei.info(r, "blood_cauldron", T.n("Stores up to three Blood Vials for brewing. Redstone reads the level."));
    NoctisJei.info(r, "antivenom_vial", T.n("Cures Silver Poison and Bleeding. Rosewater cures Garlic Burn and a Feverfew Tincture cures Blood Fever and Moon Madness."));
    NoctisJei.info(r, "alchemist_satchel", T.n("Carries nine bottles, brews and vials. Use it to open it."));
    for (var piece : Accessories.NEW)
      NoctisJei.info(r, piece.id(), T.n("An accessory. Use it to attune it to a free slot of its kind, or sneak and use to open the Accessories screen (Y). Needs the Blood Level and pact shown on its tooltip."));
  }
}
