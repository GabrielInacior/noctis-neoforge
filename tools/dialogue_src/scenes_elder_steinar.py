"""Steinar Unpaid, Elder of the Draugr Host: the court under the barrow, the siege, the forged receipt and the horse (Phase 4)."""
from dialogue_lib import S, N, O, T


def t(en, pt):
    return T((en, pt))


SCENES = []
CAST = {'steinar': ('Steinar Unpaid, Elder of the Draugr Host', 'cinder', 'a farmer who refused to die because a neighbour owes him a horse; terse, litigious, saga-dry, terrified of ever being paid')}
FLAGS = {
    'steinar_parley': 'before the siege the player promised Steinar that the debt would be entered in the record',
    'steinar_scorned': 'before the siege the player told Steinar nobody owes him a horse',
    'compact_draugr_bond1': 'engine: the player stated the case of the horse correctly (Bond 1 of the Compact with the Draugr)',
    'compact_draugr_bond2': 'engine: the player brought the saddle for the horse (Bond 2)',
    'compact_draugr_bond3': 'engine: the player said what the horse was and was given Steinar\'s Tessera (Bond 3)',
}
RIPPLES = {}
RUMOURS = {}

SCENES.append(S('steinar_audience', 'steinar', {
    'start': N(t("Sit. State your business or state your debt; at this bench the two are one sentence. I am Steinar, and I am owed a grey horse. There is a court of dead men on those benches, and they have been listening to this case for eleven hundred years without once getting bored.",
                 "Sente. Diga o que o traz ou diga o que deve; neste banco as duas coisas são a mesma frase. Sou Steinar, e me devem um cavalo cinzento. Há um tribunal de mortos naqueles bancos, e eles escutam este caso há mil e cem anos sem nunca se entediar."), [
        O(t("Tell me the case.", "Conte-me o caso."), 'case'),
        O(t("What do you want from me?", "O que o senhor quer de mim?"), 'want'),
        O(t("I have brought a saddle.", "Trouxe uma sela."), 'saddle', if_=['flag:compact_draugr_bond1'], show=True,
          why=t("[Bond] state the case correctly first", "[Laço] exponha primeiro o caso corretamente")),
        O(t("Let the record show what the horse was.", "Que o registro diga o que o cavalo foi."), 'owed', if_=['flag:compact_draugr_bond2'], show=True,
          why=t("[Bond] bring the saddle first", "[Laço] traga primeiro a sela")),
    ]),
    'case': N(t("Orm Ketilsson borrowed a grey horse from me at midsummer and died in the autumn without returning it. I do not lie down until I am paid. The horse is in the south pasture. It is not. I do not know where it is, and I would thank you never to find out.",
                "Orm Ketilsson tomou emprestado de mim um cavalo cinzento no meio do verão e morreu no outono sem devolvê-lo. Não me deito até ser pago. O cavalo está no pasto do sul. Não está. Não sei onde está, e agradeceria se você nunca descobrisse."), [
        O(t("Orm Ketilsson. A grey horse, at midsummer.", "Orm Ketilsson. Um cavalo cinzento, no meio do verão."), 'stated', do=['bond:draugr:1', 'esteem:cinder:+5']),
        O(t("What do you want from me?", "O que o senhor quer de mim?"), 'want'),
    ]),
    'stated': N(t("Midsummer, borrowed, grey, autumn. All four, and in the right order. The clerk will enter that you stated it without being asked twice. I will say this much: the last man to try wrapped it in a story and was not sworn. You may stand, and you may keep your hat.",
                  "Meio do verão, emprestado, cinzento, outono. Os quatro, e na ordem certa. O escrivão vai anotar que você o expôs sem ser perguntado duas vezes. Direi só isto: o último que tentou embrulhou tudo numa história e não foi jurado. Pode ficar de pé e manter o chapéu."), [
        O(t("What do you want from me?", "O que o senhor quer de mim?"), 'want'),
        O(t("Thank you, Steinar.", "Agradeço, Steinar."), 'end'),
    ]),
    'want': N(t("Men in my Host who do not let a thing go. And I want none of them ever, under any circumstances, to find that horse. A debt can be carried, but a paid debt is only a hole in the day. See the difference? Then you are halfway to the bench.",
                "Homens na minha Hoste que não deixem coisa nenhuma escapar. E não quero que nenhum deles, jamais, em circunstância alguma, encontre aquele cavalo. Uma dívida se carrega, mas uma dívida paga é só um buraco no dia. Vê a diferença? Então já está a meio caminho do banco."), [
        O(t("I did not come to sit on a bench. Draw.", "Não vim sentar em banco algum. Desembainhe."), 'draw', weight='major'),
        O(t("Tell me the case.", "Conte-me o caso."), 'case'),
    ]),
    'draw': N(t("Then it is not a hearing but an execution, and I have only ever liked the first. The court will rise when I strike the bench. Your small blows will not trouble it; bring the large coin, or bring nothing.",
                "Então não é audiência, é execução, e só gostei sempre da primeira. O tribunal se levanta quando eu bater no banco. Os seus golpes miúdos não o incomodam; traga a moeda grande, ou não traga nada."), [
        O(t("[Draw your blade.]", "[Desembainhar a lâmina.]"), 'end', do=['fight'], weight='major'),
        O(t("Not yet. I have more to ask.", "Ainda não. Tenho mais a perguntar."), 'start'),
    ]),
    'saddle': N(t("A saddle. For a horse that is not found, in a barrow that has none. It is not evidence and it is not payment. It is, you understand, a courtesy to the horse, which has never been offered one. Put it on the bench, and I will not look at it.",
                  "Uma sela. Para um cavalo que não se acha, num cômoro que não tem nenhum. Não é prova nem pagamento. É, entenda, uma gentileza com o cavalo, a quem nunca ofereceram uma. Ponha no banco, e eu não olharei."), [
        O(t("[Set the saddle on the bench.]", "[Pôr a sela no banco.]"), 'set', do=['take:minecraft:saddle*1', 'bond:draugr:2', 'esteem:cinder:+6'], weight='major'),
        O(t("I will bring it another day.", "Trago outro dia."), 'start'),
    ]),
    'set': N(t("It sits on the bench with the stirrups down. Every dead man in the court has turned his head a very little, and not one of them mentions it. Steinar looks at the wall. There is a clerk, he says, who will enter that the court has had a gift. I will enter nothing.",
               "Ela fica no banco com os estribos para baixo. Cada morto do tribunal virou a cabeça um pouquinho, e nenhum menciona. Steinar olha a parede. Há um escrivão, diz, que vai anotar que o tribunal recebeu um presente. Eu não anoto nada."), [
        O(t("Let the record show what the horse was.", "Que o registro diga o que o cavalo foi."), 'owed'),
        O(t("Thank you, Steinar.", "Agradeço, Steinar."), 'end'),
    ]),
    'owed': N(t("The record. Very well. The court will hear it once. If it is wrong, I will have you read the case to the benches from the beginning. If it is right, I have no case, and a man with no case has nothing to lie down for. Say what the horse was.",
                "O registro. Muito bem. O tribunal ouve uma vez. Se estiver errado, você lê o caso aos bancos desde o início. Se estiver certo, não tenho caso, e um homem sem caso não tem por que se deitar. Diga o que o cavalo foi."), [
        O(t("A gift. He never owed you the horse.", "Um presente. Ele nunca lhe devia o cavalo."), 'gift', do=['bond:draugr:3', 'tessera:draugr:given'], weight='major'),
        O(t("A loan, and I will find it for you.", "Um empréstimo, e eu o acho para o senhor."), 'wrong', do=['esteem:cinder:-8']),
        O(t("A theft, by the dead man.", "Um roubo, pelo morto."), 'wrong', do=['esteem:cinder:-4']),
    ]),
    'gift': N(t("A gift, for a girl with the lung sickness, two valleys from a healer. She died anyway, and he could not look at me, or at the horse. So I called it a debt, because it was easier to be owed than thanked. There never was a case. The benches are empty, you will observe, and the court is a draught.",
                "Um presente, para uma menina com a doença do pulmão, a dois vales de um curandeiro. Ela morreu assim mesmo, e ele não conseguia me olhar, nem ao cavalo. Então chamei de dívida, porque era mais fácil ser devido do que ser agradecido. Nunca houve caso. Os bancos estão vazios, repare, e o tribunal é uma corrente de ar."), [
        O(t("Take the tile from the bench.", "Pegar a pedra do banco."), 'end', do=['heir']),
    ]),
    'wrong': N(t("Struck from the record. A debt may be carried, but not found: the horse is not for finding. Go and sit with the benches a while, and think about what a man gives away when he calls it a loan. I am not going anywhere.",
                 "Riscado do registro. Uma dívida se carrega, mas não se acha: o cavalo não é para se achar. Vá se sentar com os bancos um tempo e pense no que um homem entrega quando chama de empréstimo. Eu não vou a lugar nenhum."), end=True),
}, tags=['char:steinar', 'faction:cinder', 'arc:1', 'kind:elder', 'lore', 'trigger:talk', 'wired:seat']))

