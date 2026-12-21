"""Brazilian Portuguese for the living world (docs/FACTION_AI.md section 14): English text -> pt_br, merged with
tools/i18n_check.py. Run `python tools/i18n.py` first so that the English keys exist, then

  python tools/i18n_realm_pt.py          write the translations that are missing and report any English string with no entry

The English strings are the source of truth (Realm.java, Economy.java, Parties.java, Director.java, Diplomacy.java,
RealmCommand.java, RealmNet/ClansScreen, Territory.java, Gossip.java); a string that is not listed is reported and not merged.
"""
import json
import subprocess
import sys
from pathlib import Path

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / 'tools'))
import i18n  # noqa: E402

PT = {
    # the chronicle (Realm.Ch)
    '%1$s: %3$s has its %4$s again.': '%1$s: %3$s voltou a ter %4$s.',
    '%1$s: %3$s is short of %4$s.': '%1$s: %3$s está sem %4$s.',
    '%1$s and %2$s signed a truce for %4$s days.': '%1$s e %2$s assinaram uma trégua de %4$s dias.',
    '%1$s and %2$s opened a trade route to %3$s.': '%1$s e %2$s abriram uma rota de comércio até %3$s.',
    '%1$s and %2$s made peace.': '%1$s e %2$s fizeram as pazes.',
    '%1$s and %2$s swore an alliance.': '%1$s e %2$s juraram uma aliança.',
    '%1$s and %2$s signed an accord of trade and passage.': '%1$s e %2$s assinaram um acordo de comércio e passagem.',
    '%1$s broke its treaty with %2$s.': '%1$s rompeu o tratado com %2$s.',
    '%1$s called a crusade against %2$s.': '%1$s convocou uma cruzada contra %2$s.',
    '%1$s caught a spy of %2$s near %3$s.': '%1$s pegou um espião de %2$s perto de %3$s.',
    '%1$s declared war on %2$s: %4$s.': '%1$s declarou guerra a %2$s: %4$s.',
    '%1$s eases its road tolls.': '%1$s aliviou os pedágios das estradas.',
    '%1$s has lost its leader.': '%1$s perdeu o seu líder.',
    '%1$s held a blood feast at %3$s.': '%1$s deu um banquete de sangue em %3$s.',
    '%1$s held a hunt moot at %3$s.': '%1$s reuniu uma assembleia de caça em %3$s.',
    '%1$s hunted monsters near %3$s.': '%1$s caçou monstros perto de %3$s.',
    '%1$s is readying for war with %2$s.': '%1$s se prepara para a guerra contra %2$s.',
    '%1$s is seeking peace with %2$s.': '%1$s busca a paz com %2$s.',
    '%1$s is starving.': '%1$s passa fome.',
    '%1$s is weak and its walls are undermanned.': '%1$s está fraca e suas muralhas têm poucos homens.',
    '%1$s kept a festival at %3$s.': '%1$s fez um festival em %3$s.',
    '%1$s lays siege to %3$s.': '%1$s cerca %3$s.',
    '%1$s lost its leader and chose another.': '%1$s perdeu o seu líder e escolheu outro.',
    '%1$s raises its road tolls to %4$s percent.': '%1$s elevou os pedágios das estradas para %4$s por cento.',
    '%1$s took ground from %2$s near %3$s.': '%1$s tomou terreno de %2$s perto de %3$s.',
    '%2$s has raided %1$s.': '%2$s saqueou %1$s.',
    '%2$s paid tribute to %1$s.': '%2$s pagou tributo a %1$s.',
    '%2$s relieved the siege of %3$s.': '%2$s levantou o cerco de %3$s.',
    '%2$s sued for peace and pays %1$s tribute.': '%2$s pediu paz e paga tributo a %1$s.',
    '%3$s fell to %1$s.': '%3$s caiu para %1$s.',
    'A breach of the Masquerade near %3$s alarmed %1$s.': 'Uma quebra da Máscara perto de %3$s alarmou %1$s.',
    'A caravan of %1$s was robbed near %3$s by a stranger.': 'Uma caravana de %1$s foi roubada perto de %3$s por um forasteiro.',
    'A caravan of %1$s was lost on the road near %3$s.': 'Uma caravana de %1$s se perdeu na estrada perto de %3$s.',
    'A coup shook %1$s.': 'Um golpe abalou %1$s.',
    'A false rumour pushed %1$s toward war with %2$s.': 'Um falso rumor empurrou %1$s para a guerra contra %2$s.',
    'A marriage binds %1$s and %2$s.': 'Um casamento une %1$s e %2$s.',
    'A new alpha rules %1$s after a challenge.': 'Um novo alfa governa %1$s depois de um desafio.',
    'A rich harvest fills the stores of %1$s.': 'Uma colheita farta enche os celeiros de %1$s.',
    'A stranger killed a guard of %1$s near %3$s.': 'Um forasteiro matou um guarda de %1$s perto de %3$s.',
    'A war host of %1$s is mustering against %3$s.': 'Uma hoste de guerra de %1$s se reúne contra %3$s.',
    'Blight struck the fields of %1$s.': 'A praga atingiu os campos de %1$s.',
    'Border incident between %1$s and %2$s near %3$s.': 'Incidente de fronteira entre %1$s e %2$s perto de %3$s.',
    'Plague broke out in %3$s (%1$s).': 'A peste irrompeu em %3$s (%1$s).',
    'Raiders of %2$s took a caravan of %1$s near %3$s.': 'Saqueadores de %2$s tomaram uma caravana de %1$s perto de %3$s.',
    'Relief reached %3$s: %1$s sent supplies.': 'O socorro chegou a %3$s: %1$s enviou suprimentos.',
    'Soldiers of %1$s defected to %2$s at %3$s.': 'Soldados de %1$s desertaram para %2$s em %3$s.',
    'The alpha of %1$s beat a challenger of the pack.': 'O alfa de %1$s derrotou um desafiante da matilha.',
    'The elders of %1$s called a court at %3$s.': 'Os anciãos de %1$s convocaram uma corte em %3$s.',
    'The inquest of %1$s purged %3$s.': 'A inquisição de %1$s expurgou %3$s.',
    'The leader of %1$s was murdered. Suspicion falls on %2$s.': 'O líder de %1$s foi assassinado. A suspeita recai sobre %2$s.',
    'The marriage between %1$s and %2$s ended in scandal.': 'O casamento entre %1$s e %2$s terminou em escândalo.',
    'The orders of %1$s muster at %3$s.': 'As ordens de %1$s se reúnem em %3$s.',
    'The plague in %3$s has passed.': 'A peste em %3$s passou.',
    'The siege of %3$s was broken.': 'O cerco de %3$s foi rompido.',
    'The treaty between %1$s and %2$s ran out.': 'O tratado entre %1$s e %2$s expirou.',
    'The war between %1$s and %2$s ended in exhaustion.': 'A guerra entre %1$s e %2$s terminou por exaustão.',
    # event names and omens
    'Alpha challenge': 'Desafio do alfa',
    'Assassination': 'Assassinato',
    'Blight': 'Praga',
    'Blood feast': 'Banquete de sangue',
    'Coup': 'Golpe',
    'Court': 'Corte',
    'Defection': 'Deserção',
    'Festival': 'Festa',
    'Harvest': 'Colheita',
    'Hunt': 'Caçada',
    'Hunt moot': 'Assembleia de caça',
    'Inquisition': 'Inquisição',
    'Muster': 'Convocação',
    'Plague': 'Peste',
    'Scheme': 'Conspiração',
    '%s: a black rider was seen leaving %s.': '%s: um cavaleiro negro foi visto saindo de %s.',
    '%s: banners and wagons fill the yards of %s.': '%s: estandartes e carroças enchem os pátios de %s.',
    '%s: bells ring over %s. The inquest has come.': '%s: sinos dobram sobre %s. A inquisição chegou.',
    '%s: hounds and horns gather at %s.': '%s: cães e trompas se reúnem em %s.',
    '%s: howls answer one another around %s.': '%s: uivos respondem uns aos outros ao redor de %s.',
    '%s: lanterns are strung through %s.': '%s: lanternas são penduradas por %s.',
    '%s: messengers hurry out of %s with sealed letters.': '%s: mensageiros saem apressados de %s com cartas lacradas.',
    '%s: soldiers at %s whisper of leaving.': '%s: soldados em %s sussurram sobre partir.',
    '%s: swords are sharpened in the halls of %s.': '%s: espadas são afiadas nos salões de %s.',
    '%s: the cellars of %s are opened for a feast.': '%s: as adegas de %s são abertas para um banquete.',
    '%s: the elders are riding to %s.': '%s: os anciãos cavalgam para %s.',
    '%s: the fields near %s are heavy with grain.': '%s: os campos perto de %s pesam de grãos.',
    '%s: the fields near %s turn black.': '%s: os campos perto de %s escurecem.',
    '%s: the pack of %s circles its alpha.': '%s: a matilha de %s cerca o seu alfa.',
    '%s: the sick are carried out of %s.': '%s: os doentes são carregados para fora de %s.',
    # goods, sites, goals, phases, parties
    'food': 'comida',
    'blood': 'sangue',
    'steel': 'aço',
    'silver': 'prata',
    'relics': 'relíquias',
    'market': 'mercado',
    'farm': 'fazenda',
    'fortress': 'fortaleza',
    'shrine': 'santuário',
    'forge': 'forja',
    'camp': 'acampamento',
    'outpost': 'posto avançado',
    'plunder': 'saque',
    'claim land': 'tomar terras',
    'revenge': 'vingança',
    'purge the unclean': 'purgar os impuros',
    'drive them out': 'expulsá-los',
    'make them kneel': 'fazê-los se ajoelhar',
    'Truce': 'Trégua',
    'Accord': 'Acordo',
    'Alliance': 'Aliança',
    'Tribute': 'Tributo',
    'Marriage': 'Casamento',
    'Mustering': 'Reunindo tropas',
    'Marching': 'Em marcha',
    'Besieging': 'Sitiando',
    'Assault': 'Assalto',
    'Caravan': 'Caravana',
    'War host': 'Hoste de guerra',
    'Relief column': 'Coluna de socorro',
    'the wilds': 'os ermos',
    'Caravan Guard': 'Guarda de caravana',
    'War Host': 'Hoste de guerra',
    'omen': 'presságio',
    'under way': 'em curso',
    'Relief Soldier': 'Soldado de socorro',
    '%s §7• Caravaneer': '%s §7• Caravaneiro',
    '%s §7• %s': '%s §7• %s',
    '%s §7%s': '%s §7%s',
    'The caravan reached %s. %s pays you %s silver.': 'A caravana chegou a %s. %s paga a você %s de prata.',
    'You took the cart of %s. They will hear of it.': 'Você tomou a carroça de %s. Eles vão saber disso.',
    # territory
    'Contested ground: %s and %s': 'Terra disputada: %s e %s',
    'Lands of %s': 'Terras de %s',
    'Lands of %s • %s': 'Terras de %s • %s',
    'they are looking for you': 'estão procurando você',
    'they watch you': 'estão de olho em você',
    'at war': 'em guerra',
    'tolls are high': 'os pedágios estão altos',
    # commands
    'Economy of the factions (stock / reserve; ! lacks, + has plenty)': 'Economia das facções (estoque / reserva; ! em falta, + em abundância)',
    '%s §7%s toll %s%% prices %s%% famine %s': '%s §7%s pedágio %s%% preços %s%% fome %s',
    '%s §7%s food %s blood %s steel %s silver %s • morale %s unrest %s damage %s': '%s §7%s comida %s sangue %s aço %s prata %s • moral %s inquietação %s dano %s',
    'mood: fear %s anger %s hope %s, spies %s, stance %s': 'ânimo: medo %s raiva %s esperança %s, espiões %s, postura %s',
    'Relations (value, pull on the natural value; W war, T truce, A accord, L alliance, M marriage)': 'Relações (valor, puxão sobre o valor natural; W guerra, T trégua, A acordo, L aliança, M casamento)',
    '%s: %s and %s, %s days left%s': '%s: %s e %s, faltam %s dias%s',
    ' %s a day of %s': ' %s por dia de %s',
    'No treaty stands.': 'Nenhum tratado vigora.',
    'No war is being fought.': 'Nenhuma guerra está sendo travada.',
    '%s against %s: %s, day %s, score %s, %s battles': '%s contra %s: %s, dia %s, placar %s, %s batalhas',
    'Siege of %s by %s: %s, force %s against %s, %s steps': 'Cerco de %s por %s: %s, força %s contra %s, %s passos',
    'Nobody is on the road.': 'Ninguém está na estrada.',
    '%s of %s: %s to %s, %s%% of the road, %s men, %s bodies, near %s, %s': '%s de %s: %s para %s, %s%% da estrada, %s homens, %s corpos, perto de %s, %s',
    'Director: %s events so far, %s alive': 'Diretor: %s eventos até agora, %s em curso',
    'cooling:%s': 'em espera:%s',
    'Day %s  ': 'Dia %s  ',
    'Nothing has been written yet.': 'Nada foi escrito ainda.',
    'Nothing is whispered.': 'Nada é sussurrado.',
    '%s §7truth %s, told %s times, heard by %s': '%s §7verdade %s, contado %s vezes, ouvido por %s',
    'Realm cost since the server started (ms per call, mean and slowest)': 'Custo do reino desde que o servidor iniciou (ms por chamada, média e pior)',
    '%s: %s mean, %s slowest, %s calls': '%s: %s de média, %s no pior caso, %s chamadas',
    'Simulated %s days of a synthetic world (this world has too few settlements)': 'Simulados %s dias de um mundo sintético (este mundo tem poucos assentamentos)',
    'Simulated %s days on a copy of this world': 'Simulados %s dias em uma cópia deste mundo',
    'Every invariant held.': 'Todas as invariantes se mantiveram.',
    # whispers
    '“%s”': '“%s”',
    '“They whisper that %s”': '“Sussurram que %s”',
    '“I would not swear to it, but people say: %s”': '“Eu não juraria, mas dizem por aí: %s”',
    # the World tab
    'World': 'Mundo',
    'Reading the lay of the land...': 'Lendo o desenho das terras...',
    'Here: %s': 'Aqui: %s',
    'Tolls %s%%  ·  prices %s%%': 'Pedágios %s%%  ·  preços %s%%',
    'They are hunting you here.': 'Eles caçam você aqui.',
    'They watch you here.': 'Eles vigiam você aqui.',
    'They have no quarrel with you.': 'Eles não têm rixa com você.',
    'Nobody holds this ground.': 'Ninguém domina esta terra.',
    'Key: hatched ground is fought over; orange towns burn or are besieged; gold, green and red marks are caravans, relief columns and war hosts.': 'Legenda: terra hachurada é disputada; vilas laranja queimam ou estão sitiadas; marcas douradas, verdes e vermelhas são caravanas, colunas de socorro e hostes de guerra.',
    'Under way': 'Em curso',
    'Nothing stirs.': 'Nada se move.',
    'The nine': 'Os nove',
    '%s towns': '%s vilas',
    '%s%% strength': '%s%% de força',
    ' · at war': ' · em guerra',
    ' · tolls %s%%': ' · pedágios %s%%',
    'Treaties': 'Tratados',
    '%s: %s and %s, %s days left': '%s: %s e %s, faltam %s dias',
    'Wars and sieges': 'Guerras e cercos',
    'Nobody is fighting.': 'Ninguém está lutando.',
    '%s against %s: %s, day %s (%s)': '%s contra %s: %s, dia %s (%s)',
    'the attacker leads': 'o atacante leva vantagem',
    'the defender leads': 'o defensor leva vantagem',
    'undecided': 'indefinido',
    '%s: %s, %s against %s': '%s: %s, %s contra %s',
    'On the roads': 'Nas estradas',
    '%s of %s: %s to %s, %s%% of the way': '%s de %s: %s para %s, %s%% do caminho',
    'Chronicle of the realm': 'Crônica do reino',
    '%s: %s at %s (%s)': '%s: %s em %s (%s)',
}


