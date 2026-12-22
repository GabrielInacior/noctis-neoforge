"""Baba Rada, Elder of the Strigoi Brood: the cellar audience, the siege, the quiet lift and what the cellar keeps (Phase 4)."""
from dialogue_lib import S, N, O, T


def t(en, pt):
    return T((en, pt))


SCENES = []
CAST = {'rada': ('Baba Rada, Elder of the Strigoi Brood', 'pale', 'sits under the floor of a bakery full of her own descendants; soup, proverbs, a census of everyone she has outlived')}
FLAGS = {
    'rada_crust': 'the player told Baba Rada about the heel of bread on the cellar step (Bond 1)',
    'rada_paid': 'the player answered what Baba Rada is owed and was given her Tessera (Bond 3)',
    'rada_parley': 'before the siege the player promised Baba Rada that her people upstairs would be left alone',
    'rada_scorned': 'before the siege the player told Baba Rada her house would be dug up',
    'compact_strigoi_bond1': 'engine: the player named the bread on the step (Bond 1 of the Compact with the Strigoi)',
    'compact_strigoi_bond2': 'engine: the player held the hatch against three waves (Bond 2)',
    'compact_strigoi_bond3': 'engine: the player answered what Rada is owed and was given her Tessera (Bond 3)',
}
RIPPLES = {}
RUMOURS = {}

