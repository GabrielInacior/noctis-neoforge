"""Brazilian Portuguese for targeted quests and open searches (docs/QUESTS.md). Run `python tools/i18n.py` first."""
import json
import subprocess
import sys
from pathlib import Path

root = Path(__file__).resolve().parents[1]

PT = {
    'The trail leads on: the mark on your map has moved.': 'A trilha continua: a marca no seu mapa mudou de lugar.',
    'Any kill counts. They are found in %s: %s.': 'Qualquer abate conta. Eles vivem em %s: %s.',
    'Any kill counts, wherever it happens.': 'Qualquer abate conta, onde quer que aconteça.',
    'Any kill counts, wherever it happens. %s': 'Qualquer abate conta, onde quer que aconteça. %s',
    'Any such kill counts, wherever it happens.': 'Todo abate desse tipo conta, onde quer que aconteça.',
    'Bake it from wheat, or buy it from a farmer.': 'Asse com trigo ou compre de um fazendeiro.',
    'Craft it from flint, stick and feather; skeletons drop it.': 'Fabrique com sílex, graveto e pena; esqueletos também deixam cair.',
    'Craft it from string and honeycomb.': 'Fabrique com linha e favo de mel.',
    'Craft it from sugar cane.': 'Fabrique com cana-de-açúcar.',
    'Dropped by %s.': 'Deixado por %s.',
    'Hunt cattle and cook the meat.': 'Cace gado e cozinhe a carne.',
    'Hunt cattle, horses or llamas.': 'Cace gado, cavalos ou lhamas.',
    'It lies on the marked ground, and it is watched.': 'Está na área marcada, e há quem vigie.',
    'It wakes in its lair, or answers its Trial at a ritual altar.': 'Desperta no próprio covil, ou atende à sua Provação em um altar de rito.',
    'Mine iron ore and smelt it.': 'Minere ferro e funda.',
    'Mine it, or find it in chests.': 'Minere, ou procure em baús.',
    'Mine silver ore underground and smelt it.': 'Minere prata no subsolo e funda.',
    'Nothing hostile walks on Peaceful: raise the difficulty to finish this.': 'Nada hostil anda no Pacífico: aumente a dificuldade para concluir.',
    'Only kills within %s blocks of %s, %s count.': 'Só contam abates a até %s blocos de %s, %s.',
    'Open search': 'Busca livre',
    'Open search: nothing is marked and nothing is summoned. Find it in the world.': 'Busca livre: nada é marcado nem invocado. Encontre pelo mundo.',
    'Open search. %s': 'Busca livre. %s',
    'Pack leader: %s': 'Líder do bando: %s',
    'Rivers and oceans, most at night.': 'Rios e oceanos, mais à noite.',
    'Skeletons drop it, after dark.': 'Esqueletos deixam cair; saem depois de escurecer.',
    'Stand on the marked ground and use it on any block there.': 'Fique na área marcada e use o item em qualquer bloco.',
    'Stand on the marked ground until the count is full.': 'Permaneça na área marcada até completar a contagem.',
    'Swamp huts, or unlit ground at night.': 'Cabanas de pântano, ou chão sem luz à noite.',
    'Targeted': 'Alvo marcado',
    'Targeted: a marked ground. Travel there; nothing happens until you do.': 'Alvo marcado: um lugar no mapa. Viaje até lá; nada acontece antes disso.',
    'Targeted: a particular person, marked on your map.': 'Alvo marcado: uma pessoa específica, indicada no mapa.',
    'The Codex (H) says where to gather it.': 'O Códice (H) diz onde coletar.',
    'the Limiar': 'o Limiar',
    'Their ground is marked near %s, %s. Go there. Kills of them elsewhere do not count.': 'O território deles está marcado perto de %s, %s. Vá até lá. Abates fora dali não contam.',
    'Their ground is marked near %s, %s. They stir there only after dark. Kills of them elsewhere do not count.': 'O território deles está marcado perto de %s, %s. Só se mexem depois de escurecer. Abates fora dali não contam.',
    'Their guards hold their towns and posts; any of them counts.': 'Os guardas deles ocupam suas vilas e postos; qualquer um conta.',
    'They come at night to whoever has not slept for three days.': 'Surgem à noite para quem está há três dias sem dormir.',
    'Tracks, but nothing moves. They stir after dark.': 'Há rastros, mas nada se mexe. Eles saem depois de escurecer.',
    'Trade with villagers, or mine it in the mountains.': 'Negocie com aldeões ou minere nas montanhas.',
    'Travel to the marked ground; your quarry shows itself only when you are close. However it dies by your hand, it counts.': 'Viaje até a área marcada; a presa só aparece quando você chega perto. Se morrer pela sua mão, conta, onde for.',
    'Unlit ground at night, and dark caves, in the Overworld.': 'Chão sem luz à noite e cavernas escuras, na Superfície.',
    'Unlit ground at night; many in the End and the warped forests of the Nether.': 'Chão sem luz à noite; muitos no End e nas florestas distorcidas do Nether.',
    'You have found the camp of %s.': 'Você encontrou o acampamento de %s.',
    'You have found them.': 'Você os encontrou.',
}


def main():
    lang = root / 'src/main/resources/assets/noctis/lang'
    en = json.loads((lang / 'en_us.json').read_text(encoding='utf8'))
    pt = json.loads((lang / 'pt_br.json').read_text(encoding='utf8'))
    part, missing = {}, []
    for key, text in en.items():
        if key in pt:
            continue
        if text in PT:
            part[key] = PT[text]
        else:
            missing.append(text)
    for text in missing:
        print('i18n_hunts_pt: no Portuguese for', repr(text))
    print('i18n_hunts_pt: %d translations ready' % len(part))
    if part:
        out = root / 'build/hunts_pt_part.json'
        out.parent.mkdir(exist_ok=True)
        out.write_text(json.dumps(part, ensure_ascii=False, indent=1), encoding='utf8')
        subprocess.run([sys.executable, '-I', str(root / 'tools/i18n_check.py'), '--lang', 'pt_br', '--merge', str(out)], check=False)


if __name__ == '__main__':
    main()
