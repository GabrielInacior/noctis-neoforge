"""Mother Naamah, Elder of the Lilin Coven: the scriptorium audience, the siege, the sentence she lacks a verb for, and the heist (Phase 4)."""
from dialogue_lib import S, N, O, T


def t(en, pt):
    return T((en, pt))


SCENES = []
CAST = {'naamah': ('Mother Naamah, Elder of the Lilin Coven', 'thorns', 'a grammarian in blood; precise, amused, corrects the listener; has spent nine hundred years writing one sentence addressed to the sun and lacks its verb')}
FLAGS = {
    'naamah_parley': 'before the siege the player promised Mother Naamah to finish her sentence',
    'naamah_scorned': 'before the siege the player told Mother Naamah her sentence would never be read',
    'naamah_wrote': 'the player gave Mother Naamah the verb of her sentence',
    'compact_lilin_bond1': 'engine: the player said the object of Naamah\'s sentence back to her (Bond 1 of the Compact with the Lilin)',
    'compact_lilin_bond2': 'engine: the player read three sentences with Naamah (Bond 2)',
    'compact_lilin_bond3': 'engine: the player gave the verb and was given Naamah\'s Tessera (Bond 3)',
}
RIPPLES = {}
RUMOURS = {}

SCENES.append(S('naamah_audience', 'naamah', {
    'start': N(t("Do not read over my shoulder; it is rude, and, in this room, it works. I am Naamah. I have the vocative, the object and every subordinate clause, and a hole in the middle of the page where the verb belongs. Sit. Everyone who sits here is eventually corrected.",
                 "Não leia por cima do meu ombro; é grosseiro e, nesta sala, funciona. Sou Naamah. Tenho o vocativo, o objeto e todas as orações subordinadas, e um buraco no meio da página onde devia estar o verbo. Sente-se. Quem se senta aqui acaba sendo corrigido."), [
        O(t("What is the sentence?", "Qual é a frase?"), 'sentence'),
        O(t("What do you want from me?", "O que a senhora quer de mim?"), 'want'),
        O(t("Teach me to read it with you.", "Ensine-me a lê-la com a senhora."), 'teach', if_=['flag:compact_lilin_bond1'], show=True,
          why=t("[Bond] say its object back to her first", "[Laço] diga primeiro o objeto dela de volta")),
        O(t("I think I know the verb.", "Acho que sei o verbo."), 'verb', if_=['flag:compact_lilin_bond2'], show=True,
          why=t("[Bond] read three sentences with her first", "[Laço] leia primeiro três frases com ela")),
    ]),
    'sentence': N(t("It is addressed to the sun, in the imperative, and it is nine hundred years long, which is long for an imperative. The object is the daughter of the last field I farmed, standing in it at noon. A sentence with that object and no verb does nothing at all, and I am old enough to find that restful and unbearable.",
                    "É dirigida ao sol, no imperativo, e tem novecentos anos, o que é muito para um imperativo. O objeto é a filha do último campo que lavrei, de pé nele ao meio-dia. Uma frase com esse objeto e sem verbo não faz nada, e eu sou velha o bastante para achar isso tranquilo e insuportável."), [
        O(t("The object is the daughter in the field, at noon.", "O objeto é a filha no campo, ao meio-dia."), 'object', do=['bond:lilin:1', 'esteem:thorns:+5']),
        O(t("What do you want from me?", "O que a senhora quer de mim?"), 'want'),
    ]),
    'object': N(t("Correct, and in the right order, which no one has managed since the last bishop. You may have the lectern by the window; it has the better light, and the plates will not strike you unless you interrupt them. They are my subordinate clauses and they are not patient.",
                  "Correto, e na ordem certa, coisa que ninguém conseguiu desde o último bispo. Pode ficar com o atril da janela; tem a melhor luz, e as placas não o atingem a menos que as interrompa. São as minhas orações subordinadas e não têm paciência."), [
        O(t("What do you want from me?", "O que a senhora quer de mim?"), 'want'),
        O(t("Thank you, Mother.", "Agradeço, Madre."), 'end'),
    ]),
    'want': N(t("A reader. I take sons and daughters and read them while they grow, in case the verb is in their blood, and all of them have been ordinary and have grown up to be happy, which is quite the opposite of a sentence. Be a reader for me, and I will tell you what that is worth.",
                "Um leitor. Pego filhos e filhas e leio enquanto crescem, caso o verbo esteja no sangue deles, e todos foram comuns e cresceram felizes, o que é o contrário de uma frase. Seja um leitor para mim, e direi quanto isso vale."), [
        O(t("I did not come to read. Draw.", "Não vim ler. Desembainhe."), 'draw', weight='major'),
        O(t("What is the sentence?", "Qual é a frase?"), 'sentence'),
    ]),
    'draw': N(t("Then you want the other grammar, the one with the plates. My Court will gather when I close the book. Stand on whichever word is different from the others and you will find the sentence has a hole in it just your size.",
                "Então você quer a outra gramática, a das placas. A minha Corte se reúne quando eu fecho o livro. Pise na palavra que for diferente das outras e verá que a frase tem um buraco do seu exato tamanho."), [
        O(t("[Draw your blade.]", "[Desembainhar a lâmina.]"), 'end', do=['fight'], weight='major'),
        O(t("Not yet. I have more to ask.", "Ainda não. Tenho mais a perguntar."), 'start'),
    ]),
    'teach': N(t("Three sentences, then, in the ring. I will draw them in the floor, as I draw them for the Court, but with no edge in them. One glyph will change colour, then another will take the colour, and that second is the verb. Stand on it when I say. I am not gentle, only literal.",
                 "Três frases, então, no círculo. Vou desenhá-las no chão, como desenho para a Corte, mas sem gume. Um glifo muda de cor, depois outro toma a cor, e esse segundo é o verbo. Pise nele quando eu disser. Não sou gentil, só literal."), [
        O(t("[Take your place in the ring.]", "[Ocupar o lugar no círculo.]"), 'end', do=['read'], weight='major'),
        O(t("Another time, Mother.", "Outra hora, Madre."), 'start'),
    ]),
    'verb': N(t("Then say it, and say it as the daughter said it: one word, across a field, to somebody who could not follow. The sun is not a patient addressee and a wrong verb is only a noise. Which is it?",
                "Então diga, e diga como a filha disse: uma palavra, atravessando um campo, para alguém que não podia segui-la. O sol não é um destinatário paciente e um verbo errado é só barulho. Qual é?"), [
        O(t("Wait.", "Espere."), 'gift', do=['flag:naamah_wrote', 'bond:lilin:3', 'tessera:lilin:given'], weight='major'),
        O(t("Rise.", "Levante."), 'wrong', do=['esteem:thorns:-5']),
        O(t("Burn.", "Queime."), 'wrong', do=['esteem:thorns:-8']),
    ]),
    'gift': N(t("Wait. Of course. Not command, but request: she wanted the sun to hold still so she could be found in it. Nine hundred years, and the verb was a courtesy. Take the tile from the inkwell; it has been steeped so long it will stain you purple. Tell the Hall that Naamah gave it, and finished.",
                "Espere. Claro. Não é ordem, é pedido: ela queria que o sol ficasse parado para que ela fosse achada nele. Novecentos anos, e o verbo era uma gentileza. Pegue a pedra do tinteiro; ficou tanto tempo de molho que vai manchá-lo de roxo. Diga ao Salão que Naamah a deu, e terminou."), [
        O(t("Take the tile.", "Pegar a pedra."), 'end', do=['heir']),
    ]),
    'wrong': N(t("No. That is a noise, and the sun has heard better. Go and stand somewhere with a field in it, and listen for the word somebody called to you once, and the wind took. Come back when you have it.",
                 "Não. Isso é barulho, e o sol já ouviu melhor. Vá para algum lugar com um campo e escute a palavra que alguém lhe gritou uma vez e o vento levou. Volte quando a tiver."), end=True),
}, tags=['char:naamah', 'faction:thorns', 'arc:1', 'kind:elder', 'lore', 'trigger:talk', 'wired:seat']))

