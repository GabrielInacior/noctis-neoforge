"""Round eleven (2): the 13 grand chandelier and 13 oath altar item icons, one silhouette per faction instead of three shared forms.

Before this the icons were three chandelier shapes and three altar shapes dealt out over 13 factions (arcanum, gunwarden, dawn and thornhide all drew the
same cross bar), so only the palette told them apart.  Each faction now has a form that says what the faction is (the placed blocks keep their one
ring model; the icon is the inventory picture):

  chandeliers   arcanum   hoop with a hanging crystal              bjorn     antler rack                          bloodmaw   bone wheel with hide strips
                dawn      sunburst of rays                         draugr    iron cage with a red candle          frost      ring with long icicles
                gunwarden cog wheel                                lilin     crescent cradle                      moonhowl   three claws
                nightblade crossed daggers                         strigoi   spine and ribs with a skull          thornhide  briar wreath
                vesper    stepped church candelabra
  altars        arcanum   pedestal with a floating crystal         bjorn     low hearthstone with a gold bowl      bloodmaw   bone tripod brazier
                dawn      pillar with a sun disc                   draugr    sarcophagus with a red flame          frost      ice crystal cluster
                gunwarden riveted drum                             lilin     goblet on a stem                      moonhowl   monolith with a crescent
                nightblade dagger driven into a slab               strigoi   skull on a plinth                     thornhide  hollow stump
                vesper    draped altar with a chalice

Keys: L M D metal light mid dark; f flame, F flame core; w v wax light and shade; g gem (the flame colour), G gem light; S s stone light and dark;
t stone mid; B bone light, b bone shade; c cloth, C cloth shade; the outline outside the body is the darkest neighbour times a factor.

    python tools/tex11_lights.py [--out DIR]
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np

import tex7_draw as D
import tex8_lib as L

FAC = {  # metal light, metal mid, metal dark, flame / gem
    "arcanum": ("d8d0b4", "a29a84", "6a6454", "22c3b5"), "bjorn": ("e8bc5c", "c0903f", "86652c", "2f6bb8"), "bloodmaw": ("b09a80", "88745e", "5f5142", "e0661c"),
    "dawn": ("e8e4d8", "a9a497", "7a766b", "f5c542"), "draugr": ("7a7c88", "4f5058", "37383e", "d8321e"), "frost": ("b8c8dc", "8390a2", "5c6571", "5fc6ff"),
    "gunwarden": ("c4a05a", "8c7440", "5a4a2c", "e8962a"), "lilin": ("9a98b8", "6b6a82", "4b4a5b", "a24cf0"), "moonhowl": ("d4d8ec", "9a9cb4", "666878", "b9c8ff"),
    "nightblade": ("c8384c", "8a1c2c", "551019", "7a6af0"), "strigoi": ("b8b498", "848068", "58563e", "8fd44a"), "thornhide": ("a88850", "786037", "544326", "6ad43a"),
    "vesper": ("c49448", "8a6a34", "5a421f", "ff3a4c"),
}
STONE = ("a09ca6", "74707c", "4c4856")


def pal(f):
    lt, md, dk, fl = FAC[f]
    fr = D.hexrgb(fl)
    core = tuple(int(v) for v in np.clip(fr + (255 - fr) * .72, 0, 255))
    gl = tuple(int(v) for v in np.clip(fr + (255 - fr) * .45, 0, 255))
    p = {"L": lt, "M": md, "D": dk, "f": fl, "F": core, "g": fl, "G": gl, "w": "#fff2cf", "v": "#cfc0a0",
         "S": STONE[0], "t": STONE[1], "s": STONE[2], "B": "#e8e0c8", "b": "#a89c80", "c": "#8a2a30", "C": "#5a1a20"}
    return p


CH = {}   # faction -> 16 rows
AL = {}

# ------------------------------------------------------------------------------------------------------------------------------- chandeliers
CH["arcanum"] = [
    "..f.........f...",
    "..w....DM...w...",
    "..v...MD....v...",
    "..MLLLLMLLLLM...",
    ".MD..MD..MD..DM.",
    ".LD.......M..DL.",
    ".LM...M.D....ML.",
    ".LD....gg....DL.",
    ".MD...gGGg...DM.",
    "..ML...gg...LM..",
    "...MLL..M.LLM...",
    ".....DMMLMD.....",
    "........g.......",
    "........G.......",
    "................",
    "................"]
CH["bjorn"] = [
    "..f.f..DD..f.f..",
    "..w.w..MD..w.w..",
    "..v.v..DM..v.v..",
    "..M.M..MD..M.M..",
    "..LM...DM...ML..",
    "..LM..MD.D..ML..",
    "...LM.LM.MLML...",
    "...MLLMLLLLML...",
    "....DMLLLLMD....",
    "......DMMD......",
    ".......MD.......",
    "......DMMD......",
    ".......LM.......",
    "........D.......",
    "................",
    "................"]
CH["bloodmaw"] = [
    "......f..f......",
    "......w..w......",
    "...MD.v..v.DM...",
    "..LMMLLLLLLMML..",
    ".LD.M..M.M..DL..",
    ".LMDM.MDM.MDML..",
    ".LD.M..M.M..DL..",
    "..MLMLLLLLLMM...",
    "...DM.DMMD.MD...",
    "....BM.MD.MB....",
    "...BbM.DM.MbB...",
    "...Bb..MD..bB...",
    "...b...BB...b...",
    "...............b",
    "................",
    "................"]
CH["dawn"] = [
    "......L.L.......",
    "..L....LM....L..",
    "...L..LMML..L...",
    "L...L.MMFMM.L..L",
    ".LL..MMffFMM.LL.",
    "...LMMffFffMML..",
    "LLLMMfFFFFfMMLLL",
    "...LMMffFffMML..",
    ".LL..MMffFMM.LL.",
    "L...L.MMFMM.L..L",
    "...L..LMMDL..L..",
    "..L....LD.....L.",
    "......L.D.L.....",
    "........D.......",
    "........D.......",
    "................"]
CH["draugr"] = [
    ".......DD.......",
    "........MD......",
    ".......DM.......",
    "....DDDDDDDD....",
    "....DLMDLMMD....",
    "....MD..f.MD....",
    "....LD..F.MD....",
    "....MD..w.DD....",
    "....LD..v.MD....",
    "....MD....DD....",
    "....DLMDLMMD....",
    "....DDDDDDDD....",
    ".....D.MD.D.....",
    "......D..D......",
    "................",
    "................"]
CH["frost"] = [
    "..f..f..f..f....",
    "..w..w..w..w....",
    ".LLLLLLLLLLLM...",
    ".LMDDMDDMDDML...",
    "..LD.MD.LD.M....",
    "..L..M..L..M....",
    "..M..D..M..D....",
    "..L..M..L.......",
    "..D..D..M.......",
    "..L.....D.......",
    "........L.......",
    "................",
    "................",
    "................",
    "................",
    "................"]
CH["gunwarden"] = [
    "......DD..DD....",
    ".......MD.......",
    "....L.LLLL.L....",
    "...LMLMMMMLML...",
    "..LMMMLLLLMMML..",
    ".LMMffMMMMffMML.",
    ".LMMfFMLLMFfMML.",
    "LLMMMMLMMLMMMMLL",
    "LMMMMMLMMLMMMMDL",
    ".LMMwMMMMMMwMDL.",
    ".LDMvMMLLMMvMDL.",
    "..LMMMMMMMMMDL..",
    "...LDMMMMMMDL...",
    "....L.DMMD.L....",
    "......DDDD......",
    "................"]
CH["lilin"] = [
    "................",
    ".......DD.......",
    "........MD......",
    ".......DM.......",
    "..L..MMMMMM..L..",
    "..MLLLMLLMLLLM..",
    "..f.LLM..MLL.f..",
    "..w..MD..DM..w..",
    "..v..DD..DD..v..",
    "...MLMD..DMLM...",
    "....DMLLLLMD....",
    "......DMMD......",
    "........g.......",
    "........G.......",
    "................",
    "................"]
CH["moonhowl"] = [
    ".......DD.......",
    "........MD......",
    ".......DM.......",
    "......MLLM......",
    "..f..LMDDML..f..",
    "..F.LM.DD.ML.F..",
    "..w.LD.MD..L.w..",
    "..v.LM.DM..ML.v.",
    "..LLMD.MD..DMLL.",
    "..MD...MD....DM.",
    "..D....ML.....D.",
    "......DMMD......",
    ".......LM.......",
    "........L.......",
    "................",
    "................"]
CH["nightblade"] = [
    "..f..........f..",
    "..F....DM....F..",
    "..w....MD....w..",
    "..LM..DM....ML..",
    "...LMLDM.MMLL...",
    "....LMMDMML.....",
    ".....MMLLM......",
    ".......LL.......",
    ".....MMLLM......",
    "....LMMDMML.....",
    "...LMLDM.MMLL...",
    "..LM..DM...MML..",
    "..D....M....DD..",
    ".......g........",
    ".......G........",
    "................"]
CH["strigoi"] = [
    ".......DM.......",
    "........MD......",
    "...f...DM...f...",
    "...F..BBBB..F...",
    "...B.BBbbBB.B...",
    "....BBBBBBBB....",
    "...B.BbBBbB.B...",
    "....BBBBBBBB....",
    "...b.BBbbBB.b...",
    "...f..bBBb..f...",
    "..BBBBBBBBBBB...",
    "..bb..BBBB..bb..",
    "......BDDB......",
    "......B.DB......",
    ".......bb.......",
    "................"]
CH["thornhide"] = [
    "......f...f.....",
    "......w...w.....",
    "..L..LvMDLv.L...",
    ".LM.MLLMMLLMLM..",
    "..MLMD..DM.DLM..",
    ".L.MD.....DM.L..",
    ".MD........DM...",
    ".L.MD......DM.L.",
    "..MD.M....M.DM..",
    ".LM.DLM..MLD.ML.",
    "..L.MDLLLLDM.L..",
    "....L.DMMD.M....",
    "........MD......",
    "........L.......",
    "................",
    "................"]
CH["vesper"] = [
    ".......f........",
    ".......w........",
    ".......v.DD.....",
    "......LLMD......",
    ".f..f..DM..f..f.",
    ".w..w..MD..w..w.",
    ".v..v.LLLM.v..v.",
    ".LLLLLMMMMLLLLM.",
    "...f...f...f....",
    "...w...w...w....",
    "..LLLLLLLLLLM...",
    "....D..MD..D....",
    "......LMMD......",
    ".......MD.......",
    "........g.......",
    "........G......."]

# ------------------------------------------------------------------------------------------------------------------------------- altars
AL["arcanum"] = [
    "................",
    ".......FG.......",
    "......FggG......",
    ".....FgGGgG.....",
    "......ggGg......",
    ".......gg.......",
    "........g.......",
    ".....SSSSSS.....",
    "....StttttsS....",
    ".....StttsD.....",
    "......StsD......",
    "......StsD......",
    "......StsD......",
    ".....SSttsD.....",
    "...SSStttttsDD..",
    "...StttttttttD.."]
AL["bjorn"] = [
    "................",
    "................",
    "................",
    "......g.g.......",
    ".....gGgGg......",
    "....LGggggL.....",
    "...LLMMMMMML....",
    "....LDDDDDD.....",
    "...SSSSSSSSSS...",
    "..StttttttttsD..",
    "..SttttttttttD..",
    "..StttMttMtttD..",
    "..StttMMtMMttD..",
    "..StttttttttsD..",
    "..SsssssssssDD..",
    "................"]
AL["bloodmaw"] = [
    "......f.f.......",
    ".....ffFfff.....",
    "....ffFFFffM....",
    ".....fFFFf......",
    "....LMMMMMML....",
    ".....DMMMMD.....",
    "...B..DMMD..B...",
    "...Bb.B.b.bB....",
    "....Bb.BbbB.....",
    "....Bb..bB.B....",
    ".....Bb.Bb.b....",
    ".....B...Bb.....",
    "....Bb...bB.....",
    "...Bb.....bB....",
    "..BBb.....bBB...",
    "................"]
CH_DUMMY = None
AL["dawn"] = [
    ".....L.LL.L.....",
    "..L...LFFL...L..",
    "...L.LFffFL.L...",
    "L...LFffffFL...L",
    "..L..LfFFfL..L..",
    "....L.LLLL.L....",
    "......SSSS......",
    ".....SttttD.....",
    ".....SttttD.....",
    ".....SttttD.....",
    "....SSttttDD....",
    "....StttttsD....",
    "...SSttMMttDD...",
    "..SStttttttsDD..",
    "..SttttttttttD..",
    "..SsssssssssDD.."]
AL["draugr"] = [
    "................",
    "...f..f..f......",
    "...F..F..F......",
    "..DMD.DMD.DMD...",
    "..MDM.MDM.MDM...",
    "..LDDDDDDDDDD...",
    ".LMDLLLLLLLMDD..",
    "LMSStttttttttDDD",
    "LStttttBBtttttsD",
    "LSttttBbbBttttsD",
    "LStttttBBtttttsD",
    "LMSSssssssssssDD",
    ".LDDDDDDDDDDDDD.",
    "..DDD......DDD..",
    "................",
    "................"]
AL["frost"] = [
    ".....L..........",
    ".....LM...L.....",
    "....LLM..LM.....",
    "...LLMM.LLM.....",
    "...LLGGLLMM.L...",
    "..LLGGggGLMLL...",
    "..LGGFFggMMML...",
    ".LLGFFffgGMMML..",
    ".LMGFfffggMMMD..",
    ".LMMGfffgMMMDD..",
    "LLMMMGggMMMMDD..",
    "LMMMMMMMMMMMDDD.",
    "LLMMMMMMMMMMDDD.",
    ".LDDDDDDDDDDDD..",
    "................",
    "................"]
AL["gunwarden"] = [
    "................",
    "...f..F.........",
    "..fFf.ff........",
    "...F.fFf........",
    "....LLLLLLLL....",
    "...LMMMMMMMML...",
    "..LDLLLLLLLLML..",
    "..LMMwMMMMwMMD..",
    "..LMMMMMMMMMMD..",
    "..LDLLLLLLLLMD..",
    "..LMMwMMMMwMMD..",
    "..LMMMMMMMMMMD..",
    "..LDLLLLLLLLMD..",
    "...DMMMMMMMMD...",
    "....DDDDDDDD....",
    "................"]
AL["lilin"] = [
    "......f.........",
    ".....fFf........",
    ".....fFf........",
    "...LLMffMLL.....",
    "..LMMMMMMMML....",
    "...LMMMMMMMD....",
    "....DMMMMMD.....",
    ".....DMMMD......",
    "......DMD.......",
    ".......M........",
    ".......M........",
    ".......M........",
    "......LMM.......",
    ".....LLMMD......",
    "....LLMMMMD.....",
    "....DDDDDDD....."]
AL["moonhowl"] = [
    "................",
    "......LL........",
    ".....LMM........",
    "....LM..........",
    "....LM..F.......",
    "....LM..F.......",
    ".....LM.F.......",
    "......LLL.......",
    ".....SSSSS......",
    "....StttttsD....",
    "....StttttsD....",
    "....StttttsD....",
    "....StttttsD....",
    "...SSttttttDD...",
    "..SStttttttsDD..",
    "..SsssssssssDD.."]
AL["nightblade"] = [
    ".......LL.......",
    ".......LM.......",
    ".......LM.......",
    ".......LM.......",
    ".......LD.......",
    "......DMMD......",
    ".....DDDDDD.....",
    "f...SSSSSSSS...f",
    "w..StttttttttD.w",
    "v..SttttttttsD.v",
    "..SStttttttttDD.",
    "..SttttttttttsD.",
    "..SsssssssssssD.",
    "................",
    "................",
    "................"]
AL["strigoi"] = [
    "................",
    ".....f..f.......",
    "....fFfFf.......",
    "....BBBBBB......",
    "...BBBBBBBB.....",
    "...BbBBBbBB.....",
    "...BDDBBDDb.....",
    "...BDDBBDDb.....",
    "....BBBBBb......",
    "....bBbBb.......",
    ".....SSSSS......",
    "....StttttD.....",
    "...SStttttDD....",
    "..SStttttttDD...",
    "..SsssssssssD...",
    "................"]
AL["thornhide"] = [
    "......f..f......",
    ".....fFffF......",
    ".....ffGff......",
    "...LLLLLLLLLL...",
    "..LMDggggDMMD...",
    ".DLMMDgGGgDMD...",
    "..LMMMDDDDMMD...",
    "..LMMMLMMMMMMD..",
    "..LMLMMMMLMMMD..",
    "..LMMMMLMMMMMDD.",
    "..LMMLMMMMMLMD..",
    ".LLMMMMMLMMMMDD.",
    "LLMD.MMMMMM.DMLL",
    "LM.D......D.ML..",
    "L...............",
    "................"]
AL["vesper"] = [
    "......f.f.......",
    "......w.w.......",
    "......v.v..L....",
    ".....LLLLL.M....",
    ".....MgGgM......",
    "......MMM.......",
    ".......M........",
    "..LLLLLLLLLLM...",
    "..SSSSSSSSSSs...",
    "..ScccccccccC...",
    "..ScccLccLccC...",
    "..ScccccccccC...",
    "..SccccccccCC...",
    "..ScCcCcCcCcC...",
    "..SsCsCsCsCCs...",
    "................"]
del CH_DUMMY


# ------------------------------------------------------------------------------------------------------------------------------- drawn by rule
def disc_shade(x, y, cx, cy):
    """Lit from the upper left: L above and left of the centre, D below and right, M between."""
    d = (x - cx) * -.7 + (y - cy) * -.7
    return "L" if d > 1.6 else "D" if d < -1.6 else "M"


def ring(g, cx, cy, ro, ri, shade=disc_shade, arc=None):
    import math
    for y in range(16):
        for x in range(16):
            r = math.hypot(x + .5 - cx, y + .5 - cy)
            if ri <= r <= ro and (arc is None or arc(x + .5 - cx, y + .5 - cy)):
                g.px(x, y, shade(x + .5, y + .5, cx, cy))


def taper(g, x, y, n):
    """A candle: wax below, a flame above."""
    for i in range(n):
        g.px(x, y + i, "w" if i < n - 1 else "v")
    g.px(x, y - 1, "F")
    g.px(x, y - 2, "f")


def drawn():
    from tex11_lib import Grid
    # gunwarden: a cog wheel, the hollow carrying a hub and cross spokes; two candles stand on its top teeth
    g = Grid()
    g.px(7, 0, "D"); g.px(8, 1, "D"); g.px(7, 2, "M")
    ring(g, 8, 9, 6.2, 4.3)
    for k in range(8):                                    # the teeth
        import math
        a = k * math.pi / 4 + math.pi / 8
        for t in (6.4, 7.2):
            x, y = int(8 + math.cos(a) * t), int(9 + math.sin(a) * t)
            g.px(x, y, "L" if k in (4, 5, 6) or k == 7 else "M")
    g.rect(7, 5, 8, 13, "M"); g.rect(4, 8, 11, 9, "M")   # spokes
    g.rect(7, 8, 8, 9, "L"); g.px(7, 8, "w")             # the hub
    taper(g, 4, 3, 2); taper(g, 11, 3, 2)
    CH["gunwarden"] = g.rows()

    # lilin: a crescent cradle hung by two chains, three candles along its upper edge
    g = Grid()
    g.line((8, 0), (3, 5), "D"); g.line((8, 0), (12, 5), "D"); g.px(8, 0, "L")
    ring(g, 8, 5.6, 6.2, 3.6, arc=lambda dx, dy: dy > -1.0)
    taper(g, 2, 3, 2); taper(g, 13, 3, 2)
    g.px(8, 12, "g"); g.px(8, 13, "G")
    CH["lilin"] = g.rows()

    # moonhowl: a hanging crescent that opens to the right, flames along its outer rim, a fang drop below
    g = Grid()
    g.rect(7, 0, 7, 1, "D"); g.px(8, 1, "M")
    ring(g, 8, 8.5, 5.8, 3.4, arc=lambda dx, dy: dx < 1.6 or abs(dy) > 4.2)
    for (x, y, n) in ((6, 3, 1), (2, 7, 1), (6, 13, 1)):
        pass
    taper(g, 4, 3, 1); taper(g, 2, 8, 1); taper(g, 4, 13, 1)
    g.px(11, 6, "L"); g.px(12, 5, "L"); g.px(12, 11, "L"); g.px(11, 12, "L")
    g.px(10, 14, "w"); g.px(10, 15, "w")
    CH["moonhowl"] = g.rows()

    # bloodmaw: a bone wheel with cross spokes, skull knobs on the rim, three candles, hide strips hanging underneath
    g = Grid()
    g.px(7, 0, "D"); g.px(8, 1, "D")
    ring(g, 8, 7.5, 6.0, 4.4, shade=lambda x, y, cx, cy: {"L": "B", "M": "B", "D": "b"}[disc_shade(x, y, cx, cy)])
    g.rect(7, 3, 8, 11, "M"); g.rect(4, 7, 11, 8, "M"); g.rect(7, 7, 8, 8, "B")
    taper(g, 4, 3, 2); taper(g, 11, 3, 2)
    for x in (4, 7, 11):
        g.rect(x, 13, x, 14, "c")
        g.px(x, 15, "C")
    for (x, y) in ((2, 7), (13, 7)):
        g.px(x, y, "B")
    CH["bloodmaw"] = g.rows()


def build(out):
    drawn()
    n = 0
    for kind, tab, suffix in (("chandelier", CH, "grand_chandelier"), ("altar", AL, "oath_altar")):
        for f, rows in tab.items():
            assert len(rows) == 16 and all(len(r) == 16 for r in rows), (f, suffix, [len(r) for r in rows])
            arr = L.outlined(rows, pal(f), .5, keep=("f", "F", "g", "G"))
            L.save_arr(f"{f}_{suffix}", arr, out)
            n += 1
    return n


if __name__ == "__main__":
    out = L.out_dir(sys.argv[1:])
    print(build(out), "chandelier and altar icons ->", out)
