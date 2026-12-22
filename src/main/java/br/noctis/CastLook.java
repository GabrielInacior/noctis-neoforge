package br.noctis;

import br.noctis.NemesisLook.Body;
import br.noctis.NemesisLook.Grip;
import br.noctis.NemesisLook.Piece;
import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

/**
 * The bodies of the named voices of the story (docs/NEMESIS.md section 13.5): Wenna Sallow and the residents who take a name
 * ({@code Dialogue.RESIDENTS}), each composed from the parts of the Nemesis bodies after what the scripts say of them
 * ({@code tools/dialogue_src}). The name carries the slug in its insertion, so the client needs no payload. Common side.
 */
final class CastLook {
  private CastLook() {}

  static final String INSERT = "noctis.cast:";

  private static final Map<String, Body> VOICES = new LinkedHashMap<>();

  /** {@code parts} is a list of part names; "bone=part" puts a part on another bone (a sword on the back). */
  private static void voice(String slug, int build, Grip grip, float height, String parts) {
    var pieces = new ArrayList<Piece>();
    for (String p : parts.split(" ")) {
      int eq = p.indexOf('=');
      String bone = eq < 0 ? null : p.substring(0, eq), name = eq < 0 ? p : p.substring(eq + 1);
      if (name.startsWith("kit.")) name = name + "." + build;
      pieces.add(new Piece(name, bone, 0, 0, 0));
    }
    VOICES.put(slug, new Body(-1, build, grip, List.copyOf(pieces), height));
  }

