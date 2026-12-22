"""The Vault of the Hall and the arrival in Gehena (Phase 4 leftovers).

The Vault is the room of the fourteenth seat. The player enters it when the Corona is whole and chooses one deed, once: Reign (sit), Release
(leave it empty) or Mend (shut it). The scene only asks; br.noctis.Vault does the rest when the scene ends on `reign`, `release` or `mend`
(SceneTalk.Ended), so the nodes carry no effect of their own. The arrival scenes are opened by Gehena.route the first time a bound player
steps out of the Crimson Gate, one for each pact (vampires come home, wolves come as a war party, hunters come to cross it off).
"""
from dialogue_lib import S, N, O, T


def t(en, pt):
    return T((en, pt))


SCENES = []
CAST = {}
FLAGS = {
    'vault_reign': 'the player sat on the throne of the fourteenth seat and became the Judge of the Compact',
    'vault_release': 'the player left the throne of the fourteenth seat empty and unbound the curse of their pact',
    'vault_mend': 'the player covered the throne of the fourteenth seat and shut the Vault: the Elders sleep',
    'gehena_homecoming': 'a vampire stepped out of the Crimson Gate for the first time and was greeted by the Cradle',
    'gehena_expedition': 'a wolf stepped out of the Crimson Gate for the first time',
    'gehena_crusade': 'a hunter stepped out of the Crimson Gate for the first time',
}
RIPPLES = {}
RUMOURS = {}

TAGS = ['kind:scene', 'lore', 'wired:vault']