SCENES.append(S('steinar_pre', 'steinar', {
    'start': N(t("You have walked the whole length of the hall with your hand on your hilt, past a court that has not stood in eleven hundred years. It has noticed. Say what the court is to enter: a hearing, or a debt?",
                 "Você atravessou o salão inteiro com a mão no punho da espada, passando por um tribunal que não se levanta há mil e cem anos. Ele reparou. Diga o que o tribunal deve anotar: uma audiência ou uma dívida?"), [
        O(t("Steinar, I have come to end you.", "Steinar, vim acabar com o senhor."), 'form'),
        O(t("The debt will be entered in the record, whatever it was.", "A dívida será anotada no registro, seja o que tenha sido."), 'kept', do=['flag:steinar_parley', 'esteem:cinder:+3', 'conscience:-1'], weight='major'),
        O(t("Nobody owes you a horse, old man.", "Ninguém lhe deve cavalo nenhum, velho."), 'scorn', do=['flag:steinar_scorned', 'conscience:+1', 'grudge:+3'], weight='major'),
    ]),
    'form': N(t("An execution, then. The court will hear it standing. You have the right to say your name; you have the right to say it only once.",
                "Uma execução, então. O tribunal ouvirá de pé. Você tem o direito de dizer o seu nome; tem o direito de dizê-lo apenas uma vez."), end=True),
    'kept': N(t("Entered. Do you know how long it has been since anyone offered to enter it? I shall try properly to kill you, now, because a man who keeps a record deserves a proper opponent.",
                "Anotada. Sabe há quanto tempo ninguém se oferece para anotá-la? Agora vou me esforçar de verdade para matar você, porque quem mantém um registro merece um oponente à altura."), end=True),
    'scorn': N(t("Then there is no case, and no debt, and no cause for you to be standing in my hall. Be good enough to be struck from it.",
                 "Então não há caso, nem dívida, nem motivo para você estar de pé no meu salão. Tenha a bondade de ser riscado dele."), end=True),
}, tags=['faction:cinder', 'boss:steinar', 'phase:pre', 'kind:boss', 'trigger:boss_pre', 'wired:seat']))

