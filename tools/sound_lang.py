"""Subtitle keys of the sound events added by the sound overhaul (snd_world.py), in all nine language files.

  python tools/sound_lang.py

Adds missing keys to en_us.json and merges the eight translations through tools/i18n_check.py --merge, which validates
them first. Keys that already exist are left alone, so it is safe to re-run.
"""
import json, subprocess, sys, tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LANG = ROOT / 'src/main/resources/assets/noctis/lang'
ORDER = ['en_us', 'pt_br', 'es_es', 'fr_fr', 'de_de', 'it_it', 'ru_ru', 'zh_cn', 'ja_jp']
T = {
    'hall.organ_swell': ['The great organ swells', 'O grande órgão se ergue', 'El gran órgano se alza', 'Le grand orgue s’élève', 'Die große Orgel schwillt an', 'Il grande organo si leva', 'Гремит большой орган', '管风琴声渐强', '大オルガンが鳴り渡る'],
    'hall.organ_arrival': ['An organ chord sounds', 'Um acorde de órgão soa', 'Suena un acorde de órgano', 'Un accord d’orgue résonne', 'Ein Orgelakkord erklingt', 'Risuona un accordo d’organo', 'Звучит аккорд органа', '管风琴和弦响起', 'オルガンの和音が響く'],
    'quest.accepted': ['A quest begins', 'Uma missão começa', 'Comienza una misión', 'Une quête commence', 'Ein Auftrag beginnt', 'Inizia una missione', 'Задание начинается', '任务开始', 'クエスト開始'],
    'quest.progress': ['A quest advances', 'Uma missão avança', 'Una misión avanza', 'Une quête progresse', 'Ein Auftrag schreitet voran', 'Una missione avanza', 'Задание продвигается', '任务推进', 'クエスト進行'],
    'quest.complete': ['A quest is fulfilled', 'Uma missão é cumprida', 'Se cumple una misión', 'Une quête est accomplie', 'Ein Auftrag ist erfüllt', 'Una missione è compiuta', 'Задание выполнено', '任务完成', 'クエスト達成'],
    'quest.failed': ['A quest is lost', 'Uma missão se perde', 'Se pierde una misión', 'Une quête est perdue', 'Ein Auftrag ist gescheitert', 'Una missione è perduta', 'Задание провалено', '任务失败', 'クエスト失敗'],
    'dialogue.open': ['A conversation opens', 'Uma conversa começa', 'Comienza una conversación', 'Une conversation s’ouvre', 'Ein Gespräch beginnt', 'Inizia una conversazione', 'Разговор начинается', '对话开始', '会話が始まる'],
    'dialogue.close': ['A conversation ends', 'Uma conversa termina', 'Termina una conversación', 'Une conversation s’achève', 'Ein Gespräch endet', 'Termina una conversazione', 'Разговор окончен', '对话结束', '会話が終わる'],
    'dialogue.choice_defining': ['A choice is sealed', 'Uma escolha é selada', 'Se sella una decisión', 'Un choix est scellé', 'Eine Entscheidung wird besiegelt', 'Una scelta è suggellata', 'Выбор запечатан', '抉择已定', '選択が刻まれる'],
    'journal.page': ['A page turns', 'Uma página vira', 'Se pasa una página', 'Une page se tourne', 'Eine Seite wird umgeblättert', 'Si volta una pagina', 'Страница переворачивается', '翻页声', 'ページがめくられる'],
    'journal.ink': ['A quill scratches', 'Uma pena risca o papel', 'Una pluma rasguea', 'Une plume gratte', 'Eine Feder kratzt', 'Una penna gratta', 'Перо скрипит', '羽毛笔沙沙作响', '羽根ペンが走る'],
    'nemesis.rank_up': ['A nemesis grows stronger', 'Um Nêmesis se fortalece', 'Un némesis se fortalece', 'Un némésis se renforce', 'Ein Erzfeind wird stärker', 'Una nemesi si rafforza', 'Заклятый враг крепнет', '宿敌变强', '宿敵が力を増す'],
    'nemesis.fall': ['A nemesis falls', 'Um Nêmesis cai', 'Cae un némesis', 'Un némésis tombe', 'Ein Erzfeind fällt', 'Una nemesi cade', 'Заклятый враг пал', '宿敌倒下', '宿敵が倒れる'],
    'nemesis.taunt.vampire': ['A nemesis whispers', 'Um Nêmesis sussurra', 'Un némesis susurra', 'Un némésis murmure', 'Ein Erzfeind flüstert', 'Una nemesi sussurra', 'Заклятый враг шепчет', '宿敌低语', '宿敵が囁く'],
    'nemesis.taunt.wolf': ['A nemesis snarls', 'Um Nêmesis rosna', 'Un némesis gruñe', 'Un némésis gronde', 'Ein Erzfeind knurrt', 'Una nemesi ringhia', 'Заклятый враг рычит', '宿敌咆哮', '宿敵が唸る'],
    'nemesis.taunt.hunter': ['A nemesis chants the creed', 'Um Nêmesis entoa o credo', 'Un némesis entona el credo', 'Un némésis psalmodie le credo', 'Ein Erzfeind singt das Credo', 'Una nemesi intona il credo', 'Заклятый враг поёт кредо', '宿敌吟诵信条', '宿敵が信条を唱える'],
    'raid.horn.vampire': ['A house bell tolls', 'O sino de uma casa dobra', 'Dobla la campana de una casa', 'Le glas d’une maison sonne', 'Die Glocke eines Hauses läutet', 'Rintocca la campana di una casata', 'Бьёт колокол дома', '家族丧钟鸣响', '一族の鐘が鳴る'],
    'raid.horn.wolf': ['A pack howls for war', 'Uma matilha uiva para a guerra', 'Una manada aúlla a la guerra', 'Une meute hurle à la guerre', 'Ein Rudel heult zum Krieg', 'Un branco ulula alla guerra', 'Стая воет к войне', '狼群战嚎', '群れが戦いに吠える'],
    'raid.horn.hunter': ['A war horn sounds', 'Uma trompa de guerra soa', 'Suena un cuerno de guerra', 'Un cor de guerre retentit', 'Ein Kriegshorn erschallt', 'Risuona un corno di guerra', 'Трубит боевой рог', '战号响起', '戦の角笛が響く'],
    'blood.submerge': ['Blood closes overhead', 'O sangue se fecha por cima', 'La sangre se cierra sobre ti', 'Le sang se referme au-dessus', 'Blut schlägt über dir zusammen', 'Il sangue si richiude sopra', 'Кровь смыкается над головой', '鲜血没顶', '血が頭上を覆う'],
    'footstep.flesh': ['Footsteps on flesh', 'Passos sobre carne', 'Pasos sobre carne', 'Pas sur la chair', 'Schritte auf Fleisch', 'Passi sulla carne', 'Шаги по плоти', '踏在血肉上的脚步', '肉を踏む足音'],
    'footstep.bone': ['Footsteps on bone', 'Passos sobre ossos', 'Pasos sobre huesos', 'Pas sur les os', 'Schritte auf Knochen', 'Passi sulle ossa', 'Шаги по костям', '踏在骨上的脚步', '骨を踏む足音'],
    'footstep.ash': ['Footsteps in ash', 'Passos nas cinzas', 'Pasos en la ceniza', 'Pas dans la cendre', 'Schritte in Asche', 'Passi nella cenere', 'Шаги по пеплу', '踏在灰烬上的脚步', '灰を踏む足音'],
    'footstep.glass': ['Footsteps on glass', 'Passos sobre vidro', 'Pasos sobre vidrio', 'Pas sur le verre', 'Schritte auf Glas', 'Passi sul vetro', 'Шаги по стеклу', '踏在玻璃上的脚步', 'ガラスを踏む足音'],
    'gehena.choir': ['A distant choir', 'Um coro distante', 'Un coro lejano', 'Un chœur lointain', 'Ein ferner Chor', 'Un coro lontano', 'Далёкий хор', '远处的合唱', '遠くの聖歌'],
    'gehena.creak': ['Something wet creaks', 'Algo úmido range', 'Algo húmedo cruje', 'Quelque chose d’humide grince', 'Etwas Feuchtes knarrt', 'Qualcosa di umido scricchiola', 'Что-то влажно скрипит', '湿软之物吱呀作响', '濡れた何かが軋む'],
    'gehena.whisper': ['Voices whisper', 'Vozes sussurram', 'Unas voces susurran', 'Des voix murmurent', 'Stimmen flüstern', 'Voci sussurrano', 'Голоса шепчут', '低语声', '声が囁く'],
    'gehena.drip': ['Something drips', 'Algo goteja', 'Algo gotea', 'Quelque chose goutte', 'Etwas tropft', 'Qualcosa gocciola', 'Что-то капает', '滴落声', '何かが滴る'],
    'gehena.ash': ['Ash shifts', 'As cinzas se movem', 'La ceniza se remueve', 'La cendre glisse', 'Asche rieselt', 'La cenere si smuove', 'Пепел шевелится', '灰烬簌簌', '灰が流れる'],
    'gehena.glass': ['Glass sings', 'O vidro canta', 'El vidrio canta', 'Le verre chante', 'Glas singt', 'Il vetro canta', 'Стекло поёт', '玻璃鸣响', 'ガラスが歌う'],
    'gehena.ice': ['Ice groans', 'O gelo geme', 'El hielo gime', 'La glace gémit', 'Eis ächzt', 'Il ghiaccio geme', 'Лёд стонет', '冰层呻吟', '氷が呻く'],
    'gehena.bones': ['Bones settle', 'Ossos se acomodam', 'Los huesos se asientan', 'Des os se tassent', 'Knochen setzen sich', 'Le ossa si assestano', 'Кости оседают', '骸骨松动', '骨が崩れる音'],
}