SCENES.append(S('vault_throne', 'narrator', {
    'start': N(t("The inlay closes over you like an eyelid. Thirteen chairs of black stone stand round the wall, each with a tile of its Elder's glass burning above it, or a grey frame where nobody is expected. At the far end, on three steps, there is a fourteenth, and it is only a chair; the left arm is worn where a hand used to rest. Nothing in the room is watching you.",
                 "O embutido se fecha sobre você como uma pálpebra. Treze cadeiras de pedra negra cercam a parede, cada uma com a pedra de vidro do seu Ancião ardendo acima, ou uma moldura cinza onde ninguém é esperado. No fundo, sobre três degraus, há uma décima quarta, e é só uma cadeira; o braço esquerdo está gasto onde uma mão costumava descansar. Nada na sala está olhando para você."), [
        O(t("Climb the three steps.", "Subir os três degraus."), 'steps'),
        O(t("Walk the ring of chairs first.", "Andar primeiro pelo círculo das cadeiras."), 'ring'),
        O(t("Not yet.", "Ainda não."), 'later'),
    ], speaker='narrator'),
    'ring': N(t("Each chair is a little too big for the Elder it was made for. You count the grey frames, the ones belonging to the pacts that are not yours, and the lit ones, and you find that the lit ones do not look the way you expected: the tile you broke is cracked in its frame, the tile you took is dark at the edge, the tile you were given sits clear and steady, and none of them is an apology.",
               "Cada cadeira é um pouco grande demais para o Ancião a quem foi feita. Você conta as molduras cinzentas, as dos pactos que não são o seu, e as acesas, e descobre que as acesas não estão como você esperava: a pedra que você quebrou está rachada na moldura, a que você tomou escureceu na borda, a que lhe deram está limpa e firme, e nenhuma delas é um pedido de desculpas."), [
        O(t("Climb the three steps.", "Subir os três degraus."), 'steps'),
    ], speaker='narrator'),
    'steps': N(t("The Seraph kept this chair for an office nobody remembered offering. It was the Compact's judge, who weighed what the Elders did in the dark and answered to the Elders for it, and the Elders were the only ones who could say whether it had done well. Somebody has to decide what the seat is for now. Whatever you do here, you will do once.",
                 "O Serafim guardou esta cadeira para um ofício que ninguém lembrava de ter oferecido. Era o juiz do Pacto, que pesava o que os Anciões faziam no escuro e prestava contas a eles por isso, e os Anciões eram os únicos que podiam dizer se ele fizera bem. Alguém tem de decidir para que serve o assento agora. O que você fizer aqui, fará uma vez."), [
        O(t("Sit. The Houses of my pact will answer to me.", "Sentar. As Casas do meu pacto vão responder a mim."), 'reign', weight='defining',
          confirm=t("The Houses of your pact will hold you as their judge: standing 100 with each, a tenth of every blow from a monster or a boss turned away, and every living Elder is made kin. It cannot be undone.",
                    "As Casas do seu pacto vão tê-lo como juiz: estima 100 com cada uma, um décimo de cada golpe de monstro ou chefe desviado, e cada Ancião vivo se torna parente. Não pode ser desfeito.")),
        O(t("Leave it empty. Let the curse answer to nobody.", "Deixá-la vazia. Que a maldição não responda a ninguém."), 'release', weight='defining',
          confirm=t("The curse of your pact is unbound: the sun cannot burn you and you strike a fifth harder, but every House of your pact becomes your enemy and every living Elder wakes. It cannot be undone.",
                    "A maldição do seu pacto é solta: o sol não pode queimá-lo e você golpeia um quinto mais forte, mas toda Casa do seu pacto vira sua inimiga e todo Ancião vivo acorda. Não pode ser desfeito.")),
        O(t("Cover it with the sheet. Shut the Vault behind me.", "Cobri-la com o lençol. Fechar o Cofre ao sair."), 'mend', weight='defining',
          confirm=t("The Echo is restored and the Elders sleep; no Elder hunts you again, and the seal gives you four hearts of resolve and a slow mending when you are hurt. It cannot be undone.",
                    "O Eco é restaurado e os Anciões dormem; nenhum Ancião volta a caçá-lo, e o selo lhe dá quatro corações de resolução e uma cura lenta quando você está ferido. Não pode ser desfeito.")),
        O(t("Step down. Not today.", "Descer. Hoje não."), 'later'),
    ], speaker='narrator'),
    'reign': N(t("You sit. The chair is cold for the count of three, and then warm for ever, and the thirteen chairs round the wall turn on their feet without a sound until every one of them faces you. A mild voice that is nobody's says: There. That was the whole of the office. Somebody to be looked at, so the rest could be done in the dark. The Houses will hear it as a sentence passed.",
               "Você se senta. A cadeira é fria por três tempos e depois quente para sempre, e as treze cadeiras da parede giram sobre os pés sem som até que todas fiquem de frente para você. Uma voz mansa que não é de ninguém diz: Pronto. Esse era o ofício inteiro. Alguém para ser olhado, para que o resto pudesse ser feito no escuro. As Casas vão ouvi-lo como uma sentença proferida."), end=True, speaker='narrator'),
    'release': N(t("You do not sit. You put your hand flat on the worn arm of the chair and push, and it does not move, and it does not need to. Somewhere above the Hall, a lock that was a very long time in the closing opens in one breath. The sun is a thing that happens to other people now. In every house of your pact, somebody wakes with their hand on a weapon.",
                   "Você não se senta. Põe a mão aberta no braço gasto da cadeira e empurra, e ela não se move, e não precisa. Em algum ponto acima do Salão, uma tranca que demorou muito para fechar se abre num sopro. O sol é uma coisa que acontece com os outros agora. Em cada casa do seu pacto, alguém acorda com a mão numa arma."), end=True, speaker='narrator'),
    'mend': N(t("The sheet is in a niche behind the dais, folded the way one folds the last thing of a dead father's. You draw it over the seat and smooth it flat, and the room breathes out. The Echo, which has been listening at the edge of every conversation you ever had in the Hall, steps back into its altar. In thirteen houses an old person turns over and goes on sleeping.",
               "O lençol está num nicho atrás do estrado, dobrado do jeito que se dobra a última coisa de um pai morto. Você o estende sobre o assento e o alisa, e a sala solta o ar. O Eco, que escutava à margem de cada conversa sua no Salão, recua para dentro do altar. Em treze casas, um velho se vira na cama e continua dormindo."), end=True, speaker='narrator'),
    'later': N(t("The chair does not mind. It has been empty for longer than you have been anything.",
                 "A cadeira não se importa. Está vazia há mais tempo do que você é qualquer coisa."), end=True, speaker='narrator'),
}, tags=TAGS + ['kind:vault', 'trigger:vault']))


def after(deed, en, pt):
    SCENES.append(S('vault_after_' + deed, 'narrator', {
        'start': N(t(en, pt), end=True, speaker='narrator'),
    }, tags=TAGS + ['kind:vault', 'trigger:vault']))


after('reign',
      "The chair is warm. The thirteen chairs round the wall face you and wait to be told what they decided.",
      "A cadeira está quente. As treze cadeiras da parede estão voltadas para você e esperam que lhes digam o que decidiram.")
after('release',
      "The seat is bare. You can tell from the dust that nobody has sat in it; the whole room has been holding still, as in the moment before a window goes.",
      "O assento está nu. Pela poeira se vê que ninguém se sentou nele; a sala inteira está parada, como no instante antes de uma vidraça ceder.")
after('mend',
      "The sheet lies smooth over the seat. Under it, if you listen, something that is almost a snore.",
      "O lençol jaz liso sobre o assento. Por baixo dele, se você prestar atenção, algo que é quase um ronco.")