SCENES.append(S('naamah_pre', 'naamah', {
    'start': N(t("You come to the scriptorium in iron, a poor punctuation that ends everything and says nothing, so I will have to correct you. The plates are already turning. Do you wish to say anything in the subjunctive before we begin?",
                 "Você vem ao scriptorium de ferro, uma pontuação pobre que encerra tudo e não diz nada, então vou ter de corrigir. As placas já estão girando. Quer dizer algo no subjuntivo antes de começarmos?"), [
        O(t("Mother Naamah, I have come to end you.", "Madre Naamah, vim acabar com a senhora."), 'form'),
        O(t("I will see your sentence finished.", "Vou ver a sua frase terminada."), 'kept', do=['flag:naamah_parley', 'esteem:thorns:+3', 'conscience:-1'], weight='major'),
        O(t("Your sentence will never be read by anyone.", "A sua frase nunca será lida por ninguém."), 'scorn', do=['flag:naamah_scorned', 'conscience:+1', 'grudge:+3'], weight='major'),
    ]),
    'form': N(t("Then watch the floor. One glyph is not like the others; the careless step on the wrong one and mistake a noise for a verb. It is the same error whether it is made in a grammar or a grave.",
                "Então olhe o chão. Um glifo não é como os outros; os descuidados pisam no errado e confundem barulho com verbo. É o mesmo erro, seja numa gramática ou numa cova."), end=True),
    'kept': N(t("Finished. How terribly ambitious. Now I shall have to try properly to kill you, because if I lose to someone with intentions, I will have to read them.",
                "Terminada. Que ambição terrível. Agora terei de me esforçar de verdade para matar você, porque, se eu perder para alguém com intenções, terei de lê-las."), end=True),
    'scorn': N(t("Then it need not trouble you. Kindly stand still, so that I may use you as a full stop.",
                 "Então não precisa se preocupar com ela. Faça a gentileza de ficar parado, para que eu o use como ponto final."), end=True),
}, tags=['faction:thorns', 'boss:naamah', 'phase:pre', 'kind:boss', 'trigger:boss_pre', 'wired:seat']))

