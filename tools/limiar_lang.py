"""Names of the Limiar in the six languages that tools/limiar_blocks.py and tools/limiar_world.py do not write (es, fr, de, it, ru, zh, ja).

English and Brazilian Portuguese come from those two scripts (and from tools/fiends2_limiar.py for the creatures); this module adds the
other languages for the same keys, following the pattern each language already uses for stairs, slabs, walls, spawn eggs and so on
(docs/I18N_GLOSSARY.md, docs/GLOSSARY.md). Applied by `python tools/limiar_lang.py` (idempotent: it writes only these keys).
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LANG = ROOT / 'src/main/resources/assets/noctis/lang'

# per language: free names, then the stone and wood words used by the patterns
T = {
    'es_es': dict(
        turf_silver='Césped plateado', turf_heather='Césped de brezo', duff='Mantillo plateado', peat='Turba crepuscular', sod='Césped crepuscular', loam='Marga crepuscular', gravel='Grava pálida', sand='Arena espejo',
        stone='Piedra crepuscular', stone_cobbled='Piedra crepuscular adoquinada', stone_polished='Piedra crepuscular pulida', stone_bricks='Ladrillos de piedra crepuscular',
        stone_chiseled='Piedra crepuscular cincelada', wood='madera fantasma',
        silverbloom='Flor de plata', wisp_reed='Junco fatuo', spirit_lantern='Linterna espiritual', glow_caps='Setas luminosas', mist_moss='Musgo de niebla',
        mirror_glass='Cristal espejo', mirror_glass_pane='Panel de cristal espejo', mirror_monolith='Monolito espejo', spirit_lamp='Lámpara espiritual',
        spirit_quartz_ore='Mena de cuarzo espiritual', mirror_silver_ore='Mena de plata espejo', spirit_quartz='Cuarzo espiritual', mirror_silver='Plata espejo',
        spirit_pearl='Perla espiritual',
        biomes=dict(pale_heath='Brezal Pálido', shrine_downs='Colinas de los Santuarios', silverwood='Bosque de Plata', gloam_marsh='Pantano Crepuscular',
                    wraith_moors='Páramos de los Espectros', glass_cliffs='Acantilados de Cristal', spirit_fen='Ciénaga de los Espíritus',
                    mirror_shallows='Bajíos del Espejo', gloam_caverns='Cavernas Crepusculares'),
        mobs=dict(mirror_double='Doble del Espejo', ferryman='Espectro Barquero', mist_weaver='Tejedora de Niebla', lantern_moth='Polilla Linterna', silver_stag='Ciervo de Plata'),
        egg='Huevo generador de {}',
        t=dict(dives='Se lanza en picado y deslumbra con su luz.', drags='Te arrastra hacia aguas profundas y te hunde.', drifts='Vaga por el Umbral: %s',
               replays='Repite contra ti el último arte que lanzaste.', shy='Tímido y plateado. Su presencia calma. No lo cases.',
               falls='El ciervo de plata cae. El crepúsculo te da la espalda.', weaves='Teje una niebla cegadora y se adentra en ella.'),
    ),
    'fr_fr': dict(
        turf_silver='Gazon argenté', turf_heather='Gazon de bruyère', duff='Humus argenté', peat='Tourbe crépusculaire', sod='Gazon crépusculaire', loam='Terreau crépusculaire', gravel='Gravier pâle', sand='Sable-miroir',
        stone='Pierre crépusculaire', stone_cobbled='Pierre crépusculaire pavée', stone_polished='Pierre crépusculaire polie', stone_bricks='Briques de pierre crépusculaire',
        stone_chiseled='Pierre crépusculaire sculptée', wood='bois fantôme',
        silverbloom="Fleur d'argent", wisp_reed='Roseau follet', spirit_lantern='Lanterne spirituelle', glow_caps='Chapeaux lumineux', mist_moss='Mousse de brume',
        mirror_glass='Verre-miroir', mirror_glass_pane='Vitre-miroir', mirror_monolith='Monolithe-miroir', spirit_lamp='Lampe spirituelle',
        spirit_quartz_ore='Minerai de quartz spirituel', mirror_silver_ore="Minerai d'argent-miroir", spirit_quartz='Quartz spirituel', mirror_silver='Argent-miroir',
        spirit_pearl='Perle spirituelle',
        biomes=dict(pale_heath='Lande pâle', shrine_downs='Collines des sanctuaires', silverwood="Bois d'argent", gloam_marsh='Marais crépusculaire',
                    wraith_moors='Landes des spectres', glass_cliffs='Falaises de verre', spirit_fen='Fagne des esprits',
                    mirror_shallows='Hauts-fonds du miroir', gloam_caverns='Cavernes crépusculaires'),
        mobs=dict(mirror_double='Double du miroir', ferryman='Spectre passeur', mist_weaver='Tisseuse de brume', lantern_moth='Phalène-lanterne', silver_stag="Cerf d'argent"),
        egg="Œuf d'apparition de {}",
        t=dict(dives='Fond en piqué et éblouit de sa lumière.', drags="Vous entraîne vers les eaux profondes et vous tire sous la surface.", drifts='Dérive dans le Seuil : %s',
               replays="Rejoue contre vous le dernier art que vous avez lancé.", shy="Timide et argenté. Sa présence apaise. Ne le chassez pas.",
               falls="Le cerf d'argent s'effondre. Le crépuscule se détourne de vous.", weaves="Tisse une brume aveuglante et s'y glisse."),
    ),
    'de_de': dict(
        turf_silver='Silberrasen', turf_heather='Heiderasen', duff='Silberwald-Laubstreu', peat='Dämmertorf', sod='Dämmerrasen', loam='Dämmererde', gravel='Blasser Kies', sand='Spiegelsand',
        stone='Dämmerstein', stone_cobbled='Dämmerstein-Pflaster', stone_polished='Polierter Dämmerstein', stone_bricks='Dämmerstein-Ziegel',
        stone_chiseled='Gemeißelter Dämmerstein', wood='Geisterholz',
        silverbloom='Silberblüte', wisp_reed='Irrlichtschilf', spirit_lantern='Geisterlaterne', glow_caps='Leuchtkappen', mist_moss='Nebelmoos',
        mirror_glass='Spiegelglas', mirror_glass_pane='Spiegelglasscheibe', mirror_monolith='Spiegelmonolith', spirit_lamp='Geisterlampe',
        spirit_quartz_ore='Geisterquarz-Erz', mirror_silver_ore='Spiegelsilber-Erz', spirit_quartz='Geisterquarz', mirror_silver='Spiegelsilber',
        spirit_pearl='Geisterperle',
        biomes=dict(pale_heath='Bleiche Heide', shrine_downs='Schreinhügel', silverwood='Silberwald', gloam_marsh='Dämmersumpf', wraith_moors='Geistermoor',
                    glass_cliffs='Glasklippen', spirit_fen='Geisterfenn', mirror_shallows='Spiegelflachwasser', gloam_caverns='Dämmerhöhlen'),
        mobs=dict(mirror_double='Spiegeldoppelgänger', ferryman='Fährmann-Geist', mist_weaver='Nebelweberin', lantern_moth='Laternenmotte', silver_stag='Silberhirsch'),
        egg='{}-Spawn-Ei',
        t=dict(dives='Stürzt im Flug herab und blendet mit seinem Licht.', drags='Zieht dich in tiefes Wasser und unter die Oberfläche.', drifts='Treibt in der Schwelle: %s',
               replays='Wirft die zuletzt gewirkte Kunst gegen dich zurück.', shy='Scheu und silbern. Seine Nähe beruhigt. Jage es nicht.',
               falls='Der Silberhirsch fällt. Die Dämmerung wendet sich von dir ab.', weaves='Webt einen blendenden Nebel und tritt hinein.'),
    ),
    'it_it': dict(
        turf_silver='Zolla argentata', turf_heather='Zolla di erica', duff='Lettiera argentata', peat='Torba crepuscolare', sod='Zolla crepuscolare', loam='Terriccio crepuscolare', gravel='Ghiaia pallida', sand='Sabbia specchio',
        stone='Pietra crepuscolare', stone_cobbled='Pietra crepuscolare ciottolata', stone_polished='Pietra crepuscolare levigata', stone_bricks='Mattoni di pietra crepuscolare',
        stone_chiseled='Pietra crepuscolare scolpita', wood='legno fantasma',
        silverbloom="Fiore d'argento", wisp_reed='Canna fatua', spirit_lantern='Lanterna spirituale', glow_caps='Cappelli luminosi', mist_moss='Muschio di nebbia',
        mirror_glass='Vetro specchio', mirror_glass_pane='Pannello di vetro specchio', mirror_monolith='Monolite specchio', spirit_lamp='Lampada spirituale',
        spirit_quartz_ore='Minerale di quarzo spirituale', mirror_silver_ore='Minerale di argento specchio', spirit_quartz='Quarzo spirituale', mirror_silver='Argento specchio',
        spirit_pearl='Perla spirituale',
        biomes=dict(pale_heath='Brughiera Pallida', shrine_downs='Colli dei Santuari', silverwood="Bosco d'Argento", gloam_marsh='Palude Crepuscolare',
                    wraith_moors='Brughiere degli Spettri', glass_cliffs='Scogliere di Vetro', spirit_fen='Acquitrino degli Spiriti',
                    mirror_shallows='Secche dello Specchio', gloam_caverns='Caverne Crepuscolari'),
        mobs=dict(mirror_double='Doppio dello Specchio', ferryman='Spettro Traghettatore', mist_weaver='Tessitrice di Nebbia', lantern_moth='Falena Lanterna', silver_stag="Cervo d'Argento"),
        egg='Uovo generatore di {}',
        t=dict(dives='Piomba in volo e abbaglia con la sua luce.', drags="Ti trascina verso l'acqua profonda e ti tira sotto.", drifts='Vaga nella Soglia: %s',
               replays="Ripete contro di te l'ultima arte che hai lanciato.", shy='Timido e argentato. La sua presenza rasserena. Non dargli la caccia.',
               falls='Il cervo d\'argento cade. Il crepuscolo si volta dall\'altra parte.', weaves='Tesse una nebbia accecante e vi si addentra.'),
    ),
    'ru_ru': dict(
        turf_silver='Серебристый дёрн', turf_heather='Вересковый дёрн', duff='Серебристая подстилка', peat='Сумеречный торф', sod='Сумеречный дёрн', loam='Сумеречная почва', gravel='Бледный гравий', sand='Зеркальный песок',
        stone='Сумеречный камень', stone_cobbled='Булыжный сумеречный камень', stone_polished='Полированный сумеречный камень', stone_bricks='Кирпич: сумеречный камень',
        stone_chiseled='Резной сумеречный камень', wood='призрачное дерево',
        silverbloom='Серебряный цвет', wisp_reed='Тростник-огонёк', spirit_lantern='Духовный фонарь', glow_caps='Светящиеся шляпки', mist_moss='Туманный мох',
        mirror_glass='Зеркальное стекло', mirror_glass_pane='Зеркальная стеклянная панель', mirror_monolith='Зеркальный монолит', spirit_lamp='Духовная лампа',
        spirit_quartz_ore='Руда духовного кварца', mirror_silver_ore='Руда зеркального серебра', spirit_quartz='Духовный кварц', mirror_silver='Зеркальное серебро',
        spirit_pearl='Духовная жемчужина',
        biomes=dict(pale_heath='Бледная пустошь', shrine_downs='Холмы святилищ', silverwood='Серебряный лес', gloam_marsh='Сумеречное болото',
                    wraith_moors='Пустоши призраков', glass_cliffs='Стеклянные утёсы', spirit_fen='Топь духов', mirror_shallows='Зеркальные мели',
                    gloam_caverns='Сумеречные пещеры'),
        mobs=dict(mirror_double='Двойник из зеркала', ferryman='Призрак-перевозчик', mist_weaver='Ткачиха тумана', lantern_moth='Мотылёк-фонарь', silver_stag='Серебряный олень'),
        egg='Яйцо призыва: {}',
        t=dict(dives='Пикирует в полёте и слепит своим светом.', drags='Тянет вас к глубокой воде и увлекает на дно.', drifts='Бродит на Пороге: %s',
               replays='Обращает против вас последнее искусство, что вы применили.', shy='Робкий и серебряный. Его присутствие успокаивает. Не охотьтесь на него.',
               falls='Серебряный олень падает. Сумерки отворачиваются от вас.', weaves='Плетёт слепящий туман и входит в него.'),
    ),
    'zh_cn': dict(
        turf_silver='银草皮', turf_heather='石楠草皮', duff='银木腐叶土', peat='暮色泥炭', sod='暮色草皮', loam='暮色壤土', gravel='苍白砂砾', sand='镜沙',
        stone='暮石', stone_cobbled='暮石圆石', stone_polished='磨制暮石', stone_bricks='暮石砖', stone_chiseled='雕纹暮石', wood='幽魂木',
        silverbloom='银花', wisp_reed='魂火芦苇', spirit_lantern='灵灯花', glow_caps='荧光菇', mist_moss='雾苔',
        mirror_glass='镜面玻璃', mirror_glass_pane='镜面玻璃板', mirror_monolith='镜面方尖碑', spirit_lamp='灵魂灯',
        spirit_quartz_ore='灵质石英矿石', mirror_silver_ore='镜银矿石', spirit_quartz='灵质石英', mirror_silver='镜银', spirit_pearl='灵魂珍珠',
        biomes=dict(pale_heath='苍白荒原', shrine_downs='圣所丘陵', silverwood='银木林', gloam_marsh='暮色沼泽', wraith_moors='幽魂荒野', glass_cliffs='玻璃悬崖',
                    spirit_fen='灵魂泽地', mirror_shallows='镜浅滩', gloam_caverns='暮色洞穴'),
        mobs=dict(mirror_double='镜中分身', ferryman='摆渡幽魂', mist_weaver='织雾者', lantern_moth='灯笼蛾', silver_stag='银鹿'),
        egg='{}刷怪蛋',
        t=dict(dives='俯冲而下，以光芒令人目眩。', drags='把你拖向深水，拽入水下。', drifts='游荡于界门：%s', replays='把你最近施放的技艺反用于你。',
               shy='胆怯而银白。它的存在令人安心。不要猎杀它。', falls='银鹿倒下了。暮色从你身边转开。', weaves='织出致盲的迷雾，并步入其中。'),
    ),
    'ja_jp': dict(
        turf_silver='銀の芝', turf_heather='ヒースの芝', duff='銀の森の落ち葉土', peat='黄昏の泥炭', sod='黄昏の芝', loam='黄昏の土', gravel='青白い砂利', sand='鏡の砂',
        stone='黄昏石', stone_cobbled='黄昏石の丸石', stone_polished='磨かれた黄昏石', stone_bricks='黄昏石レンガ', stone_chiseled='模様入りの黄昏石', wood='幽霊の木',
        silverbloom='銀花', wisp_reed='鬼火の葦', spirit_lantern='霊灯花', glow_caps='光るキノコ', mist_moss='霧の苔',
        mirror_glass='鏡ガラス', mirror_glass_pane='鏡ガラスの板', mirror_monolith='鏡のモノリス', spirit_lamp='霊のランプ',
        spirit_quartz_ore='霊のクォーツ鉱石', mirror_silver_ore='鏡銀鉱石', spirit_quartz='霊のクォーツ', mirror_silver='鏡銀', spirit_pearl='霊の真珠',
        biomes=dict(pale_heath='蒼白の荒野', shrine_downs='社の丘', silverwood='銀の森', gloam_marsh='黄昏の沼', wraith_moors='亡霊の荒れ地', glass_cliffs='硝子の断崖',
                    spirit_fen='霊の湿原', mirror_shallows='鏡の浅瀬', gloam_caverns='黄昏の洞窟'),
        mobs=dict(mirror_double='鏡の分身', ferryman='渡し守の亡霊', mist_weaver='霧織り', lantern_moth='ランタンの蛾', silver_stag='銀の牡鹿'),
        egg='{}のスポーンエッグ',
        t=dict(dives='急降下し、その光で目をくらませる。', drags='あなたを深い水へ引きずり込み、水底へ沈める。', drifts='境界をさまよう: %s', replays='あなたが最後に放った術を、あなたへ返す。',
               shy='臆病で銀色。そばにいると心が安らぐ。狩ってはならない。', falls='銀の牡鹿が倒れた。黄昏はあなたに背を向ける。', weaves='目をくらます霧を織り、その中へ踏み込む。'),
    ),
}
TKEYS = dict(dives='noctis.t.dives_in_a_flight.81c1538de7', drags='noctis.t.drags_you_toward_deep.50e06113b9', drifts='noctis.t.drifts_in_the_threshold.9a1263db51',
             replays='noctis.t.replays_the_last_art.823eaf897f', shy='noctis.t.shy_and_silver_its.41b6e08c2d', falls='noctis.t.the_silver_stag_falls.7cd45a0664',
             weaves='noctis.t.weaves_a_blinding_mist.1bebbcd30b')


def shaped(lang, w, base, shape):
    """Stairs, slab or wall of a stone block, in the pattern each language already uses (rosestone bricks are the model)."""
    s = {'es_es': lambda n: {'stairs': 'Escaleras de ', 'slab': 'Losa de ', 'wall': 'Muro de '}[shape] + n[0].lower() + n[1:],
         'fr_fr': lambda n: {'stairs': 'Escalier de ', 'slab': 'Dalle de ', 'wall': 'Muret de '}[shape] + n[0].lower() + n[1:],
         'it_it': lambda n: {'stairs': 'Scale di ', 'slab': 'Lastra di ', 'wall': 'Muro di '}[shape] + n[0].lower() + n[1:],
         'ru_ru': lambda n: {'stairs': 'Ступени: ', 'slab': 'Плита: ', 'wall': 'Стена: '}[shape] + n[0].lower() + n[1:],
         'zh_cn': lambda n: n + {'stairs': '楼梯', 'slab': '台阶', 'wall': '墙'}[shape],
         'ja_jp': lambda n: n + {'stairs': 'の階段', 'slab': 'のハーフブロック', 'wall': 'の壁'}[shape]}
    if lang == 'de_de':
        stem = {'stone_cobbled': 'Dämmerstein-Pflaster', 'stone_bricks': 'Dämmerstein-Ziegel'}.get(base)
        if stem:
            return stem + {'stairs': 'treppe', 'slab': 'stufe', 'wall': 'mauer'}[shape]
        return 'Polierte Dämmerstein-' + {'stairs': 'Treppe', 'slab': 'Stufe'}[shape]
    n = w[base]
    if lang == 'ru_ru' and base == 'stone_bricks':
        return {'stairs': 'Ступени из кирпича: ', 'slab': 'Плита из кирпича: ', 'wall': 'Стена из кирпича: '}[shape] + 'сумеречный камень'
    if lang == 'es_es' and base == 'stone_bricks':
        return {'stairs': 'Escaleras de ', 'slab': 'Losa de ', 'wall': 'Muro de '}[shape] + 'ladrillos de piedra crepuscular'
    return s[lang](n)


def wood_piece(lang, w, piece):
    wd = w['wood']
    cap = wd[0].upper() + wd[1:]
    pats = {
        'es_es': dict(stairs='Escaleras de {}', slab='Losa de {}', planks='Tablones de {}', fence='Valla de {}', gate='Puerta de valla de {}', door='Puerta de {}', trapdoor='Trampilla de {}',
                      button='Botón de {}', plate='Placa de presión de {}', log='Tronco de {}', stripped='Tronco de {} sin corteza', leaves='Hojas de {}', sapling='Brote de {}'),
        'fr_fr': dict(stairs='Escalier en {}', slab='Dalle en {}', planks='Planches de {}', fence='Barrière en {}', gate='Portillon en {}', door='Porte en {}', trapdoor='Trappe en {}',
                      button='Bouton en {}', plate='Plaque de pression en {}', log='Bûche de {}', stripped='Bûche de {} écorcée', leaves='Feuilles de {}', sapling='Pousse de {}'),
        'de_de': dict(stairs='{}-Treppe', slab='{}-Stufe', planks='{}-Bretter', fence='{}-Zaun', gate='{}-Zauntor', door='{}-Tür', trapdoor='{}-Falltür', button='{}-Knopf',
                      plate='{}-Druckplatte', log='{}-Stamm', stripped='Entrindeter {}-Stamm', leaves='{}-Laub', sapling='{}-Setzling'),
        'it_it': dict(stairs='Scale di {}', slab='Lastra di {}', planks='Assi di {}', fence='Recinto di {}', gate='Cancello di {}', door='Porta di {}', trapdoor='Botola di {}',
                      button='Bottone di {}', plate='Piastra a pressione di {}', log='Tronco di {}', stripped='Tronco scortecciato di {}', leaves='Foglie di {}', sapling='Germoglio di {}'),
        'ru_ru': dict(stairs='Ступени ({})', slab='Плита ({})', planks='Доски ({})', fence='Забор ({})', gate='Калитка ({})', door='Дверь ({})', trapdoor='Люк ({})', button='Кнопка ({})',
                      plate='Нажимная плита ({})', log='Бревно ({})', stripped='Очищенное бревно ({})', leaves='Листва ({})', sapling='Саженец ({})'),
        'zh_cn': dict(stairs='{}楼梯', slab='{}台阶', planks='{}木板', fence='{}栅栏', gate='{}栅栏门', door='{}门', trapdoor='{}活板门', button='{}按钮', plate='{}压力板',
                      log='{}原木', stripped='去皮{}原木', leaves='{}树叶', sapling='{}树苗'),
        'ja_jp': dict(stairs='{}の階段', slab='{}のハーフブロック', planks='{}の板材', fence='{}のフェンス', gate='{}のフェンスゲート', door='{}のドア', trapdoor='{}のトラップドア',
                      button='{}のボタン', plate='{}の感圧板', log='{}の原木', stripped='樹皮を剥いだ{}の原木', leaves='{}の葉', sapling='{}の苗木'),
    }
    word = wd if lang in ('es_es', 'fr_fr', 'it_it', 'zh_cn', 'ja_jp') else wd
    if lang == 'ru_ru' or lang == 'de_de':
        word = wd
    return pats[lang][piece].format(word)


def build(lang):
    w = T[lang]
    out = {}
    for k in ('silverbloom', 'wisp_reed', 'spirit_lantern', 'glow_caps', 'mist_moss', 'mirror_glass', 'mirror_glass_pane', 'mirror_monolith', 'spirit_lamp', 'spirit_quartz_ore', 'mirror_silver_ore'):
        out[f'block.noctis.{k}'] = w[k]
    out['block.noctis.silver_turf'], out['block.noctis.heather_turf'], out['block.noctis.silverwood_duff'], out['block.noctis.gloam_peat'] = w['turf_silver'], w['turf_heather'], w['duff'], w['peat']
    out['block.noctis.twilight_sod'], out['block.noctis.gloam_loam'], out['block.noctis.pale_gravel'], out['block.noctis.mirror_sand'] = w['sod'], w['loam'], w['gravel'], w['sand']
    out['block.noctis.gloamstone'], out['block.noctis.cobbled_gloamstone'] = w['stone'], w['stone_cobbled']
    out['block.noctis.polished_gloamstone'], out['block.noctis.gloamstone_bricks'], out['block.noctis.chiseled_gloamstone'] = w['stone_polished'], w['stone_bricks'], w['stone_chiseled']
    for base, key, shapes in (('stone_cobbled', 'cobbled_gloamstone', ('stairs', 'slab', 'wall')), ('stone_polished', 'polished_gloamstone', ('stairs', 'slab')),
                              ('stone_bricks', 'gloamstone_bricks', ('stairs', 'slab', 'wall'))):
        for s in shapes:
            out[f'block.noctis.{key}_{s}'] = shaped(lang, w, base, s)
    for piece, key in (('stairs', 'stairs'), ('slab', 'slab'), ('planks', 'planks'), ('fence', 'fence'), ('gate', 'fence_gate'), ('door', 'door'), ('trapdoor', 'trapdoor'),
                       ('button', 'button'), ('plate', 'pressure_plate'), ('log', 'log'), ('stripped', None), ('leaves', 'leaves'), ('sapling', 'sapling')):
        out[f'block.noctis.{"stripped_ghostwood_log" if piece == "stripped" else "ghostwood_" + key}'] = wood_piece(lang, w, piece)
    for k in ('spirit_quartz', 'mirror_silver', 'spirit_pearl'):
        out[f'item.noctis.{k}'] = w[k]
    for b, n in w['biomes'].items():
        out[f'biome.noctis.{b}'] = n
    for m, n in w['mobs'].items():
        out[f'entity.noctis.{m}'] = n
        out[f'item.noctis.{m}_spawn_egg'] = w['egg'].format(n)
    for k, v in w['t'].items():
        out[TKEYS[k]] = v
    return out


PT_T = dict(dives='Mergulha em voo e ofusca com sua luz.', drags='Arrasta você para águas profundas e puxa para baixo.', drifts='Vaga pelo Limiar: %s',
            replays='Repete contra você a última arte que você lançou.', shy='Tímido e prateado. Sua presença acalma. Não o cace.',
            falls='O cervo de prata cai. O crepúsculo vira as costas para você.', weaves='Tece uma névoa cegante e entra nela.')
STALE = ['block.noctis.gloamstone_brick_slab', 'block.noctis.gloamstone_brick_stairs', 'block.noctis.gloamstone_brick_wall']
RETIRED = ['biome.noctis.' + b for b in ('bosque_rubro', 'vale_lunar', 'ashen_moor', 'gilded_hollow', 'moon_grotto', 'vein_hollows')]


def apply():
    for lang in ['en_us', 'pt_br'] + list(T):
        p = LANG / (lang + '.json')
        d = json.loads(p.read_text(encoding='utf8'))
        before = dict(d)
        for k in STALE + RETIRED:
            d.pop(k, None)
        if lang in T:
            d.update(build(lang))
        if lang == 'pt_br':
            d.update({TKEYS[k]: v for k, v in PT_T.items()})
        if d != before:
            p.write_text(json.dumps(d, indent=2, ensure_ascii=False) + '\n', encoding='utf8')


if __name__ == '__main__':
    apply()
    print('limiar_lang: written for', ', '.join(T))