SCENES.append(S('rada_audience', 'rada', {
    'start': N(t("Mind the third board; it tells them upstairs that somebody has come down. Sit on the flour sack. Not that one, that one is Aldous. Nobody has seen the sun on this floor since my great-grandmother's time, and I have kept very well in it.",
                 "Cuidado com a terceira tábua; ela avisa o povo lá de cima que alguém desceu. Sente no saco de farinha. Esse não, esse é o Aldous. Ninguém vê o sol neste chão desde o tempo da minha bisavó, e eu me conservei muito bem nele."), [
        O(t("Who lives up there?", "Quem mora lá em cima?"), 'bakery'),
        O(t("What do you want from me?", "O que a senhora quer de mim?"), 'want'),
        O(t("I will hold your hatch for a night, grandmother.", "Eu seguro o seu alçapão por uma noite, vó."), 'hatch', if_=['flag:compact_strigoi_bond1'], show=True,
          why=t("[Bond] tell her about the bread first", "[Laço] fale primeiro do pão")),
        O(t("Tell me what you are owed.", "Diga-me o que lhe devem."), 'owed', if_=['flag:compact_strigoi_bond2'], show=True,
          why=t("[Bond] hold her hatch first", "[Laço] segure primeiro o alçapão dela")),
    ]),
    'bakery': N(t("A bakery. Eleven of my blood that breathe, and a girl who sings flat and leaves a heel of bread on the cellar step, because her mother did, and her mother did. None of them knows for whom. It would be a poor sort of grandmother who said.",
                  "Uma padaria. Onze do meu sangue que respiram, e uma menina que canta desafinado e deixa um pedaço de pão no degrau do porão, porque a mãe dela deixava, e a mãe da mãe. Nenhum sabe para quem. Seria uma péssima avó a que contasse."), [
        O(t("I saw the bread on the step as I came down.", "Vi o pão no degrau quando desci."), 'crust', do=['flag:rada_crust', 'bond:strigoi:1', 'esteem:pale:+5']),
        O(t("What do they bake?", "O que eles assam?"), 'want'),
        O(t("And you cannot eat it.", "E a senhora não pode comê-lo."), 'want'),
    ]),
    'crust': N(t("You looked at the step and did not take it. That is more manners than the last six who came down. Sit, child. The soup has been on since Tuesday, which is when it improves, and you may have the bowl that is not chipped.",
                 "Você olhou o degrau e não pegou. É mais educação do que os últimos seis que desceram. Sente, criança. A sopa está no fogo desde terça, que é quando ela melhora, e você pode ficar com a tigela que não está lascada."), [
        O(t("What do you want from me?", "O que a senhora quer de mim?"), 'want'),
        O(t("Thank you, grandmother.", "Agradeço, vó."), 'end'),
    ]),
    'want': N(t("One of my blood strong enough not to be afraid of the dark under a floor, and soft enough to keep a house of living people and never once be named in it. You do not eat there. You kill what comes down for them. That is the whole rent; the rest I do myself.",
                "Alguém do meu sangue forte o bastante para não temer o escuro sob um assoalho, e mole o bastante para guardar uma casa de gente viva sem nunca ser nomeado nela. Você não come lá. Mata o que desce por eles. Esse é o aluguel inteiro; o resto eu mesma faço."), [
        O(t("I did not come to be anyone's tenant. Draw.", "Não vim ser inquilino de ninguém. Desembainhe."), 'draw', weight='major'),
        O(t("Tell me about the bakery.", "Fale-me da padaria."), 'bakery'),
        O(t("Soup first.", "Sopa primeiro."), 'end'),
    ]),
    'draw': N(t("Then go up the ladder and ask them for a spoon, because you are about to be very hungry. My Court will come when I knock on the floor. Mind the boards; I know them by their names, and so do the roots.",
                "Então suba a escada e peça uma colher a eles, porque você vai ficar com muita fome. A minha Corte vem quando eu bater no chão. Cuidado com as tábuas; eu as conheço pelos nomes, e as raízes também."), [
        O(t("[Draw your blade.]", "[Desembainhar a lâmina.]"), 'end', do=['fight'], weight='major'),
        O(t("Not yet. I have more to ask.", "Ainda não. Tenho mais a perguntar."), 'start'),
    ]),
    'hatch': N(t("Nobody has offered in two hundred years. It is simple: the hatch will rattle, and what is on the other side of it is not for the bakers. Stand under it. Three times it will come. Do not let it past the second step, and do not let it learn who I am.",
                 "Faz duzentos anos que ninguém oferece. É simples: o alçapão vai chacoalhar, e o que estiver do outro lado não é para os padeiros. Fique embaixo dele. Virá três vezes. Não deixe passar do segundo degrau, e não deixe que descubra quem eu sou."), [
        O(t("[Take your place under the hatch.]", "[Tomar posição sob o alçapão.]"), 'end', do=['vigil'], weight='major'),
        O(t("Not tonight, grandmother.", "Hoje não, vó."), 'start'),
    ]),
    'owed': N(t("Owed. Nobody has asked me that since the plague. The Hall wants a tile of its mosaic back, and I would rather give it to someone who asks the right question than to someone who finds the shortest road. So ask it properly: what am I owed?",
                "Devido. Ninguém me pergunta isso desde a peste. O Salão quer de volta uma pedra do mosaico, e eu prefiro dá-la a quem faz a pergunta certa do que a quem acha o caminho mais curto. Então pergunte direito: o que me devem?"), [
        O(t("A heel of bread on the cellar step, once, with your name on it.", "Um pedaço de pão no degrau do porão, uma vez, com o seu nome."), 'gift', do=['flag:rada_paid', 'bond:strigoi:3', 'tessera:strigoi:given'], weight='major'),
        O(t("Every one of the eleven upstairs.", "Todos os onze lá de cima."), 'wrong', do=['esteem:pale:-6']),
        O(t("Your silence.", "O seu silêncio."), 'wrong', do=['esteem:pale:-3']),
    ]),
    'gift': N(t("With my name on it. Yes. I have left it off for three hundred years in case the girl asked. Take the tile from the jar behind the onions; it has been in the dark so long it has gone soft at the edges. Put it where it belongs, and tell the Hall that Rada gave it and was fed.",
                "Com o meu nome. Sim. Deixei de fora por trezentos anos, caso a menina perguntasse. Pegue a pedra do pote atrás das cebolas; ficou tanto tempo no escuro que amoleceu nas bordas. Ponha-a onde é o lugar dela e diga ao Salão que Rada a deu e foi alimentada."), [
        O(t("Take the tile.", "Pegar a pedra."), 'end', do=['heir']),
    ]),
    'wrong': N(t("Wrong, and you know it, and so do the onions. A lost grandmother is owed her name on a crust, no more and no less. Go up and look at the step again. I will be here; I am nearly always here.",
                 "Errado, e você sabe, e as cebolas também. Uma avó perdida deve receber o próprio nome num pão, nem mais nem menos. Suba e olhe o degrau de novo. Eu estarei aqui; estou quase sempre aqui."), end=True),
}, tags=['char:rada', 'faction:pale', 'arc:1', 'kind:elder', 'lore', 'trigger:talk', 'wired:seat']))