  static {
    var idle = Grip.IDLE;
    var pole = Grip.POLE;
    // the first night: an old, very tired warden of the road lamps, with her lamp, her keys and her brother's sword
    voice("wenna", 0, pole, .97f, "torso.2.5.0 head.h.3.2.f prop.wrinkles prop.tired hair.long.6 hair.locks.6 hat.hood.6 prop.shawl prop.lantern back=weapon.2.3 item.keys");
    // House Vesper
    voice("bellamy", 2, idle, 1.0f, "torso.0.2.2 head.v.2.0.m hair.swept.1 hat.capotain prop.bottle item.vial item.purse");
    voice("lucan", 1, idle, 1.03f, "torso.0.4.1 head.v.0.1.m hair.swept.6 beard.stubble.6 prop.tired prop.cup cape.0.0");
    voice("calliope", 0, idle, .98f, "torso.0.2.0 head.v.1.1.f hair.topknot.0 hair.locks.0 prop.spectacles prop.book item.letters");
    voice("ottoline", 0, idle, 1.02f, "torso.0.5.0 head.v.1.1.f hair.topknot.7 hair.locks.7 hat.circlet item.keys item.letters prop.book");
    // Frostfang, in human shape
    voice("ulf", 1, idle, .99f, "torso.1.2.1 head.h.0.3.m hair.cropped.2 ears.2 beard.short.2 prop.tally item.purse");
    voice("sigrun", 1, idle, 1.02f, "torso.1.3.1 head.h.1.3.f hair.wild.5 hair.locks.5 ears.5 scar.face item.redjaw kit.smith prop.hammer");
    voice("aud", 0, idle, .97f, "torso.1.1.0 head.h.3.0.f hair.braids.4 hair.locks.4 ears.4 kit.apron prop.herbs item.vial prop.tired");
    voice("brenna", 0, pole, 1.03f, "torso.1.4.0 head.h.0.1.f hair.long.6 hair.locks.6 ears.6 cape.1.0 prop.staff");
    // the Dawn Order
    voice("anselm", 2, idle, .99f, "torso.2.3.2 head.h.0.0.m hair.cropped.6 beard.short.6 prop.spectacles prop.book item.keys item.purse");
    voice("edric", 2, pole, 1.03f, "torso.2.3.2 head.h.1.3.m hat.coif beard.short.1 scar.brow scar.hand prop.staff kit.smith");
    voice("cecily", 0, idle, .97f, "torso.2.2.0 head.h.3.0.f prop.kerchief hair.locks.3 kit.apron prop.flask item.vial");
    voice("helena", 0, idle, 1.03f, "torso.2.5.0 head.h.0.1.f hair.tail.0 hair.locks.0 hat.widebrim prop.cup item.prayer");
    voice("beatrix", 0, idle, 1.02f, "torso.2.4.0 head.h.1.0.f hair.tail.2 hair.locks.2 cape.2.0 weapon.2.3 scar.face");
    // the Court of Thorns
    voice("isaure", 0, idle, .97f, "torso.3.2.0 head.v.2.0.f hair.tail.1 hair.locks.1 kit.smith prop.hammer prop.thorns");
    voice("fenwick", 0, idle, 1.02f, "torso.3.3.0 head.v.0.0.m hair.wild.4 kit.apron prop.flask item.vial");
    voice("verbena", 0, idle, 1.01f, "torso.3.5.0 head.v.1.0.f hair.long.5 hair.locks.5 hat.circlet prop.petals prop.cup cape.3.1");
    // the Pale Dynasty
    voice("thaddeus", 1, idle, .99f, "torso.4.2.1 head.v.0.2.m hair.long.7 hat.hood.4 prop.slate item.purse");
    voice("isidor", 1, idle, 1.0f, "torso.4.2.1 head.v.0.3.m hair.cropped.6 beard.short.6 kit.smith scar.hand prop.hammer prop.tired");
    voice("orsolya", 0, pole, 1.02f, "torso.4.5.0 head.v.0.2.f hair.topknot.7 hair.locks.7 prop.wrinkles hat.circlet cape.4.1 prop.staff");
    // the Cinder Pact
    voice("pell", 0, idle, .97f, "torso.5.1.0 head.v.3.0.m hair.cropped.3 kit.apron prop.candle prop.tired");
    voice("kethra", 1, idle, 1.0f, "torso.5.3.1 head.v.3.3.f hair.braids.0 hair.locks.0 prop.ash kit.smith prop.hammer");
    voice("cormac", 1, idle, 1.0f, "torso.5.2.1 head.v.2.2.m hair.long.1 beard.short.1 prop.ash prop.spectacles prop.ashbook");
    // the Ashen Pack
    voice("tallow", 1, idle, .96f, "torso.6.1.1 head.h.2.2.m hair.wild.2 ears.2 beard.stubble.2 hat.widebrim cape.taken prop.sack prop.bone");
    voice("hush", 0, idle, .97f, "torso.6.2.0 head.h.0.2.f hat.hood.6 ears.6 hair.locks.6 kit.ambusher prop.slate");
    voice("skarn", 0, idle, 1.05f, "torso.6.4.0 head.h.0.2.m hair.long.0 ears.0 cape.6.0 prop.bone prop.tired scar.neck");
    // the Penitent Order
    voice("roland", 2, idle, 1.02f, "torso.7.3.2 head.h.1.3.m beard.short.0 scar.brow scar.chest kit.smith weapon.2.9");
    voice("gideon", 1, idle, 1.0f, "torso.7.2.1 head.h.0.0.m hat.hood.7 beard.short.6 prop.ashbook item.book item.prayer");
    voice("sabine", 0, idle, .99f, "torso.7.5.0 head.h.3.0.f prop.wimple prop.wrinkles item.prayer");
    // Bjornheim Hold
    voice("eirik", 2, idle, 1.0f, "torso.8.2.2 head.h.0.3.m hair.long.4 ears.4 beard.long.4 kit.apron prop.tankard");
    voice("gunnhild", 0, idle, 1.01f, "torso.8.3.0 head.h.0.0.f hair.braids.3 hair.locks.3 ears.3 cape.8.0 prop.horn");
    voice("ragnvald", 2, idle, 1.05f, "torso.8.6.2 head.h.1.3.m hair.long.2 ears.2 beard.braided.2 hat.ironcap cape.8.1 weapon.1.0");
  }

  static java.util.Set<String> voices() {
    return VOICES.keySet();
  }

  /** The body of a named voice, or null. */
  static Body body(String slug) {
    return slug == null ? null : VOICES.get(slug);
  }

  /** The slug a name carries, or null. */
  static String slug(net.minecraft.network.chat.Component name) {
    var ins = name == null ? null : name.getStyle().getInsertion();
    return ins != null && ins.startsWith(INSERT) ? ins.substring(INSERT.length()) : null;
  }
}
