"""Creative tab titles in the eight languages (CreativeTabs.java). English comes from the Java source via tools/i18n.py;
this writes only the other languages for those keys and is idempotent: python tools/tabs_lang.py"""
import json
from pathlib import Path

LANG = Path(__file__).resolve().parents[1] / 'src/main/resources/assets/noctis/lang'
P = 'Noctis • '
TABS = {
    'Arsenal & Armor': dict(pt_br='Arsenal e armaduras', es_es='Arsenal y armaduras', fr_fr='Arsenal et armures', de_de='Arsenal & Rüstungen',
                            it_it='Arsenale e armature', ru_ru='Арсенал и броня', zh_cn='军械与盔甲', ja_jp='武器と防具'),
    'Building': dict(pt_br='Construção', es_es='Construcción', fr_fr='Construction', de_de='Bauen', it_it='Costruzione', ru_ru='Строительство', zh_cn='建筑', ja_jp='建築'),
    'Furniture & Light': dict(pt_br='Mobília e luz', es_es='Mobiliario y luz', fr_fr='Mobilier et lumière', de_de='Möbel & Licht',
                              it_it='Arredi e luce', ru_ru='Мебель и свет', zh_cn='家具与照明', ja_jp='家具と照明'),
}


def main():
    en = json.loads((LANG / 'en_us.json').read_text(encoding='utf-8'))
    by_text = {v: k for k, v in en.items()}
    n = 0
    for lang in ['pt_br', 'es_es', 'fr_fr', 'de_de', 'it_it', 'ru_ru', 'zh_cn', 'ja_jp']:
        path = LANG / f'{lang}.json'
        data = json.loads(path.read_text(encoding='utf-8'))
        for name, tr in TABS.items():
            key = by_text.get(P + name)
            if key is None:
                raise SystemExit(f'missing English key for {P + name!r}: run python tools/i18n.py first')
            if data.get(key) != P + tr[lang]:
                data[key] = P + tr[lang]
                n += 1
        path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(f'tabs_lang: {n} entries written')


if __name__ == '__main__':
    main()
