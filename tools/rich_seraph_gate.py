"""The Seraph Gate (seraph_gate): the Gehena gatehouse where something very old keeps the road and has stopped being asked what it keeps it from.

The gate is old, the notices are not: later hands wrote them, wardens of a post whose reason is lost. Dry, courteous, and a little frightened, in the manner of a bureaucracy
that has outlived its own mandate. Hung by tools/story_pass.py.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from story_lore import build  # noqa: E402

SID = 'seraph_gate'
NOTES = {
    'hall': [
        (['The Gate opens', 'for the named.'], ['O Portão abre', 'para os', 'nomeados.']),
        (['State your name.', 'Once.'], ['Diga seu nome.', 'Uma vez.']),
        (['The wardens are', 'not hostile.', 'They are tired.'], ['Os guardiões não', 'são hostis.', 'Estão cansados.']),
        (['Pass in order.', 'The Gate counts.'], ['Passe em ordem.', 'O Portão', 'conta.']),
        (['Nothing leaves', 'that did not', 'arrive.'], ['Nada sai que', 'não tenha', 'chegado.']),
    ],
    'holy': [
        (['A seraph kept', 'this road once.'], ['Um serafim guardou', 'esta estrada', 'uma vez.']),
        (['Wings are not', 'allowed in the', 'nave.'], ['Asas não são', 'permitidas', 'na nave.']),
        (['Hush. The Gate', 'is listening.'], ['Silêncio. O Portão', 'está', 'ouvindo.']),
    ],
    'war': [
        (['Halberds: left.', 'Banners: right.'], ['Alabardas à esquerda.', 'Estandartes à', 'direita.']),
        (['The watch changes', 'when the Gate', 'sighs.'], ['A guarda muda', 'quando o Portão', 'suspira.']),
        (['Do not point a', 'blade at the', 'door.'], ['Não aponte lâmina', 'para a', 'porta.']),
    ],
    'study': [
        (['The Register of', 'Passage is not', 'to be amended.'], ['O Registro de', 'Passagem não', 'se emenda.']),
        (['Who passed? Who', 'was refused?', 'Who was both?'], ['Quem passou? Quem', 'foi recusado?', 'Quem foi ambos?']),
    ],
    'store': [
        (['Tolls are paid', 'in names.'], ['Pedágios se pagam', 'em nomes.']),
        (['Oil for the', 'lamps. Not for', 'the door.'], ['Óleo para as', 'lâmpadas. Não para', 'a porta.']),
    ],
    'sleep': [
        (['Wardens sleep', 'in shifts. The', 'Gate does not.'], ['Guardiões dormem em', 'turnos. O Portão', 'não.']),
    ],
}
BOOKS = [
    ('register', 'study', 'The Register of Passage', 'Warden Isak', [
        ('Entry nine thousand one hundred and four: a woman who gave a name I had not heard. The Gate opened. Entry nine thousand one hundred and five: the same woman, leaving. She gave a different name. The Gate opened again, and I have not been able to enter either in the book.',
         'Registro nove mil cento e quatro: uma mulher que deu um nome que eu não conhecia. O Portão abriu. Registro nove mil cento e cinco: a mesma mulher, saindo. Deu outro nome. O Portão abriu de novo, e não consegui lançar nenhum dos dois no livro.')]),
    ('wardens', 'holy', 'On Keeping', 'Warden Isak', [
        ('We were told we keep the road from something. The seraph who kept it before us was told the same, and the one before her. Nobody wrote down what. I have decided it does not matter, and I have not slept well since.',
         'Disseram-nos que guardamos a estrada de algo. O serafim que a guardou antes de nós ouviu o mesmo, e a anterior a ele. Ninguém anotou o quê. Decidi que não importa, e não durmo bem desde então.')]),
]
LORE, STORY = build(SID, NOTES, BOOKS, notes=100, wood='crimson', gap=2, seed=10)
