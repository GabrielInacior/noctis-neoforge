"""The Cinder Palace (cinder_palace): Prince Sareth's hall of the Cinder Pact, the Draugr who are owed.

Steinar Unpaid keeps men of his Host who never let a thing go and never find the grey horse; the horse was a gift, called a debt so that nobody came to forgive him
(docs/LORE.md section 5). Everything in the palace is owed or owing, and every notice is entered in the hearth's ledger: short, flat, counted in coals. Hung by
tools/story_pass.py.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from story_lore import build  # noqa: E402

SID = 'cinder_palace'
NOTES = {
    'hall': [
        (['A debt is a', 'door. Mind', 'who opens it.'], ['Uma dívida é uma', 'porta. Cuidado', 'com quem abre.']),
        (['Steinar is', 'unpaid. He', 'is patient.'], ['Steinar está', 'sem pagamento.', 'Ele é paciente.']),
        (['The Host does', 'not forget.', 'It keeps.'], ['O Bando não', 'esquece.', 'Guarda.']),
        (['Sareth sits', 'when the coals', 'are low.'], ['Sareth se senta', 'quando as brasas', 'baixam.']),
        (['No guest owes', 'nothing. Ask the', 'hearth.'], ['Nenhum hóspede', 'não deve. Pergunte', 'à lareira.']),
        (['Kneel to the', 'fire. Not to', 'the man.'], ['Ajoelhe ao fogo.', 'Não ao', 'homem.']),
    ],
    'war': [
        (['Wars are paid', 'in kind.'], ['Guerras se pagam', 'em espécie.']),
        (['Blades are', 'counted at dusk.', 'So are men.'], ['Lâminas contadas', 'ao anoitecer.', 'Os homens também.']),
        (['Armour is', 'oiled, not', 'inherited.'], ['Armadura se unta,', 'não se', 'herda.']),
        (['The grey horse', 'was not seen', 'today.'], ['O cavalo cinza', 'não foi visto', 'hoje.']),
        (['Rest the Host.', 'It has marched', 'long.'], ['Deixe o Bando', 'descansar.', 'Marchou muito.']),
    ],
    'feast': [
        (['The hearth is', 'fed first.'], ['A lareira come', 'primeiro.']),
        (['Seat by seniority', 'of debt.'], ['Sente-se por', 'antiguidade da', 'dívida.']),
        (['Ale is owed to', 'the thirsty. Not', 'the grateful.'], ['Cerveja é devida', 'ao sedento. Não', 'ao grato.']),
        (['Bread is not', 'for burning.'], ['Pão não é', 'para queimar.']),
    ],
    'sleep': [
        (['Coffins by', 'rank of', 'grievance.'], ['Caixões por', 'grau de', 'ressentimento.']),
        (['The Host sleeps', 'standing. Do not', 'push.'], ['O Bando dorme', 'de pé. Não', 'empurre.']),
        (['Lids are not', 'locks. Do not', 'test them.'], ['Tampas não são', 'trancas. Não', 'teste.']),
    ],
    'study': [
        (['The Ledger of', 'Coals is not', 'to be read.'], ['O Livro de', 'Brasas não', 'se lê.']),
        (['Debts older', 'than the walls', 'are on the left.'], ['Dívidas mais', 'velhas que o muro', 'à esquerda.']),
        (['Who is owed?', 'Everyone. By', 'someone.'], ['Quem é devido?', 'Todos. Por', 'alguém.']),
        (['Forgiveness is', 'filed under', 'unpaid.'], ['Perdão é', 'arquivado em', 'não pago.']),
    ],
    'store': [
        (['Coal: counted.', 'Ash: owed.'], ['Carvão: contado.', 'Cinza: devida.']),
        (['What is borrowed', 'is marked in', 'soot.'], ['O que se empresta', 'é marcado com', 'fuligem.']),
        (['Barrels of', 'embers. Do not', 'pour.'], ['Barris de brasas.', 'Não', 'derrame.']),
    ],
    'holy': [
        (['Here the Host', 'swears. Here it', 'is released.', 'Rarely.'], ['Aqui o Bando', 'jura. Aqui é', 'libertado.', 'Raramente.']),
        (['A coal for the', 'one who did', 'not come back.'], ['Uma brasa por', 'quem não', 'voltou.']),
        (['The horse was', 'a gift.'], ['O cavalo foi', 'um presente.']),
    ],
    'crypt': [
        (['The Unpaid', 'lie here.', 'Count them.'], ['Os Não Pagos', 'jazem aqui.', 'Conte-os.']),
        (['Nobody came to', 'forgive him. He', 'made sure.'], ['Ninguém veio', 'perdoá-lo. Ele', 'garantiu.']),
    ],
}
BOOKS = [
    ('grey_horse', 'holy', 'The Grey Horse', 'Steinar Unpaid', [
        ('I gave the horse to a man who needed to cross a river. When he came back across it I called the horse a loan, and the loan a debt, and the debt a grudge, so that none of his sons would come to say it was only a horse.',
         'Dei o cavalo a um homem que precisava cruzar um rio. Quando ele voltou, chamei o cavalo de empréstimo, o empréstimo de dívida, e a dívida de rancor, para que nenhum de seus filhos viesse dizer que era só um cavalo.'),
        ('My Host looks for the grey horse in every field. I have not told them what it looked like. I told them it was the colour of ash, and they believe me, and they will never find it, and that is the kindest thing I know how to do.',
         'Meu Bando procura o cavalo cinza em cada campo. Não lhes disse como era. Disse que era cor de cinza, e eles acreditam, e nunca o encontrarão, e isso é a coisa mais gentil que sei fazer.')]),
    ('coals', 'study', 'The Ledger of Coals', 'Prince Sareth', [
        ('A debt is entered when the coal is lit and struck out when it goes cold. In four hundred years I have struck out nine. I keep the other pages warm so nobody asks about the nine.',
         'Uma dívida é lançada quando a brasa acende e riscada quando esfria. Em quatrocentos anos risquei nove. Mantenho as outras páginas quentes para ninguém perguntar pelas nove.')]),
    ('host', 'war', 'Orders of the Host', 'Captain Rurik', [
        ('The Host marches when the coals are high and rests when they are low. If a man asks why, tell him it is the fire that is tired. It is nearly true.',
         'O Bando marcha quando as brasas estão altas e descansa quando estão baixas. Se alguém perguntar por quê, diga que é o fogo que está cansado. É quase verdade.')]),
]
LORE, STORY = build(SID, NOTES, BOOKS, notes=190, wood='crimson', gap=2, seed=4)