SCENES.append(S('naamah_heist', 'naamah', {
    'start': N(t("She has fallen asleep over the page with her quill still wet. The sentence is there, and the long gap in the middle of it, and a tile of violet glass sunk in the inkwell like a coin in a well. Her lips move: ...in the imperative. The Court's lecterns are empty. The plates hang, waiting for the word.",
                 "Ela adormeceu sobre a página com a pena ainda úmida. A frase está ali, e o longo vazio no meio dela, e uma pedra de vidro violeta afundada no tinteiro como uma moeda num poço. Os lábios dela se mexem: ...no imperativo. Os atris da Corte estão vazios. As placas pendem, esperando a palavra."), [
        O(t("[Write 'Wait' into the gap.]", "[Escrever 'Espere' no vazio.]"), 'wait', do=['steal'], weight='defining',
          confirm=t("The ink will give the Tessera up, and she will wake in ninety seconds and hunt you for seven nights. Your Prince's Order is spent.",
                    "A tinta entregará a Tessera, e ela acordará em noventa segundos e o caçará por sete noites. A Ordem do seu Príncipe se gasta.")),
        O(t("[Write 'Rise' into the gap.]", "[Escrever 'Levante' no vazio.]"), 'noise', do=['rouse']),
        O(t("[Reach into the inkwell.]", "[Enfiar a mão no tinteiro.]"), 'noise', do=['rouse']),
        O(t("[Blot the page, and go.]", "[Secar a página e ir embora.]"), 'blot', do=['esteem:thorns:+2', 'conscience:+1']),
    ]),
    'wait': N(t("The nib touches the paper and the word dries before you lift it. The ink in the well goes still, and the tile comes up in your fingers, violet and warm. Under the floor a bell begins. She turns a page in her sleep and says, with great satisfaction, There it is.",
                "O bico da pena toca o papel e a palavra seca antes de você erguê-la. A tinta no poço se aquieta e a pedra sobe entre os seus dedos, violeta e morna. Sob o chão começa um sino. Ela vira uma página dormindo e diz, com grande satisfação: Aí está."), end=True),
    'noise': N(t("The ink rises in the well like a hand. A noise, says Mother Naamah, quite clearly, and opens her eyes.",
                 "A tinta sobe no poço como uma mão. Um barulho, diz Madre Naamah, com toda a clareza, e abre os olhos."), end=True),
    'blot': N(t("You press the page with the heel of your sleeve until it is dry. She smiles in her sleep, and the gap stays a gap. Your Prince will say nothing. The scriptorium will remember who was careful with its paper.",
                "Você pressiona a página com a manga até secar. Ela sorri dormindo, e o vazio continua vazio. O seu Príncipe nada dirá. O scriptorium vai lembrar de quem teve cuidado com o seu papel."), end=True),
}, tags=['char:naamah', 'faction:thorns', 'arc:1', 'kind:elder', 'lore', 'trigger:talk', 'wired:seat']))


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


_gate('naamah_pre', 'start', ('I have read your plates. I want to hear the last word, not stop it.', 'Li as suas placas. Quero ouvir a última palavra, não calar.'),
      'kept', 'level>=30', ('[Blood Level 30] you have not lived enough of it', '[Nível de Sangue 30] ainda falta viver mais disso'), do=['flag:naamah_parley', 'esteem:thorns:+3', 'conscience:-1'], weight='major')
_gate('naamah_heist', 'blot', ('[Ward the page so that nothing spills on the sentence.]', '[Proteger a página com um resguardo, para nada borrar a frase.]'),
      'warded', 'art:sigil_ward', ('[Sigil Ward] you have not learned it', '[Resguardo do Sigilo] você não aprendeu essa arte'),
      reply=('The sigil settles on the margin like a paperweight. In her sleep Mother Naamah corrects its spelling, and lets it stay.', 'O sigilo assenta na margem como um peso de papel. Dormindo, a Mãe Naamah corrige a grafia dele e o deixa ficar.'),
      leave=('[Go.]', '[Ir embora.]'))
