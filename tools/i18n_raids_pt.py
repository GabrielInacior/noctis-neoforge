"""Brazilian Portuguese for the attacks on settlements (docs/FACTION_AI.md section 15): English text -> pt_br, merged into
pt_br.json. Run `python tools/i18n.py` first so that the English keys exist, then `python tools/i18n_raids_pt.py`.
The English strings are the source of truth (Assaults.java, Realm.java).
"""
import json
from pathlib import Path

root = Path(__file__).resolve().parents[1]

PT = {
    '%1$s sent an ultimatum to %3$s. The cause: %4$s.': '%1$s mandou um ultimato %3$s. O motivo: %4$s.',
    '%3$s held against %1$s, and buried many.': '%3$s resistiu a %1$s, e enterrou muita gente.',
    'a broken treaty': 'um tratado rompido',
    'a crusade': 'uma cruzada',
    'A messenger of %s cries an ultimatum: %s (held by %s) is to be attacked. The cause: %s.': 'Um mensageiro de %s anuncia um ultimato: %s (nas mãos de %s) será atacada. O motivo: %s.',
    'a sworn vengeance': 'uma vingança jurada',
    'a war over land': 'uma guerra por território',
    'Days before the assault: about %s. The town is at %s, %s.': 'Dias até o ataque: cerca de %s. A cidade fica em %s, %s.',
    'an old grudge': 'um rancor antigo',
    "At the host's home or beside its column: weaken it, if you are not caught.": 'Na base da hoste ou junto à coluna: enfraqueça-a, se não for pego.',
    'Battle report • %s • %s': 'Relatório de batalha • %s • %s',
    'Buy them off: %s silver': 'Subornar: %s pratas',
    'empty stores': 'despensas vazias',
    'Fight for the host when the assault comes.': 'Lute pela hoste quando o ataque vier.',
    'Fight for the town when the assault comes.': 'Lute pela cidade quando o ataque vier.',
    "Get close to their stores: at the host's home before it leaves, or beside its column.": 'Chegue perto dos suprimentos: na base da hoste antes da partida, ou junto à coluna.',
    'In the town: its guard makes ready.': 'Na cidade: a guarda se prepara.',
    "In the town or at the host's home: they may turn back.": 'Na cidade ou na base da hoste: eles podem recuar.',
    'Join the attackers': 'Juntar-se aos atacantes',
    'No town you know of is threatened.': 'Nenhuma cidade que você conhece está ameaçada.',
    'Outrider': 'Batedor',
    'Prisoner': 'Prisioneiro',
    '%s against %s. The cause: %s.': '%s contra %s. O motivo: %s.',
    '%s is coming for %s (held by %s). The cause: %s.': '%s está vindo atrás de %s (nas mãos de %s). O motivo: %s.',
    '%s is said to lead the host.': 'Dizem que %s comanda a hoste.',
    '%s is under threat': '%s está sob ameaça',
    '%s laughs at your silver. Keep it.': '%s ri da sua prata. Fique com ela.',
    '%s now holds the town and posts its own guard.': '%s agora domina a cidade e coloca a própria guarda.',
    '%s of %s attackers fell.': '%s de %s atacantes caíram.',
    '%s prepares for an attack': '%s se prepara para um ataque',
    '%s: %s. Dead: %s. Prisoners: %s.': '%s: %s. Mortos: %s. Prisioneiros: %s.',
    '%s slips away home. %s will hear who opened the door.': '%s escapa de volta para casa. %s vai saber quem abriu a porta.',
    "Townsfolk dead: %s. Taken prisoner to the raiders' home: %s. Prisoners can be freed.": 'Moradores mortos: %s. Levados presos para a base dos atacantes: %s. Os prisioneiros podem ser libertados.',
    '%s • wave %s of %s': '%s • onda %s de %s',
    'Sabotage': 'Sabotar',
    'Shelves are half empty and prices are up until the town recovers.': 'As prateleiras estão meio vazias e os preços altos até a cidade se recuperar.',
    'Soldier': 'Soldado',
    'Stand with the town': 'Defender a cidade',
    'That attack is over.': 'Esse ataque já acabou.',
    'The assault on %s begins!': 'Começa o ataque a %s!',
    'The attackers were crushed': 'Os atacantes foram esmagados',
    'The attackers withdrew': 'Os atacantes recuaram',
    'The bell rings. %s makes ready: more guards, and nobody caught asleep.': 'O sino toca. %s se prepara: mais guardas, e ninguém pego dormindo.',
    'The host of %1$s was crushed before %3$s.': 'A hoste de %1$s foi esmagada diante %3$s.',
    'The host of %1$s turned away from %3$s.': 'A hoste de %1$s desistiu %3$s.',
    'The silver is taken and the host is called home.': 'Eles aceitam a prata e a hoste é chamada de volta.',
    'The stores burn, but you were seen. %s will remember.': 'Os suprimentos queimam, mas você foi visto. %s não vai esquecer.',
    'The town held': 'A cidade resistiu',
    'The town held, at a terrible price': 'A cidade resistiu, a um preço terrível',
    'The town was sacked': 'A cidade foi saqueada',
    "Their envoys wait in the threatened town and at the host's home. Go to one of them.": 'Os emissários esperam na cidade ameaçada e na base da hoste. Vá até um deles.',
    'They already know.': 'Eles já sabem.',
    'They are watching for you now.': 'Agora estão atentos a você.',
    'They will not hear you again.': 'Eles não vão ouvir você de novo.',
    'Ultimatum': 'Ultimato',
    'Warn them': 'Avisar a cidade',
    'Wet powder, cut straps, spoiled bread: the host is weaker, and nobody saw you.': 'Pólvora molhada, correias cortadas, pão estragado: a hoste está mais fraca, e ninguém viu você.',
    'what a stranger has done': 'o que um forasteiro fez',
    'You must be in the town to warn it.': 'Você precisa estar na cidade para avisá-la.',
    'You need %s silver ingots.': 'Você precisa de %s lingotes de prata.',
    'You will march with %s. Be at the town when the host arrives.': 'Você vai marchar com %s. Esteja na cidade quando a hoste chegar.',
    'You will stand with %s. Be in the town when the host arrives.': 'Você vai lutar ao lado de %s. Esteja na cidade quando a hoste chegar.',
    'Your share: %s silver ingots.': 'Sua parte: %s lingotes de prata.',
    'Your standing with %s rises by %s, and %s will not forget.': 'Sua reputação com %s sobe %s, e %s não vai esquecer.',
    'Your standing with %s rises by %s.': 'Sua reputação com %s sobe %s.',
}


def main():
    path = root / 'src/main/resources/assets/noctis/lang/pt_br.json'
    raw = path.read_bytes()
    nl = '\r\n' if b'\r\n' in raw else '\n'
    data = json.loads(raw.decode('utf-8'))
    en = json.loads((path.parent / 'en_us.json').read_text(encoding='utf-8'))
    # keys hash the source text with its leading colour codes; en_us holds the text without them, so match on the value
    keys = {v: k for k, v in en.items() if k.startswith('noctis.t.')}
    missing = []
    for text, pt in PT.items():
        if text in keys:
            data[keys[text]] = pt
        else:
            missing.append(text)
    out = json.dumps(data, ensure_ascii=False, indent=2, sort_keys=list(data) == sorted(data)) + '\n'
    path.write_bytes(out.replace('\n', nl).encode('utf-8'))
    for m in missing:
        print('not in en_us:', m)


if __name__ == '__main__':
    main()
