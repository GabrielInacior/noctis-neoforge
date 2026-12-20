"""The Blood Cathedral (blood_cathedral): the vampires' church of the Chalice, as its sextons and communicants left it.

Where the Black Cathedral keeps the Quiet Rule in public, this church keeps what the Rule hides: the Chalice Rite, taken at dusk from a cup that is never
the same cup. Notices are the sacristans' (Brother Lysander's hand, small and exact) and the communicants'. Hung by tools/story_pass.py.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from story_lore import build  # noqa: E402

SID = 'blood_cathedral'
NOTES = {
    'hall': [
        (['Communion is', 'at dusk.', 'Not before.'], ['A comunhão é', 'ao anoitecer.', 'Não antes.']),
        (['Speak low.', 'The vault', 'repeats you.'], ['Fale baixo.', 'A abóbada', 'repete você.']),
        (['The Chalice is', 'not passed.', 'It is offered.'], ['O Cálice não', 'é passado.', 'É oferecido.']),
        (['Hoods up in', 'the nave.', 'Faces are rude.'], ['Capuz na nave.', 'Rostos são', 'rudeza.']),
        (['Do not count', 'the pews. They', 'count you.'], ['Não conte os', 'bancos. Eles', 'contam você.']),
        (['Lysander is', 'in the vestry.', 'Knock twice.'], ['Lysander está', 'na sacristia.', 'Bata duas vezes.']),
    ],
    'holy': [
        (['The cup is', 'never the same', 'cup.'], ['O cálice nunca', 'é o', 'mesmo.']),
        (['Kneel. Say', 'nothing. Stand.'], ['Ajoelhe. Nada', 'diga. Levante.']),
        (['A candle for', 'each name', 'that was given.'], ['Uma vela por', 'cada nome', 'dado.']),
        (['The rite is', 'willing, or it', 'is not the rite.'], ['O rito é livre', 'ou não é', 'o rito.']),
        (['Wipe the rim.', 'Always the rim.'], ['Limpe a borda.', 'Sempre a borda.']),
    ],
    'study': [
        (['The Book of', 'Cups is not', 'lent.'], ['O Livro dos', 'Cálices não', 'se empresta.']),
        (['Names are', 'written small.', 'So are the dates.'], ['Nomes em letra', 'miúda. As datas', 'também.']),
        (['Ink: dark red.', 'Do not ask.'], ['Tinta: vermelho', 'escuro. Não', 'pergunte.']),
        (['Corrections go', 'in the margin,', 'in pencil.'], ['Correções na', 'margem, a', 'lápis.']),
    ],
    'sleep': [
        (['Sextons sleep', 'by day. Do not', 'wake them.'], ['Sacristãos dormem', 'de dia. Não os', 'acorde.']),
        (['Cell 9 is', 'still warm.'], ['A cela 9 ainda', 'está quente.']),
        (['Bring your own', 'blanket. Not', 'your own bed.'], ['Traga sua manta.', 'Não sua', 'cama.']),
    ],
    'store': [
        (['Vestments in', 'the press.', 'Wine in the', 'cellar.'], ['Vestes no', 'armário. Vinho', 'na adega.']),
        (['The wine is', 'for the Mass.', 'Count it.'], ['O vinho é', 'da missa.', 'Conte-o.']),
        (['Candles: tallow,', 'never wax.', 'Wax is for', 'the dead.'], ['Velas: sebo,', 'nunca cera.', 'Cera é para', 'os mortos.']),
        (['Keys return', 'to Lysander.'], ['Chaves voltam', 'a Lysander.']),
    ],
    'crypt': [
        (['They took the', 'cup and did not', 'put it down.'], ['Tomaram o', 'cálice e não o', 'largaram.']),
        (['Flowers for', 'the ones who', 'asked to stop.'], ['Flores para', 'quem pediu', 'para parar.']),
        (['Row 3 is', 'unnamed. Say', 'nothing.'], ['A fileira 3 é', 'sem nome. Nada', 'diga.']),
        (['Do not lean on', 'the lid. It is', 'not shut.'], ['Não se apoie', 'na tampa. Não', 'está fechada.']),
    ],
    'feast': [
        (['The refectory', 'is for those who', 'came back.'], ['O refeitório é', 'de quem', 'voltou.']),
        (['Bread is for', 'the guests.'], ['O pão é', 'dos convidados.']),
        (['Grace is said', 'standing.'], ['A graça se', 'diz de pé.']),
    ],
    'war': [
        (['Silver stays', 'at the door.', 'No exceptions.'], ['A prata fica na', 'porta. Sem', 'exceções.']),
        (['Wards on the', 'north stair.'], ['Proteções na', 'escada norte.']),
        (['The watch is', 'changed at the', 'bell.'], ['A guarda muda', 'ao sino.']),
    ],
}
BOOKS = [
    ('cups', 'study', 'The Book of Cups', 'Brother Lysander', [
        ('A cup is poured, offered, and refused or taken. I record which. Of three hundred and four, two hundred and ninety were taken, and fourteen were refused, and of those fourteen I have written the names small.',
         'Um cálice é servido, oferecido, e recusado ou aceito. Eu registro qual. De trezentos e quatro, duzentos e noventa foram aceitos, e catorze recusados, e destes catorze escrevi os nomes miúdos.'),
        ('A cup is not wine. I wrote that on the first page and the Cardinal asked me to strike it. I struck it. It is still the first thing you read, if you hold the page to the light.',
         'Um cálice não é vinho. Escrevi isso na primeira página e o Cardeal me pediu para riscar. Risquei. Ainda é a primeira coisa que se lê, se você erguer a página contra a luz.')]),
    ('rite', 'holy', 'On the Willing', 'Cardinal Orsini', [
        ('The rite is willing, or it is not the rite. A cup taken from a hand that did not offer it is an act, and we keep a different book for acts. I will not say where that book is kept.',
         'O rito é livre, ou não é o rito. Um cálice tomado de uma mão que não o ofereceu é um ato, e para atos mantemos outro livro. Não direi onde esse livro está guardado.')]),
    ('sexton', 'sleep', 'The Sexton\'s Letter', 'Sexton Bram', [
        ('I clean the rim every dusk. I have cleaned it nineteen thousand times. Last night there was a child\'s handprint on the foot of the cup, and I did not clean that. I do not know why I did not clean that.',
         'Limpo a borda todo anoitecer. Já a limpei dezenove mil vezes. Ontem à noite havia uma marca de mão de criança no pé do cálice, e essa eu não limpei. Não sei por que não limpei.')]),
]
LORE, STORY = build(SID, NOTES, BOOKS, notes=170, wood='dark_oak', gap=2, seed=2)
