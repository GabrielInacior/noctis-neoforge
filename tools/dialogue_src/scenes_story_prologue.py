"""The first hour (docs/LORE.md, 'Story third round'): Wenna Sallow, the lamp-warden who finds you the night something remembers you.
Opened by br.noctis.Prologue (wired:prologue), not by the story driver."""
from dialogue_lib import S, N, O, T


def t(en, pt):
    return T((en, pt))


def o(en, pt, go, *do, w='minor', if_=(), show=None, confirm=None):
    return O(t(en, pt), go, if_=list(if_), do=list(do), weight=w, show=bool(show), why=t(*show) if show else None, confirm=t(*confirm) if confirm else None)


def n(en, pt, opts=(), end=False, who=None):
    return N(t(en, pt), list(opts), end=end, speaker=who)


CAST = {'wenna': ('Wenna Sallow, lamp-warden', 'none', 'keeps the last road lamps; brisk, dry, kind without softness, very tired')}
FLAGS = {
    'prologue_vampire': 'The player asked Wenna Sallow for the chalice.',
    'prologue_werewolf': "The player asked Wenna Sallow for the wolf's fang.",
    'prologue_hunter': "The player asked Wenna Sallow for the hunter's medal.",
}
TAGS = ['kind:story', 'trigger:story', 'wired:prologue']
SCENES = []

SCENES.append(S('pro_1', 'wenna', {
    'start': n("Stay where the light reaches. My lamp went out an hour ago, and what it was holding back has come looking for someone warm.",
               "Fique onde a luz alcança. Minha lamparina apagou há uma hora, e o que ela segurava veio procurar alguém com sangue quente.", [
        o("What is coming?", "O que está vindo?", 'what'),
        o("Give me something to fight with.", "Me dê algo para lutar.", 'blade', 'give:minecraft:iron_sword*1'),
    ]),
    'what': n("People the world forgot. They remember only that they were cold, and you are not. Can you hold a blade?",
              "Gente que o mundo esqueceu. Só lembram que sentiam frio, e você não sente. Sabe segurar uma lâmina?", [
        o("Hand it to me.", "Passa para cá.", 'blade', 'give:minecraft:iron_sword*1'),
        o("I brought my own.", "Trouxe a minha.", 'own'),
    ]),
    'blade': n("It was my brother's. Bring it back to me in your hand, not in your ribs. Here they come.",
               "Era do meu irmão. Devolva na sua mão, não nas suas costelas. Lá vêm eles.", end=True),
    'own': n("Good. Keep your back to the lamp and your eyes off their faces. Here they come.",
             "Ótimo. Costas para a lamparina e olhos longe dos rostos deles. Lá vêm eles.", end=True),
}, tags=TAGS))

SCENES.append(S('pro_2', 'wenna', {
    'start': n("You did not run. Most run, and I do not blame them. I am Wenna Sallow, and I tend lamps for the dead.",
               "Você não fugiu. A maioria foge, e não culpo ninguém. Sou Wenna Sallow, e cuido das lamparinas dos mortos.", [
        o("What were those things?", "O que eram aquelas coisas?", 'things'),
        o("Why did they come to me?", "Por que vieram até mim?", 'why'),
    ]),
    'things': n("Names nobody said aloud for too long. Six hundred years ago thirteen lords paid to forget something, and a mortal woman kept it for them. The keeping is breaking.",
                "Nomes que ninguém disse em voz alta por tempo demais. Há seiscentos anos treze senhores pagaram para esquecer algo, e uma mortal guardou por eles. A guarda está se quebrando.", [
        o("Who keeps it now?", "Quem guarda agora?", 'keep'),
        o("This is not my business.", "Isso não é problema meu.", 'tired'),
    ]),
    'why': n("Because you were awake, and nothing has claimed you yet. An unclaimed soul shines like a window at night.",
             "Porque você estava de pé, e nada ainda tomou posse de você. Uma alma sem dono brilha como janela acesa à noite.", [
        o("Claimed by whom?", "Posse de quem?", 'keep'),
    ]),
    'tired': n("You will. Everybody gets tired before the end, and the Orders, the Houses and the Packs are betting on who does last.",
               "Vai ficar. Todo mundo cansa antes do fim, e Ordens, Casas e Matilhas apostam em quem cansa por último.", end=True),
    'keep': n("Three peoples keep the night. The Houses hold memory in blood, the Packs in the moon, and the Orders write it down. Choose one, and the dark has to ask them first.",
              "Três povos guardam a noite. As Casas guardam a memória no sangue, as Matilhas na lua, e as Ordens por escrito. Escolha um, e o escuro terá que pedir licença a eles.", end=True),
}, tags=TAGS))