# ------------------------------------------------------------------ Gehena, the first step out of the Gate

SCENES.append(S('gehena_homecoming', 'narrator', {
    'start': N(t("The Gate lets go of you the way a mother lets go of a coat. The sky is the colour of the inside of an eyelid; the ground has a pulse, slow, under the boots; and the wind carries a smell you had not known you were missing, which is that of every kitchen you were ever hungry in. Nobody greets you. You have the sense, very strongly, that you have been expected for some time, and that it would be rude to say so.",
                 "O Portal solta você como uma mãe solta um casaco. O céu é da cor do avesso de uma pálpebra; o chão tem um pulso, lento, sob as botas; e o vento traz um cheiro que você não sabia que lhe fazia falta, o de toda cozinha em que você já teve fome. Ninguém o recebe. Você tem a sensação, muito forte, de ser esperado faz tempo, e de que seria grosseria dizê-lo."), [
        O(t("Kneel, and let the ground taste you.", "Ajoelhar e deixar o chão provar você."), 'ground', do=['esteem:thorns:+5', 'esteem:pale:+5', 'esteem:cinder:+5', 'flag:gehena_homecoming']),
        O(t("Stand. I was sent for a reason.", "Ficar de pé. Fui enviado por um motivo."), 'stand', do=['flag:gehena_homecoming']),
        O(t("This is not home. Home was the Hall.", "Isto não é um lar. O lar era o Salão."), 'hall', do=['flag:gehena_homecoming', 'conscience:+1']),
    ], speaker='narrator'),
    'ground': N(t("The ground takes a little of you, not unkindly, the way one tastes soup. Three roads begin where there were none a moment ago, one of thorns, one of ash, one that is only a line of pale stones, and each of them is quiet in the way a house is quiet when the mistress has just left the room. The Houses will hear that the blood came back on its own feet.",
                  "O chão toma um pouco de você, sem maldade, do jeito que se prova uma sopa. Três caminhos começam onde há um instante não havia nenhum, um de espinhos, um de cinza, um que é só uma linha de pedras claras, e cada um deles está quieto do jeito que uma casa fica quando a senhora acabou de sair do cômodo. As Casas vão saber que o sangue voltou com os próprios pés."), end=True, speaker='narrator'),
    'stand': N(t("The Cradle waits to see what you will do with the hands. They stay at your sides. After a while the wind finds nothing to correct, and goes by. Somewhere behind the hills a very old person puts down a book without marking the page.",
                 "O Berço espera para ver o que você faz com as mãos. Elas ficam ao lado do corpo. Depois de um tempo o vento não acha o que corrigir, e passa. Em algum lugar atrás das colinas, uma pessoa muito velha pousa um livro sem marcar a página."), end=True, speaker='narrator'),
    'hall': N(t("Then it will be the first thing the Cradle has been told in nine centuries that it does not already know. The red sky does not argue. It lowers, a little, over your shoulders, as a roof does over somebody who has not decided to stay.",
                "Então será a primeira coisa que o Berço ouve em nove séculos que ele ainda não sabia. O céu vermelho não discute. Baixa um pouco sobre os seus ombros, como faz um teto sobre quem ainda não decidiu ficar."), end=True, speaker='narrator'),
}, tags=['kind:scene', 'lore', 'wired:gehena', 'trigger:arrive', 'pact:vampire']))

SCENES.append(S('gehena_expedition', 'narrator', {
    'start': N(t("The Gate spits you onto ground that stinks of old copper and cut meat. You came for a reason and you came by a door that was not made for you. Somewhere in the red hills a horn is blown twice, an answer is blown from a different hill, and you understand that Gehena has been told, by animals, that you are here.",
                 "O Portal o cospe num chão que fede a cobre velho e carne cortada. Você veio por um motivo e por uma porta que não foi feita para você. Em algum ponto das colinas vermelhas um berrante soa duas vezes, outro responde de outra colina, e você entende que Gehena foi avisada, por animais, de que você está aqui."), [
        O(t("Howl once, low, so they know what kind of visitor.", "Uivar uma vez, baixo, para saberem que tipo de visita."), 'howl', do=['flag:gehena_expedition']),
        O(t("Say nothing. Walk.", "Não dizer nada. Andar."), 'walk', do=['flag:gehena_expedition']),
    ], speaker='narrator'),
    'howl': N(t("Nothing answers, and that is not nothing. A pack that has heard another pack announce itself in a country that is not its own does not reply; it counts. You will be counted all the time you are here.",
                "Nada responde, e isso não é nada. Uma matilha que ouve outra se anunciar num país que não é o dela não responde; conta. Você será contado enquanto estiver aqui."), end=True, speaker='narrator'),
    'walk': N(t("The ground is soft and does not keep your prints. It keeps the smell. Whatever hunts here will not need a trail.",
                "O chão é macio e não guarda as suas pegadas. Guarda o cheiro. O que caça aqui não vai precisar de rastro."), end=True, speaker='narrator'),
}, tags=['kind:scene', 'lore', 'wired:gehena', 'trigger:arrive', 'pact:wolf']))