def main():
    for i, lang in enumerate(ORDER):
        p = LANG / (lang + '.json')
        have = json.loads(p.read_text(encoding='utf8'))
        part = {'subtitles.noctis.' + k: v[i] for k, v in T.items() if 'subtitles.noctis.' + k not in have}
        if not part:
            print(f'{lang}: nothing to add')
        elif lang == 'en_us':
            raw = p.read_bytes().decode('utf8')
            have.update(part)
            text = json.dumps(have, indent=2, ensure_ascii=False)  # original key order: other tools and people edit this file
            if '\r\n' in raw: text = text.replace('\n', '\r\n')
            if raw.endswith('\n'): text += '\r\n' if raw.endswith('\r\n') else '\n'
            if p.read_bytes().decode('utf8') != raw: sys.exit('en_us.json changed while we were working: run again')
            p.write_bytes(text.encode('utf8'))
            print(f'en_us: +{len(part)} keys')
        else:
            with tempfile.NamedTemporaryFile('w', suffix='.json', delete=False, encoding='utf8') as f:
                json.dump(part, f, ensure_ascii=False)
            r = subprocess.run([sys.executable, str(ROOT / 'tools/i18n_check.py'), '--lang', lang, '--merge', f.name], cwd=ROOT)
            Path(f.name).unlink()
            if r.returncode: sys.exit(f'{lang}: merge refused')


if __name__ == '__main__':
    main()