def main():
    en = json.loads((root / 'src/main/resources/assets/noctis/lang/en_us.json').read_text(encoding='utf8'))
    pt = json.loads((root / 'src/main/resources/assets/noctis/lang/pt_br.json').read_text(encoding='utf8'))
    by_text = {}
    for k, v in en.items():
        if k.startswith('noctis.t.') and k not in pt:
            by_text.setdefault(v, []).append(k)
    part = {}
    missing = []
    for text, keys in by_text.items():
        # the English in en_us.json has its leading colour code removed and its percent signs unescaped; the table uses the source text
        hit = None
        for src, tr in PT.items():
            if i18n.esc(src) == text:
                hit = i18n.esc(tr) if i18n.lead(src) == '' else tr
                if i18n.lead(src):
                    hit = i18n.esc(tr)
                break
        if hit is None:
            missing.append(text)
            continue
        for k in keys:
            part[k] = hit
    if missing:
        print('i18n_realm_pt: no Portuguese for %d strings:' % len(missing))
        for m in missing[:40]:
            print('  ', repr(m))
    out = root / 'build/realm_pt_part.json'
    out.parent.mkdir(exist_ok=True)
    out.write_text(json.dumps(part, ensure_ascii=False, indent=1), encoding='utf8')
    print('i18n_realm_pt: %d translations ready' % len(part))
    if part:
        subprocess.run([sys.executable, '-I', str(root / 'tools/i18n_check.py'), '--lang', 'pt_br', '--merge', str(out)], check=False)


if __name__ == '__main__':
    main()
