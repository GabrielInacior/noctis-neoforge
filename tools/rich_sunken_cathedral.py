"""The Sunken Cathedral (sunken_cathedral): a church of Gehena that the sanguine sea took and kept.

The congregation drowned at a Mass and the notices still say what they said that morning, a little warped by tide: hymn numbers, collections, a rota for candles that
float. Dry bureaucracy of a parish, waterlogged. Hung by tools/story_pass.py.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from story_lore import build  # noqa: E402

SID = 'sunken_cathedral'
NOTES = {
    'hall': [
        (['Mass at the', 'tenth bell.', 'The tide permitting.'], ['Missa ao décimo', 'sino. A maré', 'permitindo.']),
        (['Please do not', 'hold your breath.', 'It is noted.'], ['Por favor, não', 'prenda a respiração.', 'Isso é notado.']),
        (['The nave is wet.', 'Walk slowly.'], ['A nave está', 'molhada. Ande', 'devagar.']),
        (['Collection after', 'the sermon.', 'Salt accepted.'], ['Coleta após o', 'sermão. Sal', 'aceito.']),
        (['Hymn 7: the', 'one about rising.'], ['Hino 7: o que', 'fala de', 'subir.']),
    ],
    'holy': [
        (['The Host is kept', 'dry. Somehow.'], ['A hóstia é mantida', 'seca. De', 'algum modo.']),
        (['Candles float on', 'the feast of', 'Saint Brine.'], ['Velas flutuam na', 'festa de São', 'Salmoura.']),
        (['Pray upward.'], ['Reze para', 'cima.']),
        (['The font is', 'full. It was', 'always full.'], ['A pia está cheia.', 'Sempre', 'esteve.']),
    ],
    'study': [
        (['The parish', 'register is', 'swollen.'], ['O registro', 'paroquial', 'está inchado.']),
        (['Baptisms: many.', 'Burials: also', 'many. Same day.'], ['Batismos: muitos.', 'Enterros: muitos', 'também. Mesmo dia.']),
    ],
    'store': [
        (['Casks of brine.', 'Do not taste.'], ['Barris de salmoura.', 'Não', 'prove.']),
        (['Wine: sealed in', 'wax against the', 'sea.'], ['Vinho: selado em', 'cera contra o', 'mar.']),
    ],
    'crypt': [
        (['Those who did', 'not rise.', 'Be gentle.'], ['Os que não', 'subiram.', 'Seja gentil.']),
        (['The sea is a', 'sexton too.'], ['O mar também é', 'sacristão.']),
    ],
    'sleep': [
        (['The choir slept', 'here. They still', 'do.'], ['O coro dormia', 'aqui. Ainda', 'dorme.']),
    ],
}
BOOKS = [
    ('sermon', 'holy', 'The Last Sermon', 'Father Marrow', [
        ('I had prepared a sermon on patience. The first wave came through the west doors during the second hymn. I did not change the sermon. I finished it, and they listened, and I think it was the best attended and the best heard I ever gave.',
         'Eu preparara um sermão sobre paciência. A primeira onda atravessou as portas do oeste durante o segundo hino. Não mudei o sermão. Terminei-o, e eles ouviram, e acho que foi o mais concorrido e o mais bem ouvido que já proferi.')]),
    ('register', 'hall', 'The Parish Register', 'Clerk Ines', [
        ('The water has had the ink. I can read most of the names by the shape the paper kept. The last entry is in my own hand, and it says only: all present.',
         'A água levou a tinta. Consigo ler a maioria dos nomes pelo formato que o papel guardou. A última entrada é de minha letra, e diz apenas: todos presentes.')]),
]

# phase 5: the drowned nave and the dry vestry (tools/sunken_vestry.py seals the sanctuary; the pass hangs the nave notices under the blood: flooded=True)
NOTES['hall'] += [
    (['The tide is the', 'first confessor.'], ['A maré é a primeira', 'a ouvir a confissão.']),
    (['Dry ground: the', 'vestry. Knock.'], ['Terra seca: a', 'sacristia. Bata.']),
    (['Do not swim', 'with the choir', 'books.'], ['Não nade com', 'os livros do', 'coro.']),
]
NOTES['holy'] += [
    (['Penance is salt', 'water. Or this.'], ['Penitência é água', 'salgada. Ou isto.']),
    (['Kneel where the', 'floor is dry.'], ['Ajoelhe onde o', 'chão estiver seco.']),
    (['The vestry keeps', 'its air. Keep the', 'door shut.'], ['A sacristia guarda', 'o ar. Mantenha a', 'porta fechada.']),
]
NOTES['study'] += [
    (['Ink runs. Write', 'in wax.'], ['A tinta escorre.', 'Escreva em cera.']),
    (['The archive is', 'above the tide.', 'It was.'], ['O arquivo fica', 'acima da maré.', 'Ficava.']),
]
BOOKS += [
    ('tide', 'hall', 'The Tide Book', 'Penitent Edrin', [
        ('We sank the cathedral because a clean church had begun to feel like a lie. Now the blood comes to the third step at the new moon and the fourth at the old, and we count the steps, and the tide counts us.',
         'Afundamos a catedral porque uma igreja limpa começara a parecer mentira. Agora o sangue chega ao terceiro degrau na lua nova e ao quarto na velha, e nós contamos os degraus, e a maré nos conta.')]),
    ('vestry', 'holy', 'The Dry Vestry', 'Penitent Edrin', [
        ('One room keeps its air. We put the altar and the lectern there, and the bread, and we read aloud over the sound of the tide in the walls. It is the only place the book does not run. The door is the only door we ask you to close behind you.',
         'Um cômodo guarda o ar. Pusemos o altar e o atril ali, e o pão, e lemos em voz alta sobre o som da maré nas paredes. É o único lugar onde o livro não escorre. A porta é a única que pedimos que feche atrás de você.')]),
]
LORE, STORY = build(SID, NOTES, BOOKS, notes=70, wood='crimson', gap=4, seed=11, flooded=True, ymax=3,
                     book_boxes={'sermon': (22, 1, 14, 26, 3, 18), 'vestry': (22, 1, 14, 26, 3, 18)})
