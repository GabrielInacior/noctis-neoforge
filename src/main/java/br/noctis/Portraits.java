package br.noctis;

import net.minecraft.client.gui.GuiGraphicsExtractor;
import net.minecraft.client.renderer.RenderPipelines;
import net.minecraft.network.chat.Component;
import net.minecraft.network.chat.contents.TranslatableContents;
import net.minecraft.resources.Identifier;

/**
 * The painted busts of speakers who have no body in the world (story voices, haunts, people met in a scene). The pictures are in
 * textures/gui/portraits.png, made by tools/ui_portraits.py (run by tools/ui_kit.py) in the order of this table; the cell after
 * the last one is a hooded stranger, so a frame is never empty.
 */
final class Portraits {
  private static final Identifier SHEET = Identifier.fromNamespaceAndPath("noctis", "textures/gui/portraits.png");
  static final int W = 40, H = 48, COLS = 8;
  private static final String[][] TABLE = {
    {"wenna", "Wenna Sallow, Lamp-Warden"},
    {"steward", "Varo, Steward of the Cradle"},
    {"well_witness", "A Woman from the Well"},
    {"ferryman", "The Ferryman"},
    {"echo", "The Echo of the Hall"},
    {"hallam", "Hallam Wick, Lampwright"},
    {"isbet", "Isbet Corrow, the Fourteenth"},
    {"odile", "Odile Pryce, Chancery Clerk"},
    {"wilf", "Private Wilf Ashby"},
    {"tansy", "Tansy, Page of the Thorn Court"},
    {"seraphine", "Prince Seraphine Black"},
    {"edmund", "Edmund Pike, Lamplighter"},
    {"scribe", "Ambrose Pennington"},
    {"drunk", "Old Barnaby Fitch"},
    {"witness_market", "Marged Pike, Fishwife"},
    {"witness_priest", "Father Lucan Frye"},
    {"witness_child", "Posy Amberly"},
    {"anselm", "Quartermaster Anselm Draycott"},
    {"aud", "Aud Winterwort"},
    {"beatrix", "Captain Beatrix Hale"},
    {"bellamy", "Bellamy Crowe"},
    {"brenna", "Brenna Coldpaw"},
    {"calliope", "Calliope Rook"},
    {"cassian", "Cassian Thorne"},
    {"cecily", "Sister Cecily Fenn"},
    {"cormac", "Cormac Embers"},
    {"edric", "Sergeant Edric Marsh"},
    {"eirik", "Eirik Honeybeard"},
    {"fenrik", "Fenrik"},
    {"fenwick", "Fenwick Thistledown"},
    {"gideon", "Brother Gideon Kestrel"},
    {"gunnhild", "Gunnhild Oathsinger"},
    {"helena", "Inquisitor Helena Voss"},
    {"hrodulf", "Hrodulf"},
    {"hush", "Hush"},
    {"isaure", "Isaure Quill"},
    {"isidor", "Isidor Vell"},
    {"kethra", "Kethra Ashfall"},
    {"lucan", "Lucan Ravenscar"},
    {"maelis", "Maelis Dusk"},
    {"orsolya", "Dowager Orsolya"},
    {"ottoline", "Ottoline Vane"},
    {"pell", "Pell the Chandler"},
    {"ragnvald", "Jarl Ragnvald Bearclaw"},
    {"roland", "Brother Roland the Scourged"},
    {"sabine", "Mother Sabine"},
    {"sigrun", "Sigrun Redmaw"},
    {"skarn", "Skarn the Unfed"},
    {"tallow", "Rag-and-Bone Tallow"},
    {"thaddeus", "Thaddeus Mourne"},
    {"tomas", "Tomas Calloway"},
    {"ulf", "Ulf Tally-Stick"},
    {"ulfgar", "Ulfgar Frostjaw"},
    {"verbena", "Lady Verbena"},
    {"maren", "Countess Maren"},
    {"rada", "Baba Rada"},
    {"naamah", "Mother Naamah"},
    {"steinar", "Steinar Unpaid"},
    {"oona", "Oona Who Answers"},
    {"dagan", "Dagan the Lean"},
    {"hesper", "Hesper Rootbound"},
    {"aldric", "Grandmaster Aldric"},
    {"dorcas", "Marshal Dorcas Reed"},
    {"quell", "Magister Quell"},
    {"lamb", "Mister Lamb"},
    {"bjarnulf", "Jarl Bjarnulf"},
    {"double", "Your Double"},
    {"mothkeeper", "The Moth-Keeper"},
    {"stag", "The Silver Stag"},
  };

  /** The cell of the person this name belongs to: by the story's name key, else by the English name; else the stranger. */
  static int cell(Component name) {
    String slug = "", english = name.getString();
    if (name.getContents() instanceof TranslatableContents t) {
      if (t.getKey().startsWith("noctis.story.name.")) slug = t.getKey().substring("noctis.story.name.".length());
      if (t.getFallback() != null) english = t.getFallback();
    }
    for (int i = 0; i < TABLE.length; i++) if (TABLE[i][0].equals(slug)) return i;
    for (int i = 0; i < TABLE.length; i++) if (TABLE[i][1].equals(english)) return i;
    return TABLE.length;
  }

  /** Draws the bust as large as whole pixels allow, standing on the bottom edge of the box. */
  static void draw(GuiGraphicsExtractor g, Component name, int x, int y, int w, int h) {
    int cell = cell(name), k = Math.max(1, Math.min(w / W, h / H));
    g.blit(RenderPipelines.GUI_TEXTURED, SHEET, x + (w - W * k) / 2, y + h - H * k, cell % COLS * W, cell / COLS * H, W * k, H * k, W, H, W * COLS, H * ((TABLE.length + COLS) / COLS));
  }
}