SCENES.append(S('steinar_heist', 'steinar', {
    'start': N(t("He sleeps upright on the bench of the court, the gavel across his knees and a tile of pewter glass tucked under the strap of his yoke like a receipt. On the bench beside him, the clerk's roll is open at one line. The dead men of the court sit with their faces to the wall. The Prince's lamp burns at the door.",
                 "Ele dorme sentado no banco do tribunal, com o martelo nos joelhos e uma pedra de vidro peltre enfiada na correia do jugo como um recibo. No banco ao lado, o rolo do escrivão está aberto numa só linha. Os mortos do tribunal estão sentados de frente para a parede. O lampião do Príncipe arde à porta."), [
        O(t("[Leave a forged receipt in its place, and lift the Tessera.]", "[Deixar um recibo falso no lugar e erguer a Tessera.]"), 'receipt', do=['take:minecraft:paper*1', 'steal'], weight='defining',
          confirm=t("He will wake in two minutes and hunt you for seven nights. Your Prince's Order is spent. You will use a sheet of paper.",
                    "Ele acordará em dois minutos e o caçará por sete noites. A Ordem do seu Príncipe se gasta. Você gastará uma folha de papel.")),
        O(t("[Take the tile without a receipt.]", "[Pegar a pedra sem recibo.]"), 'caught', do=['rouse']),
        O(t("[Put out the clerk's lamp, and go.]", "[Apagar a lamparina do escrivão e ir embora.]"), 'lamp', do=['esteem:cinder:+2', 'conscience:+1']),
    ]),
    'receipt': N(t("The paper fits under the strap as if it were cut for it. The pewter tile comes away without a sound. Under the floor, a bell begins, and in his sleep Steinar says, with weary satisfaction: Entered.",
                   "O papel cabe sob a correia como se tivesse sido cortado para ela. A pedra de peltre sai sem barulho. Sob o chão começa um sino, e dormindo Steinar diz, com cansada satisfação: Anotado."), end=True),
    'caught': N(t("The dead men turn from the wall together. No receipt, says Steinar, opening his eyes, is a theft.",
                  "Os mortos viram juntos da parede. Sem recibo, diz Steinar, abrindo os olhos, é furto."), end=True),
    'lamp': N(t("The clerk's lamp goes dark and the roll goes unread. Steinar sleeps on, and for the first time in eleven hundred years nothing is entered. Your Prince will say nothing. The hall will remember a visitor who kept it quiet.",
                "A lamparina do escrivão apaga e o rolo fica sem leitura. Steinar continua dormindo e, pela primeira vez em mil e cem anos, nada é anotado. O seu Príncipe nada dirá. O salão vai lembrar de um visitante que o manteve em silêncio."), end=True),
}, tags=['char:steinar', 'faction:cinder', 'arc:1', 'kind:elder', 'lore', 'trigger:talk', 'wired:seat']))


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


_gate('steinar_pre', 'start', ('I brought paper. Dictate the debt and I will take it down.', 'Trouxe papel. Dite a dívida que eu escrevo.'),
      'kept', 'item:minecraft:paper*1', ('[Paper] you have nothing to write on', '[Papel] você não tem onde escrever'), do=['flag:steinar_parley', 'esteem:cinder:+3', 'conscience:-1'], weight='major')
_gate('steinar_heist', 'start', ('[Stand the night watch in his place, and leave the tile where it is.]', '[Fazer a vigília no lugar dele e deixar a peça onde está.]'),
      'lamp', 'art:iron_will', ('[Iron Will] you have not learned it', '[Vontade de Ferro] você não aprendeu essa arte'), do=['esteem:cinder:+2', 'conscience:+1'])