SCENES.append(S('rada_pre', 'rada', {
    'start': N(t("You came down with the front of your boots clean, which means you came by the roof, past the cat. Nobody does that to see a woman about soup. The floor has been listening to you for three minutes; I would not take the second step.",
                 "Você desceu com a ponta das botas limpa, o que quer dizer que veio pelo telhado, passando pelo gato. Ninguém faz isso para ver uma velha por causa de sopa. O chão está escutando você há três minutos; eu não daria o segundo passo."), [
        O(t("Baba Rada, I have come to end you.", "Baba Rada, vim acabar com a senhora."), 'form'),
        O(t("Your people upstairs will not be touched.", "O seu povo lá de cima não será tocado."), 'kept', do=['flag:rada_parley', 'esteem:pale:+3', 'conscience:-1'], weight='major'),
        O(t("I will dig up the whole house to find you.", "Vou desenterrar a casa inteira para achá-la."), 'scorn', do=['flag:rada_scorned', 'conscience:+1', 'grudge:+3'], weight='major'),
    ]),
    'form': N(t("Then stand where the boards are sound; it is only manners. They will come up through the floor in a moment, and I should hate for you to be the reason for new floor.",
                "Então fique onde as tábuas estão firmes; é só educação. Daqui a pouco elas sobem pelo chão, e eu detestaria que você fosse o motivo de um assoalho novo."), end=True),
    'kept': N(t("Left alone. They have heard that before, and sometimes it has been true. I shall try properly to kill you now, child, because if I lose to someone who keeps promises I will be unbearable about it.",
                "Deixados em paz. Já ouviram isso antes, e às vezes foi verdade. Agora vou me esforçar de verdade para matar você, criança, porque, se eu perder para alguém que cumpre promessa, ficarei insuportável."), end=True),
    'scorn': N(t("Dig, then. The floor has had worse, and so have the roots. Do mind the third board; it was my mother's.",
                 "Cave, então. O chão já aguentou coisa pior, e as raízes também. Cuidado com a terceira tábua; era da minha mãe."), end=True),
}, tags=['faction:pale', 'boss:rada', 'phase:pre', 'kind:boss', 'trigger:boss_pre', 'wired:seat']))

SCENES.append(S('rada_heist', 'rada', {
    'start': N(t("She sits asleep on the hearthstone with her chin on her chest and a sickle across her knees. Under the hem of her skirt lies a tile of grey glass, furred with root. Above you, through the boards, the bakers are singing, flat. Every plank under your boots has a name, and every name is awake.",
                 "Ela dorme sentada na pedra do fogo, com o queixo no peito e uma foice sobre os joelhos. Sob a barra da saia jaz uma pedra de vidro cinzento, coberta de raiz. Lá em cima, pelas tábuas, os padeiros cantam, desafinados. Cada tábua sob as suas botas tem um nome, e todos os nomes estão acordados."), [
        O(t("[Crouch over her, and lift the Tessera in silence.]", "[Agachar-se sobre ela e erguer a Tessera em silêncio.]"), 'crouch', do=['heist'], weight='defining',
          confirm=t("You must stay crouched and still, or the boards will wake her. Once it is lifted she wakes in ninety seconds and hunts you for seven nights. Your Prince's Order is spent.",
                    "Você precisa ficar agachado e imóvel, ou as tábuas a acordam. Depois de erguida, ela acorda em noventa segundos e o caça por sete noites. A Ordem do seu Príncipe se gasta.")),
        O(t("[Leave a heel of bread on the step, and go.]", "[Deixar um pedaço de pão no degrau, e ir embora.]"), 'bread', do=['esteem:pale:+2', 'conscience:+1']),
    ]),
    'crouch': N(t("You go down on one knee and then lower still, until the sickle is a hand's breadth from your ribs. Her breath smells of cloves and old rain. Do not stand, do not run, do not so much as sigh; the boards are counting you.",
                  "Você se ajoelha e se abaixa mais ainda, até a foice ficar a um palmo das suas costelas. O hálito dela cheira a cravo e chuva velha. Não se levante, não corra, nem suspire; as tábuas estão contando você."), end=True),
    'bread': N(t("The crust is gone by morning. Nobody sees who takes it, though the baker's girl swears the step was warm. Your Prince will say nothing of this; the cellar remembers a visitor who left something, and keeps the door a little looser for them.",
                 "De manhã a casca sumiu. Ninguém viu quem a levou, embora a menina da padaria jure que o degrau estava morno. O seu Príncipe nada dirá; o porão lembra de quem deixou alguma coisa, e mantém a porta um pouco mais frouxa para essa pessoa."), end=True),
}, tags=['char:rada', 'faction:pale', 'arc:1', 'kind:elder', 'lore', 'trigger:talk', 'wired:seat']))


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


_gate('rada_pre', 'start', ('I brought bread for the step. The people upstairs are safe from me.', 'Trouxe pão para o degrau. A gente lá de cima está a salvo de mim.'),
      'kept', 'item:minecraft:bread*1', ('[Bread] you have none with you', '[Pão] você não trouxe nenhum'), do=['flag:rada_parley', 'esteem:pale:+3', 'conscience:-1'], weight='major')
_gate('rada_heist', 'start', ('[Hold the rot back, even from the mice, and tiptoe out.]', '[Conter a podridão, até perto dos ratos, e sair na ponta dos pés.]'),
      'bread', 'art:rot_cloud', ('[Rot Cloud] you have not learned it', '[Nuvem Pútrida] você não aprendeu essa arte'), do=['esteem:pale:+2', 'conscience:+1'])