SCENES.append(S('gehena_crusade', 'narrator', {
    'start': N(t("The Gate closes behind you with a noise like a wet cough. This is the cradle of everything you were trained to put down, and it looks, at first glance, like a very beautiful sunset with a mistake in it. The silver at your hip is warm. It has smelt something.",
                 "O Portal se fecha atrás de você com um ruído de tosse úmida. Este é o berço de tudo aquilo que você foi treinado para abater, e à primeira vista parece um pôr do sol muito bonito com um erro dentro. A prata no seu quadril está morna. Sentiu cheiro de alguma coisa."), [
        O(t("Say the office under your breath, and go in.", "Dizer o ofício em voz baixa e entrar."), 'office', do=['flag:gehena_crusade']),
        O(t("Go in without saying it. Words are for the chapel.", "Entrar sem dizê-lo. Palavras são para a capela."), 'plain', do=['flag:gehena_crusade', 'conscience:+1']),
    ], speaker='narrator'),
    'office': N(t("It is a short office. Nobody has ever said it here. The sky does not seem to mind, but the first stone you pass has a very faint, very polite handprint on it, from somebody who was waiting for a conversation.",
                  "É um ofício curto. Ninguém jamais o disse aqui. O céu não parece se importar, mas a primeira pedra por que você passa tem uma marca de mão muito leve, muito educada, de alguém que esperava uma conversa."), end=True, speaker='narrator'),
    'plain': N(t("You go in with your mouth shut and your eyes open, which is what the veterans do. In the Order's own books this is called discretion. In the Cradle's, it is called manners, and it is noted.",
                 "Você entra de boca fechada e olhos abertos, como fazem os veteranos. Nos livros da própria Ordem isso se chama discrição. Nos do Berço, se chama educação, e fica anotado."), end=True, speaker='narrator'),
}, tags=['kind:scene', 'lore', 'wired:gehena', 'trigger:arrive', 'pact:hunter']))


# Gated choices: every scene shows at least one locked reply (docs/DIALOGUE.md). Appended, so option numbers above never move.
from dialogue_lib import N as _N, O as _O, T as _T  # noqa: E402


def _gate(sid, node, text, go, cond, why, do=(), weight='minor', reply=None, leave=None):
    nodes = next(s for s in SCENES if s['id'] == sid)['nodes']
    if leave:  # the node was an ending: it now waits for a last word
        nodes[node]['end'] = False
        nodes[node]['options'].append(_O(_T(leave), 'end'))
    if reply:
        nodes[go] = _N(_T(reply), end=True)
    nodes[node]['options'].append(_O(_T(text), go, if_=[cond], do=list(do), weight=weight, show=True, why=_T(why)))


_gate('vault_throne', 'start', ('Stand in the middle and listen to the chairs first.', 'Parar no centro e escutar as cadeiras antes.'),
      'ring', 'level>=50', ('[Blood Level 50] you have not lived enough of it', '[Nível de Sangue 50] ainda falta viver mais disso'))
_gate('gehena_homecoming', 'start', ('Greet the ground by name, as a guest of long standing would.', 'Saudar o chão pelo nome, como faria uma visita antiga.'),
      'ground', 'level>=65', ('[Blood Level 65] you have not lived enough of it', '[Nível de Sangue 65] ainda falta viver mais disso'), do=['esteem:thorns:+5', 'esteem:pale:+5', 'esteem:cinder:+5', 'flag:gehena_homecoming'])
_gate('gehena_expedition', 'start', ("Call the pack's own note, so they know you are not alone.", 'Soltar o chamado da matilha, para saberem que há mais de um.'),
      'howl', 'art:pack_call', ('[Pack Call] you have not learned it', '[Chamado da Matilha] você não aprendeu essa arte'), do=['flag:gehena_expedition'])
_gate('gehena_crusade', 'start', ('Consecrate the first step, then go in.', 'Consagrar o primeiro passo e então entrar.'),
      'office', 'art:consecrate', ('[Consecrate] you have not learned it', '[Consagrar] você não aprendeu essa arte'), do=['flag:gehena_crusade'])
