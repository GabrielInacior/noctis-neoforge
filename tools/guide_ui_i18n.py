"""One-off table of the Guide's interface strings in the eight languages (see docs/GUIDE.md, Translation).

  python tools/guide_ui_i18n.py            write these translations into every lang file (this table owns these keys)

The English source of truth is in the Java sources (T.tr / TC.s) and is extracted by tools/i18n.py; the keys here are
looked up by their English text. The keys of this table are overwritten; no other key is touched.
Order of every row: pt_br, es_es, fr_fr, de_de, it_it, ru_ru, zh_cn, ja_jp."""
from pathlib import Path
import json,sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
import i18n
root=Path(__file__).resolve().parents[1]
LANG=root/'src/main/resources/assets/noctis/lang'
LANGS=['pt_br','es_es','fr_fr','de_de','it_it','ru_ru','zh_cn','ja_jp']
B='•'
T={
 'Blast furnace':('Alto-forno','Alto horno','Haut fourneau','Hochofen','Altoforno','Плавильная печь','高炉','溶鉱炉'),
 'Bookmark limit: %s':('Limite de marcadores: %s','Límite de marcadores: %s','Limite de signets : %s','Lesezeichenlimit: %s','Limite di segnalibri: %s','Лимит закладок: %s','书签上限：%s','しおりの上限：%s'),
 'Bookmark this page':('Marcar esta página','Marcar esta página','Mettre cette page en signet','Seite merken','Aggiungi la pagina ai segnalibri','Добавить страницу в закладки','为此页添加书签','このページにしおりを付ける'),
 'Bookmarks':('Marcadores','Marcadores','Signets','Lesezeichen','Segnalibri','Закладки','书签','しおり'),
 '**Boons:** %s':('**Bênçãos:** %s','**Dones:** %s','**Faveurs :** %s','**Gaben:** %s','**Doni:** %s','**Дары:** %s','**恩赐：** %s','**恩恵：** %s'),
 'Chapters':('Capítulos','Capítulos','Chapitres','Kapitel','Capitoli','Главы','章节','章'),
 'Cost %s %s '+B+' Cooldown %ss':('Custo %s %s '+B+' Recarga %ss','Coste %s %s '+B+' Reutilización %ss','Coût %s %s '+B+' Récupération %ss','Kosten %s %s '+B+' Abklingzeit %ss','Costo %s %s '+B+' Ricarica %ss','Цена %s %s '+B+' Перезарядка %sс','消耗 %s %s '+B+' 冷却 %s秒','消費 %s %s '+B+' 再使用 %s秒'),
 'Crafting table':('Bancada de trabalho','Mesa de crafteo','Établi','Werkbank','Banco da lavoro','Верстак','工作台','作業台'),
 'Crafting table, shapeless':('Bancada de trabalho, sem forma','Mesa de crafteo, sin forma','Établi, sans forme','Werkbank, formlos','Banco da lavoro, senza forma','Верстак, бесформенный','工作台（无序）','作業台（不定形）'),
 'Damage':('Dano','Daño','Dégâts','Schaden','Danno','Урон','伤害','ダメージ'),
 'Damage multiplier':('Multiplicador de dano','Multiplicador de daño','Multiplicateur de dégâts','Schadensmultiplikator','Moltiplicatore di danno','Множитель урона','伤害倍率','ダメージ倍率'),
 'Drops':('Itens soltos','Botín','Butin','Beute','Bottino','Добыча','掉落物','ドロップ'),
 'Flies':('Voa','Vuela','Vole','Fliegt','Vola','Летает','飞行','飛ぶ'),
 'Furnace':('Fornalha','Horno','Four','Ofen','Fornace','Печь','熔炉','かまど'),
 'Gehena, deepest caves':('Gehena, cavernas mais profundas','Gehena, cuevas más profundas','Géhenne, cavernes les plus profondes','Gehena, tiefste Höhlen','Gehena, caverne più profonde','Геена, глубочайшие пещеры','盖赫纳，最深的洞窟','ゲヘナ、最深部の洞窟'),
 'Gehena, far lands':('Gehena, terras distantes','Gehena, tierras lejanas','Géhenne, terres lointaines','Gehena, ferne Lande','Gehena, terre lontane','Геена, дальние земли','盖赫纳，远方之地','ゲヘナ、遠い土地'),
 'Gehena, outer lands':('Gehena, terras exteriores','Gehena, tierras exteriores','Géhenne, terres extérieures','Gehena, äußere Lande','Gehena, terre esterne','Геена, внешние земли','盖赫纳，外围之地','ゲヘナ、外側の土地'),
 'Guide':('Guia','Guía','Guide','Leitfaden','Guida','Руководство','指南','ガイド'),
 'Habitat':('Habitat','Hábitat','Habitat','Lebensraum','Habitat','Среда обитания','栖息地','生息地'),
 'Health':('Vida','Salud','Santé','Lebenspunkte','Salute','Здоровье','生命值','体力'),
 'Home':('Lar','Hogar','Foyer','Heimat','Dimora','Дом','家园','拠点'),
 'Illustration pending':('Ilustração pendente','Ilustración pendiente','Illustration à venir','Illustration folgt','Illustrazione in arrivo','Иллюстрация скоро появится','插图待补','イラスト準備中'),
 '**Keystone:** %s. %s':('**Pedra-chave:** %s. %s','**Piedra clave:** %s. %s','**Clé de voûte :** %s. %s','**Schlussstein:** %s. %s','**Chiave di volta:** %s. %s','**Ключевой камень:** %s. %s','**基石：** %s。%s','**要石：** %s。%s'),
 'Locked until Blood Level %s':('Bloqueado até o Nível de Sangue %s','Bloqueado hasta el nivel de sangre %s','Verrouillé jusqu\'au niveau de sang %s','Gesperrt bis Blutstufe %s','Bloccato fino al Livello di Sangue %s','Закрыто до уровня крови %s','血之等级 %s 解锁','血のレベル%sで解放'),
 'Lore':('Tradição','Tradición','Savoir','Überlieferung','Tradizione','Предание','传说','伝承'),
 'Made for Blood Level':('Feito para o Nível de Sangue','Hecho para el nivel de sangre','Conçu pour le niveau de sang','Ausgelegt für Blutstufe','Pensato per il Livello di Sangue','Рассчитан на уровень крови','适合的血之等级','想定する血のレベル'),
 'Motto':('Lema','Lema','Devise','Wahlspruch','Motto','Девиз','格言','標語'),
 'Moves':('Movimentos','Movimientos','Mouvements','Bewegungen','Mosse','Приёмы','招式','技'),
 'Noctis Guide':('Guia de Noctis','Guía de Noctis','Guide de Noctis','Noctis-Leitfaden','Guida di Noctis','Руководство Noctis','Noctis 指南','Noctis ガイド'),
 '**Notables:** %s':('**Notáveis:** %s','**Notables:** %s','**Nœuds notables :** %s','**Bedeutende Knoten:** %s','**Nodi notevoli:** %s','**Значимые узлы:** %s','**重要节点：** %s','**ノータブル：** %s'),
 'Nothing found':('Nada encontrado','No se encontró nada','Rien trouvé','Nichts gefunden','Nessun risultato','Ничего не найдено','未找到内容','見つかりません'),
 'Oath, weapon and the five armour tiers':('Juramento, arma e os cinco níveis de armadura','Juramento, arma y los cinco niveles de armadura','Serment, arme et les cinq niveaux d\'armure','Eid, Waffe und die fünf Rüstungsstufen','Giuramento, arma e i cinque livelli di armatura','Клятва, оружие и пять ступеней брони','誓约、武器与五阶护甲','誓い、武器、そして五段階の防具'),
 'Phases':('Fases','Fases','Phases','Phasen','Fasi','Фазы','阶段','フェーズ'),
 '**Raises:** %s':('**Eleva:** %s','**Aumenta:** %s','**Augmente :** %s','**Erhöht:** %s','**Aumenta:** %s','**Усиливает:** %s','**提升：** %s','**上昇：** %s'),
 'Realm':('Reino','Reino','Royaume','Reich','Reame','Царство','领域','領域'),
 'Recently read':('Lidas recentemente','Leído recientemente','Lues récemment','Zuletzt gelesen','Lette di recente','Недавно прочитано','最近阅读','最近読んだページ'),
 'Recipe not available':('Receita indisponível','Receta no disponible','Recette indisponible','Rezept nicht verfügbar','Ricetta non disponibile','Рецепт недоступен','配方不可用','レシピがありません'),
 'Remove bookmark':('Remover marcador','Quitar marcador','Retirer le signet','Lesezeichen entfernen','Rimuovi segnalibro','Удалить закладку','移除书签','しおりを外す'),
 'Results: %s':('Resultados: %s','Resultados: %s','Résultats : %s','Ergebnisse: %s','Risultati: %s','Результаты: %s','结果：%s','結果：%s'),
 '%s '+B+' Blood Level %s '+B+' Cost %s %s '+B+' Cooldown %ss':('%s '+B+' Nível de Sangue %s '+B+' Custo %s %s '+B+' Recarga %ss','%s '+B+' Nivel de sangre %s '+B+' Coste %s %s '+B+' Reutilización %ss','%s '+B+' Niveau de sang %s '+B+' Coût %s %s '+B+' Récupération %ss','%s '+B+' Blutstufe %s '+B+' Kosten %s %s '+B+' Abklingzeit %ss','%s '+B+' Livello di Sangue %s '+B+' Costo %s %s '+B+' Ricarica %ss','%s '+B+' Уровень крови %s '+B+' Цена %s %s '+B+' Перезарядка %sс','%s '+B+' 血之等级 %s '+B+' 消耗 %s %s '+B+' 冷却 %s秒','%s '+B+' 血のレベル%s '+B+' 消費 %s %s '+B+' 再使用 %s秒'),
 '%s hearts (%s HP)':('%s corações (%s de vida)','%s corazones (%s PS)','%s cœurs (%s PV)','%s Herzen (%s LP)','%s cuori (%s PS)','%s сердец (%s ОЗ)','%s 颗心（%s 点生命）','ハート%s個（HP %s）'),
 'Search the Guide':('Pesquisar no Guia','Buscar en la Guía','Rechercher dans le Guide','Leitfaden durchsuchen','Cerca nella Guida','Поиск по руководству','搜索指南','ガイドを検索'),
 'See also':('Veja também','Véase también','Voir aussi','Siehe auch','Vedi anche','См. также','另见','関連項目'),
 'Set bonus':('Bônus de conjunto','Bonificación de conjunto','Bonus d\'ensemble','Set-Bonus','Bonus del set','Бонус комплекта','套装加成','セットボーナス'),
 'Signature art':('Arte marcante','Arte insignia','Art signature','Signaturkunst','Arte distintiva','Коронная способность','标志技艺','代表技'),
 'Signature attack':('Ataque marcante','Ataque insignia','Attaque signature','Signaturangriff','Attacco distintivo','Коронная атака','标志攻击','代表攻撃'),
 'Smithing table':('Mesa de ferraria','Mesa de herrería','Table de forgeron','Schmiedetisch','Tavolo del fabbro','Кузнечный стол','锻造台','鍛冶台'),
 'Stonecutter':('Cortador de pedras','Cortapiedras','Tailleur de pierre','Steinsäge','Taglierocce','Камнерез','切石机','石切台'),
 'The Overworld':('O Mundo Superior','El Mundo Superior','L\'Overworld','Die Oberwelt','L\'Overworld','Верхний мир','主世界','オーバーワールド'),
 'The Threshold':('O Limiar','El Umbral','Le Seuil','Die Schwelle','La Soglia','Порог','界门','境界'),
 'This page unlocks at Blood Level %s. Keep hunting: the Guide opens a chapter when you are ready for it.':('Esta página abre no Nível de Sangue %s. Continue a caçar: o Guia abre um capítulo quando você estiver pronto para ele.','Esta página se abre en el nivel de sangre %s. Sigue cazando: la Guía abre un capítulo cuando estás listo para él.','Cette page s\'ouvre au niveau de sang %s. Continuez la chasse : le Guide ouvre un chapitre quand vous êtes prêt.','Diese Seite öffnet sich bei Blutstufe %s. Jage weiter: Der Leitfaden öffnet ein Kapitel, sobald du bereit bist.','Questa pagina si apre al Livello di Sangue %s. Continua a cacciare: la Guida apre un capitolo quando sei pronto.','Эта страница откроется на уровне крови %s. Продолжайте охоту: руководство открывает главу, когда вы готовы.','此页在血之等级 %s 解锁。继续狩猎吧：当你准备好时，指南会开启新的章节。','このページは血のレベル%sで解放されます。狩りを続けましょう。準備が整うと、ガイドが章を開きます。'),
 'Tip':('Dica','Consejo','Astuce','Tipp','Consiglio','Совет','提示','ヒント'),
 'Trick':('Truque','Truco','Ruse','Kniff','Trucco','Уловка','手段','特技'),
 'Walks':('Anda','Camina','Marche','Läuft','Cammina','Ходит','步行','步行'),
}
K={
 'key.noctis.web':('Open Blood Web',('Abrir a Teia de Sangue','Abrir la Red de Sangre','Ouvrir la Toile de sang','Blutnetz öffnen','Apri la Rete di Sangue','Открыть Кровавую паутину','打开血网','血の網を開く')),
 'key.noctis.arts':('Open Art Library',('Abrir a Biblioteca de Artes','Abrir la Biblioteca de Artes','Ouvrir la Bibliothèque d\'arts','Kunstbibliothek öffnen','Apri la Biblioteca delle Arti','Открыть библиотеку искусств','打开技艺库','アーツライブラリを開く')),
 'key.noctis.guide':('Open the Guide',('Abrir o Guia','Abrir la Guía','Ouvrir le Guide','Leitfaden öffnen','Apri la Guida','Открыть руководство','打开指南','ガイドを開く')),
}
def main():
    en=json.loads((LANG/'en_us.json').read_text(encoding='utf8'))
    for k,(e,_) in K.items():
        en.setdefault(k,e)
    (LANG/'en_us.json').write_text(json.dumps(en,ensure_ascii=False,indent=2,sort_keys=True)+'\n',encoding='utf8')
    new={l:{} for l in LANGS}
    for text,row in T.items():
        k=i18n.key(text)
        if k not in en: print('not extracted yet:',text);continue
        for l,v in zip(LANGS,row): new[l][k]=v
    for k,(e,row) in K.items():
        for l,v in zip(LANGS,row): new[l][k]=v
    for l in LANGS:
        p=LANG/(l+'.json');d=json.loads(p.read_text(encoding='utf8'))
        add={k:v for k,v in new[l].items() if d.get(k)!=v}
        d.update(add)
        p.write_text(json.dumps(d,ensure_ascii=False,indent=2,sort_keys=True)+'\n',encoding='utf8')
        print(l,'added',len(add))
if __name__=='__main__':main()
