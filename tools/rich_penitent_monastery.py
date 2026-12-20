"""The Penitent Monastery (penitent_monastery): the Penitent Order's house, where Magister Quell's students learn the word that fits.

The Order's Elder is Magister Quell, whose hidden name makes him kneel if anyone finds it; the final exam asks what they would do (docs/LORE.md section 5). The house is
silent, ruled, and full of small corrections: notices are the prior's, the librarian's and the students', in a hand that knows it is being graded. Hung by
tools/story_pass.py.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from story_lore import build  # noqa: E402

SID = 'penitent_monastery'
NOTES = {
    'hall': [
        (['Silence is the', 'first lesson.', 'The only one.'], ['O silêncio é a', 'primeira lição.', 'A única.']),
        (['The word that', 'fits is a', 'kindness.'], ['A palavra certa', 'é uma', 'gentileza.']),
        (['Magister Quell', 'does not take', 'visitors.'], ['O Magister Quell', 'não recebe', 'visitas.']),
        (['Walk. Do not', 'run. Do not', 'echo.'], ['Ande. Não corra.', 'Não faça', 'eco.']),
        (['The Order asks:', 'what would you', 'do?'], ['A Ordem pergunta:', 'o que você', 'faria?']),
    ],
    'study': [
        (['Names are', 'not to be', 'guessed here.'], ['Nomes não', 'devem ser', 'adivinhados aqui.']),
        (['Copy the page.', 'Then learn what', 'you skipped.'], ['Copie a página.', 'Depois aprenda o', 'que pulou.']),
        (['The final exam', 'has one question.'], ['O exame final', 'tem uma', 'pergunta.']),
        (['Margins are', 'for penance.'], ['Margens são', 'para penitência.']),
        (['Do not look for', 'his name in the', 'index.'], ['Não procure o', 'nome dele no', 'índice.']),
    ],
    'sleep': [
        (['Cell of a', 'student. Do not', 'knock.'], ['Cela de um', 'aluno. Não', 'bata.']),
        (['Lights out at', 'the second bell.'], ['Luzes apagadas', 'ao segundo', 'sino.']),
        (['A candle in the', 'window means', 'doubt.'], ['Uma vela na', 'janela significa', 'dúvida.']),
    ],
    'holy': [
        (['Penance is paid', 'in hours, not', 'words.'], ['Penitência se paga', 'em horas, não', 'em palavras.']),
        (['Kneel until', 'your knees say', 'the word.'], ['Ajoelhe até', 'os joelhos dizerem', 'a palavra.']),
        (['The bell is', 'rung once. For', 'everyone.'], ['O sino toca uma', 'vez. Para', 'todos.']),
        (['Confess to the', 'wall. It will', 'not tell.'], ['Confesse à', 'parede. Ela', 'não conta.']),
    ],
    'store': [
        (['Candles, ink,', 'cloth. Nothing', 'for pleasure.'], ['Velas, tinta,', 'pano. Nada', 'por prazer.']),
        (['Take only the', 'penance you', 'can carry.'], ['Leve só a', 'penitência que', 'puder carregar.']),
        (['The prior keeps', 'the key. The', 'prior forgets.'], ['O prior guarda a', 'chave. O prior', 'esquece.']),
    ],
    'feast': [
        (['Broth. Bread.', 'Gratitude.'], ['Caldo. Pão.', 'Gratidão.']),
        (['Eat in silence.', 'Chew in', 'silence.'], ['Coma em silêncio.', 'Mastigue em', 'silêncio.']),
    ],
    'crypt': [
        (['They found a', 'name and did', 'not say it.'], ['Acharam um nome', 'e não o', 'disseram.']),
        (['Pine boxes. No', 'names. That is', 'the point.'], ['Caixas de pinho.', 'Sem nomes.', 'É o ponto.']),
        (['One lid is', 'loose. It is', 'not ours.'], ['Uma tampa está', 'solta. Não é', 'nossa.']),
    ],
    'war': [
        (['Wards are', 'renewed at', 'each equinox.'], ['As proteções', 'se renovam em', 'cada equinócio.']),
        (['Discipline is', 'a wall.'], ['Disciplina é', 'uma muralha.']),
    ],
}
BOOKS = [
    ('exam', 'study', 'The Final Examination', 'Magister Quell', [
        ('The question is printed on the last page and it is always the same question. It asks what you would do. The student who writes "kneel" is wrong. The student who writes "leave" is wrong. The student who writes nothing has begun to learn.',
         'A pergunta está impressa na última página e é sempre a mesma. Pergunta o que você faria. O aluno que escreve "ajoelhar" erra. O aluno que escreve "partir" erra. O aluno que não escreve nada começou a aprender.'),
        ('I have a name. I have hidden it, as one hides a key from a child who is old enough to find it. If someone finds it, I will kneel. I have begun to hope that someone does.',
         'Tenho um nome. Eu o escondi, como se esconde uma chave de uma criança velha o bastante para achá-la. Se alguém o achar, ajoelharei. Comecei a esperar que alguém o ache.')]),
    ('prior', 'holy', 'The Prior\'s Rule', 'Prior Ambrose', [
        ('We do not punish. We assign hours. The hours are long and the hours are quiet, and the student discovers in them the word they have been avoiding. It is generally a short word.',
         'Não punimos. Atribuímos horas. As horas são longas e silenciosas, e o aluno descobre nelas a palavra que vinha evitando. Em geral é uma palavra curta.')]),
    ('cell', 'sleep', 'A Student\'s Diary', 'Brother Quill', [
        ('Third night in the cell. I wrote the word on the wall in the dark and in the morning it was not there. I wrote it again. It was not there. I think the wall is also grading me.',
         'Terceira noite na cela. Escrevi a palavra na parede no escuro e de manhã ela não estava lá. Escrevi de novo. Não estava lá. Acho que a parede também está me avaliando.')]),
]
LORE, STORY = build(SID, NOTES, BOOKS, notes=135, wood='spruce', gap=2, seed=6)
