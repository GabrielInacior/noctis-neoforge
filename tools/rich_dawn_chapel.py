"""The Dawn Chapel (dawn_chapel): Grandmaster Aldric's seat of the Dawn Order.

Aldric wants knights who read the sentence twice; he found one innocent in 3,008 burnings and keeps faith by picking it up off the floor each day (docs/LORE.md section 5).
The chapel's notices are the Order's: orderly, scriptural, printed in a clerk's hand, with the small handwritten additions of the ones who have started to doubt.
Hung by tools/story_pass.py.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from story_lore import build  # noqa: E402

SID = 'dawn_chapel'
NOTES = {
    'hall': [
        (['Read the verdict', 'twice. Then', 'once more.'], ['Leia o veredito', 'duas vezes. Depois', 'mais uma.']),
        (['The Order burns', 'what it has', 'read.'], ['A Ordem queima o', 'que já', 'leu.']),
        (['Aldric hears', 'at the first', 'light.'], ['Aldric ouve à', 'primeira', 'luz.']),
        (['Doubt is not', 'a sin. Silence', 'about it is.'], ['Dúvida não é', 'pecado. Calar', 'sobre ela é.']),
        (['Light is a duty.', 'Not a gift.'], ['A luz é um dever.', 'Não um dom.']),
    ],
    'holy': [
        (['Kneel at dawn.', 'Rise at dawn.'], ['Ajoelhe ao', 'amanhecer. Levante', 'ao amanhecer.']),
        (['Three thousand', 'and eight. One', 'was wrong.'], ['Três mil e', 'oito. Um', 'estava errado.']),
        (['A candle for', 'each one burned.', 'Count them.'], ['Uma vela por', 'cada queimado.', 'Conte-as.']),
        (['Faith is what', 'you pick up off', 'the floor.'], ['Fé é o que se', 'pega do', 'chão.']),
    ],
    'study': [
        (['Writs are read', 'twice by two', 'different knights.'], ['Mandados são lidos', 'duas vezes por', 'cavaleiros diferentes.']),
        (['The rolls are', 'complete. They', 'are not right.'], ['Os róis estão', 'completos. Não', 'estão certos.']),
        (['The Grandmaster', 'reads last. He', 'reads slowest.'], ['O Grão-Mestre lê', 'por último. Lê', 'mais devagar.']),
    ],
    'war': [
        (['Silver is', 'blessed, then', 'counted.'], ['A prata é', 'abençoada, depois', 'contada.']),
        (['Squires: hold', 'the line.', 'Then ask.'], ['Escudeiros:', 'mantenham a linha.', 'Depois perguntem.']),
        (['Stakes are for', 'the proven. Not', 'the accused.'], ['Estacas são para', 'os provados. Não', 'os acusados.']),
    ],
    'sleep': [
        (['Knights sleep', 'armed. Not', 'easy.'], ['Cavaleiros dormem', 'armados. Não', 'tranquilos.']),
        (['Lamps lit all', 'night. For the', 'ones who wake.'], ['Lâmpadas acesas a', 'noite toda. Para', 'quem acorda.']),
    ],
    'store': [
        (['Holy water:', 'one flask each.'], ['Água benta:', 'um frasco', 'cada.']),
        (['Hymnals returned', 'to the rack.'], ['Hinários voltam', 'à estante.']),
    ],
    'feast': [
        (['Bread, broth,', 'prayer.'], ['Pão, caldo,', 'oração.']),
        (['Grace is said', 'by the youngest.'], ['A graça é dita', 'pelo mais novo.']),
    ],
}
BOOKS = [
    ('twice', 'study', 'The Sentence, Read Twice', 'Grandmaster Aldric', [
        ('I was taught to read a sentence once and to burn it. I read the first one twice, by accident, because the page stuck, and the second time it said something different, and I have been reading everything twice ever since.',
         'Aprendi a ler uma sentença uma vez e a queimá-la. Li a primeira duas vezes, por acidente, porque a página grudou, e na segunda vez dizia outra coisa, e desde então leio tudo duas vezes.'),
        ('Three thousand and eight. I have written the number in the margin of every page for thirty years, and one of them is in a different ink, and I will not say which.',
         'Três mil e oito. Escrevi o número na margem de cada página por trinta anos, e um deles está em outra tinta, e não direi qual.')]),
    ('floor', 'holy', 'On Faith', 'Grandmaster Aldric', [
        ('Faith is not a thing one has. It is a thing one picks up off the floor each morning, where it fell in the night, and dusts, and carries. Some mornings it is heavier. I have not found a morning it was gone.',
         'Fé não é uma coisa que se tem. É uma coisa que se pega do chão toda manhã, onde caiu durante a noite, e se espana, e se carrega. Algumas manhãs pesa mais. Ainda não achei uma manhã em que tenha sumido.')]),
    ('squire', 'war', 'A Squire\'s Letter', 'Squire Piotr', [
        ('Mother, they let us hold the silver today. It is heavier than I thought. The knight beside me said it is meant to be, so that you remember who it is for.',
         'Mãe, hoje nos deixaram segurar a prata. É mais pesada do que eu pensava. O cavaleiro ao meu lado disse que deve ser assim, para você lembrar para quem ela serve.')]),
]
LORE, STORY = build(SID, NOTES, BOOKS, notes=120, wood='spruce', gap=2, seed=7)
