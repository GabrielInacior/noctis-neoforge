"""Brazilian Portuguese for the place-name system's own strings (docs/PLACE_NAMES.md): English text -> pt_br, merged with
tools/i18n_check.py. The descriptors, titles and founding lines (noctis.place.*) are written by tools/place_names.py; this
file covers the T.tr strings of PlaceNames.java, PlaceBook.java and the places that now say "Travel to %s".

  python tools/i18n.py            first, so that the English keys exist
  python tools/i18n_places_pt.py  merge what is missing and report any English string with no entry
"""
import json
import subprocess
import sys
from pathlib import Path

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / 'tools'))
import i18n  # noqa: E402

PT = {
    '%1$s is readying for war with %2$s, and the roads out of %3$s are busy.': '%1$s se prepara para a guerra contra %2$s, e as estradas %3$s estão movimentadas.',
    '%1$s is starving, and the storehouses of %3$s are the first to run dry.': '%1$s passa fome, e os armazéns %3$s são os primeiros a esvaziar.',
    '%1$s is weak, and the walls of %3$s are undermanned.': '%1$s está fraca, e as muralhas %3$s têm poucos homens.',
    '%1$s has lost its leader. They say it happened at %3$s.': '%1$s perdeu o seu líder. Dizem que foi %3$s.',
    '%2$s has raided %1$s, and they say %3$s took the worst of it.': '%2$s saqueou %1$s, e dizem que %3$s sofreu o pior.',
    '%1$s is seeking peace with %2$s, and the envoys are to meet at %3$s.': '%1$s busca a paz com %2$s, e os emissários vão se encontrar %3$s.',
    'Do you keep a record of the places hereabouts?': 'Você guarda um registro dos lugares por aqui?',
    'Gazetteer': 'Registro de Lugares',
    'A record needs something to record. Walk the roads until a place gives you its name, and come back.': 'Um registro precisa de algo a registrar. Percorra as estradas até que um lugar lhe dê o seu nome, e volte.',
    'I keep a ledger of the roads, and the names that sit on them. Read it, and it will fill itself with every place you have walked to. Bring it back and I will ink the new ones.': 'Eu guardo um livro-razão das estradas e dos nomes que se assentam nelas. Leia-o, e ele se enche com cada lugar a que você chegou. Traga-o de volta e eu tinjo os novos.',
    'The scholar brings your Gazetteer up to date.': 'O erudito atualiza o seu Registro de Lugares.',
    'Your Gazetteer is up to date.': '§6O seu Registro de Lugares está em dia.',
    '§l§6Gazetteer§r\n\n§7Nothing is written yet.\n\nWalk to a named place, and its page will be here the next time you open this book.': '§l§6Registro de Lugares§r\n\n§7Nada foi escrito ainda.\n\nChegue a um lugar com nome, e a página estará aqui na próxima vez que você abrir este livro.',
    'Travel to %s (%s, %s)': 'Viaje até %s (%s, %s)',
    'the next settlement down the road': 'o próximo povoado na estrada',
    '§7You have not come to a named place in this dimension yet.': '§7Você ainda não chegou a nenhum lugar com nome nesta dimensão.',
    '§6%s §7(%s, %s), %s blocks': '§6%s §7(%s, %s), a %s blocos',
    '%s places are named.': '%s lugares têm nome.',
    '§6%s §7(%s, %s) %s': '§6%s §7(%s, %s) %s',
    'not yet seen': 'ainda não visto',
    'seen': 'visto',
    '%s places are named, %s in this dimension.': '%s lugares têm nome, %s nesta dimensão.',
    '§l§6Gazetteer§r\n\n§7Kept by %s\n\n%s named places, set down as they were found.\n\nThe proper names are the places\' own. The rest is only what the road teaches.':
        '§l§6Livro de Lugares§r\n\n§7Guardado por %s\n\n%s lugares com nome, anotados à medida que foram achados.\n\nOs nomes próprios são dos próprios lugares. O resto é só o que a estrada ensina.',
    '§l%s§r\n§7%s\n(%s, %s, %s) in %s\n\n§o%s': '§l%s§r\n§7%s\n(%s, %s, %s) em %s\n\n§o%s',
    'the Overworld': 'o Mundo Superior',
    'the Nether': 'o Nether',
    'the End': 'o End',
    '§7The Gazetteer has nothing to write yet. Walk to a named place first.': '§7O Livro de Lugares ainda não tem o que escrever. Vá primeiro a um lugar com nome.',
    '§6You write the Gazetteer: every named place you have found so far.': '§6Você escreve o Livro de Lugares: todos os lugares com nome que achou até agora.',
}


def main():
    en = json.loads((root / 'src/main/resources/assets/noctis/lang/en_us.json').read_text(encoding='utf8'))
    pt = json.loads((root / 'src/main/resources/assets/noctis/lang/pt_br.json').read_text(encoding='utf8'))
    by_text = {}
    for k, v in en.items():
        if k.startswith('noctis.t.') and k not in pt:
            by_text.setdefault(v, []).append(k)
    part, missing = {}, []
    for text, keys in by_text.items():
        hit = None
        for src, tr in PT.items():
            if i18n.esc(src) == text:
                hit = i18n.esc(tr)
                break
        if hit is None:
            missing.append(text)
            continue
        for k in keys:
            part[k] = hit
    if missing:
        print('i18n_places_pt: no Portuguese for %d strings:' % len(missing))
        for m in missing[:40]:
            print('  ', repr(m))
    out = root / 'build/places_pt_part.json'
    out.parent.mkdir(exist_ok=True)
    out.write_text(json.dumps(part, ensure_ascii=False, indent=1), encoding='utf8')
    print('i18n_places_pt: %d translations ready' % len(part))
    if part:
        subprocess.run([sys.executable, '-I', str(root / 'tools/i18n_check.py'), '--lang', 'pt_br', '--merge', str(out)], check=False)


if __name__ == '__main__':
    main()