SCENES.append(S('pro_3', 'wenna', {
    'start': n("I can give you one of three keys. Whichever you take, the other two will know you chose against them. What will you carry?",
               "Posso lhe dar uma de três chaves. Qualquer que você leve, as outras duas vão saber que ficaram de fora. O que você vai carregar?", [
        o("The blood. Give me the chalice.", "O sangue. Me dê o cálice.", 'blood', 'give:noctis:calice*1', 'flag:prologue_vampire', w='defining',
          confirm=("The Houses feed to live and hide to survive. Wenna will not offer twice.", "As Casas se alimentam para viver e se escondem para sobreviver. Wenna não oferece duas vezes.")),
        o("The moon. Give me the fang.", "A lua. Me dê a presa.", 'moon', 'give:noctis:presa*1', 'flag:prologue_werewolf', w='defining',
          confirm=("The Packs hunt together and hide nothing from each other. Wenna will not offer twice.", "As Matilhas caçam juntas e nada escondem entre si. Wenna não oferece duas vezes.")),
        o("The silver. Give me the medal.", "A prata. Me dê a medalha.", 'silver', 'give:noctis:medalha*1', 'flag:prologue_hunter', w='defining',
          confirm=("The Orders protect the living and write down the price. Wenna will not offer twice.", "As Ordens protegem os vivos e anotam o preço. Wenna não oferece duas vezes.")),
        o("None yet. I will find my own way.", "Nenhuma ainda. Vou achar meu caminho.", 'none'),
    ]),
    'blood': n("The chalice, then. You will never be warm on your own again, so learn to ask before you take. Use it when you are ready.",
               "O cálice, então. Você não vai mais se aquecer sem ajuda, então aprenda a pedir antes de tomar. Use quando quiser.", end=True),
    'moon': n("The fang. The moon will be loud for a while, and someone will answer when you howl. Use it when you are ready.",
              "A presa. A lua vai falar alto por um tempo, e alguém vai responder quando você uivar. Use quando quiser.", end=True),
    'silver': n("The medal. You stay mortal and pay for every night with skill. Use it when you are ready.",
                "A medalha. Você continua mortal e paga cada noite com perícia. Use quando quiser.", end=True),
    'none': n("Stubborn. The recipes are old and simple, and your Atlas knows them. Do not sleep far from a light.",
              "Teimosia. As receitas são velhas e simples, e o seu Atlas as conhece. Não durma longe de uma luz.", end=True),
}, tags=TAGS))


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


_gate('pro_1', 'start', ('Take my torch. Your back is darker than mine.', 'Fique com a minha tocha. As suas costas estão mais escuras.'),
      'own', 'item:minecraft:torch*1', ('[Torch] you carry no light', '[Tocha] você não traz luz'))
_gate('pro_2', 'start', ('Eat this first. Then tell me who keeps the dead quiet.', 'Coma isto primeiro. Depois diga quem mantém os mortos quietos.'),
      'keep', 'item:minecraft:bread*1', ('[Bread] you have none to share', '[Pão] você não tem o que dividir'))
_gate('pro_3', 'none', ('Let me write down all three, in case.', 'Deixe eu anotar os três, por via das dúvidas.'),
      'noted', 'item:minecraft:book*1', ('[Book] you have nothing to write in', '[Livro] você não tem onde anotar'),
      reply=('Chalice, fang, medal. Write the price beside each; people always leave that column empty.', 'Cálice, presa, medalha. Anote o preço ao lado de cada um; essa coluna sempre fica em branco.'),
      leave=('[Go on alone.]', '[Seguir caminho.]'))
