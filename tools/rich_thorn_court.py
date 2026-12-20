"""The Thorn Court (thorn_court): Prince Ilyra's court of the Lilin, where Mother Naamah has written one sentence for nine centuries.

The verb of that sentence is what a woman called back as she walked into noon laughing (docs/LORE.md section 5). The court is courteous, patient and armed with
gardens: every notice is a courtier's, a gardener's or a scribe's; nothing is threatened outright, everything is remembered. Hung by tools/story_pass.py.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from story_lore import build  # noqa: E402

SID = 'thorn_court'
NOTES = {
    'hall': [
        (['The Prince', 'receives those', 'she has read.'], ['A Princesa recebe', 'quem ela', 'já leu.']),
        (['Do not touch', 'the roses.', 'They remember.'], ['Não toque nas', 'rosas.', 'Elas lembram.']),
        (['Courtesy is', 'a weapon.', 'Bring yours.'], ['Cortesia é', 'uma arma.', 'Traga a sua.']),
        (['Bow from the', 'waist, not the', 'knee.'], ['Reverência da', 'cintura, não do', 'joelho.']),
        (['No thorn is', 'an accident.'], ['Nenhum espinho', 'é acidente.']),
        (['The Court is', 'in session.', 'Always.'], ['A Corte está em', 'sessão.', 'Sempre.']),
    ],
    'study': [
        (['Mother Naamah', 'is writing.', 'Do not ask what.'], ['A Mãe Naamah', 'está escrevendo.', 'Não pergunte o quê.']),
        (['One sentence.', 'Nine centuries.', 'Mind the ink.'], ['Uma frase.', 'Nove séculos.', 'Cuidado com a tinta.']),
        (['Drafts are not', 'discarded. They', 'are fed.'], ['Rascunhos não são', 'descartados. São', 'alimentados.']),
        (['The verb is', 'missing. Do not', 'offer one.'], ['O verbo está', 'faltando. Não', 'ofereça um.']),
        (['Letters to the', 'sun go out at', 'dawn.'], ['Cartas ao sol', 'saem ao', 'amanhecer.']),
    ],
    'holy': [
        (['The Garden of', 'the Unwept.', 'Keep to the path.'], ['O Jardim dos', 'Não Chorados.', 'Siga a trilha.']),
        (['Kneel to the', 'thorn, not the', 'rose.'], ['Ajoelhe ao', 'espinho, não à', 'rosa.']),
        (['A petal for', 'every refusal.'], ['Uma pétala por', 'cada recusa.']),
        (['She asked the', 'sun. It did not', 'answer.'], ['Ela perguntou ao', 'sol. Ele não', 'respondeu.']),
    ],
    'feast': [
        (['Supper is', 'served in the', 'dark. Politely.'], ['A ceia é servida', 'no escuro.', 'Com educação.']),
        (['Seats are by', 'debt, not rank.'], ['Lugares por dívida,', 'não por posto.']),
        (['Wine is poured', 'by the one who', 'owes you.'], ['O vinho é servido', 'por quem lhe', 'deve.']),
        (['Compliments are', 'entered in the', 'ledger.'], ['Elogios são', 'anotados no', 'livro.']),
    ],
    'sleep': [
        (['Rooms of the', 'Court. Knock,', 'then wait.'], ['Aposentos da Corte.', 'Bata, depois', 'espere.']),
        (['The curtains', 'are thorn-lined.', 'Open gently.'], ['As cortinas têm', 'espinhos.', 'Abra devagar.']),
        (['Sleep until', 'summoned.'], ['Durma até ser', 'chamado.']),
    ],
    'store': [
        (['Gifts are', 'received, not', 'opened.'], ['Presentes são', 'recebidos, não', 'abertos.']),
        (['Hemlock is', 'labelled. Mostly.'], ['Cicuta é', 'rotulada. Quase', 'sempre.']),
        (['Seed vault.', 'Take nothing.', 'Give nothing.'], ['Cofre de sementes.', 'Não leve nada.', 'Não dê nada.']),
    ],
    'war': [
        (['The guard has', 'been told to be', 'gracious.'], ['A guarda foi', 'instruída a ser', 'gentil.']),
        (['Blades are', 'drawn only to', 'be admired.'], ['Lâminas só se', 'sacam para', 'serem admiradas.']),
    ],
    'crypt': [
        (['Those who', 'answered Naamah', 'rest here.'], ['Quem respondeu a', 'Naamah', 'descansa aqui.']),
        (['One was laughing.', 'Do not tell', 'the others.'], ['Uma ria.', 'Não conte aos', 'outros.']),
    ],
}
BOOKS = [
    ('sentence', 'study', 'The Sentence', 'Mother Naamah', [
        ('I have the subject. I have the object. I have the tense, which is the one the sun uses when it forgives. What I do not have is the verb, and a woman walked into noon laughing and called one word back over her shoulder, and I did not write it down.',
         'Tenho o sujeito. Tenho o objeto. Tenho o tempo verbal, aquele que o sol usa quando perdoa. O que não tenho é o verbo, e uma mulher entrou no meio-dia rindo e gritou uma palavra por cima do ombro, e eu não a anotei.'),
        ('Nine centuries. Every draft ends with the same blot where the verb should be. I have begun to think the blot is the verb, and that I have been writing it correctly the whole time.',
         'Nove séculos. Todo rascunho termina com a mesma mancha onde deveria estar o verbo. Comecei a pensar que a mancha é o verbo, e que venho escrevendo-o corretamente o tempo todo.')]),
    ('gardener', 'holy', 'The Gardener\'s Complaint', 'Gardener Wend', [
        ('The roses are told what to remember and they remember it. The trouble is the ones nobody told them about. The thorn on the north bed has been growing toward the door for a week. I have stopped pruning it.',
         'As rosas aprendem do que se lembrar e lembram. O problema são aquelas de que ninguém lhes falou. O espinho do canteiro norte cresce em direção à porta há uma semana. Parei de podá-lo.')]),
    ('debt', 'feast', 'The Court Ledger', 'Chamberlain Isolde', [
        ('Compliments received: forty. Compliments returned: thirty-one. The remainder will be collected, in due course, in a form the debtor does not choose. This is not a threat. It is a ledger.',
         'Elogios recebidos: quarenta. Elogios devolvidos: trinta e um. O restante será cobrado, a seu tempo, de uma forma que o devedor não escolhe. Isto não é uma ameaça. É um livro-razão.')]),
]
LORE, STORY = build(SID, NOTES, BOOKS, notes=160, wood='dark_oak', gap=3, seed=3)
