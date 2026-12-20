"""The Vesper Manor (vesper_manor): Countess Maren's house. Every notice is the household's: a staff that has learned to say nothing twice.

Maren is an Elder who would like one of her blood to be strong enough to stop fearing her (docs/LORE.md section 5). Her secret: a girl of nine asked whether
feeding hurt her, not the horse. The house runs on the Quiet Rule: nobody is seen to feed, nobody is seen to be hungry. Notices are in the voice of the steward, the
cook, the nurse and the countess herself, who writes in a smaller hand when she is unsure. Hung by tools/story_pass.py.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from story_lore import build  # noqa: E402

SID = 'vesper_manor'
NOTES = {
    'hall': [
        (['Guests are', 'announced.', 'Not surprised.'], ['Convidados são', 'anunciados.', 'Não surpreendidos.']),
        (['The Countess', 'receives on', 'Thursdays.'], ['A Condessa recebe', 'às quintas.']),
        (['Wipe your', 'feet. The floor', 'remembers.'], ['Limpe os pés.', 'O chão', 'se lembra.']),
        (['Hats to the', 'steward.', 'Names too.'], ['Chapéus ao', 'mordomo.', 'Nomes também.']),
        (['No candle may', 'be carried', 'past the stair.'], ['Nenhuma vela', 'passa da', 'escada.']),
        (['The clock is', 'right. Your', 'watch is not.'], ['O relógio está', 'certo. O seu', 'não.']),
    ],
    'sleep': [
        (['Do not wake', 'the nurse.'], ['Não acorde', 'a ama.']),
        (['Curtains shut', 'by the third', 'bell.'], ['Cortinas fechadas', 'até o terceiro', 'sino.']),
        (['Night linen is', 'changed on', 'Sundays.'], ['Roupa de cama', 'trocada aos', 'domingos.']),
        (['Guest of the', 'house. Ask', 'nothing.'], ['Hóspede da casa.', 'Não pergunte', 'nada.']),
        (['The small bed', 'is not to be', 'moved.'], ['A cama pequena', 'não se', 'move.']),
    ],
    'study': [
        (['Ledgers are', 'the steward\'s.', 'Hands off.'], ['Os livros são', 'do mordomo.', 'Mãos fora.']),
        (['The Countess', 'writes small', 'when unsure.'], ['A Condessa', 'escreve miúdo', 'quando em dúvida.']),
        (['Letters are', 'answered. Not', 'all kindly.'], ['Cartas são', 'respondidas.', 'Nem todas bem.']),
        (['Keys on the', 'hook. The hook', 'is watched.'], ['Chaves no gancho.', 'O gancho é', 'vigiado.']),
        (['Ink: black.', 'Never the red.'], ['Tinta: preta.', 'Nunca a', 'vermelha.']),
    ],
    'holy': [
        (['The house chapel', 'is for the', 'household.'], ['A capela é', 'para a', 'criadagem.']),
        (['Kneel on the', 'left. The right', 'is kept.'], ['Ajoelhe à', 'esquerda. A direita', 'é reservada.']),
        (['Light a candle', 'for the ones', 'not asked.'], ['Acenda uma vela', 'pelos que não', 'foram chamados.']),
        (['Prayers are', 'heard. Rarely', 'answered.'], ['Orações são', 'ouvidas. Raramente', 'respondidas.']),
    ],
    'store': [
        (['Cellar key:', 'steward only.'], ['Chave da adega:', 'só o mordomo.']),
        (['Count it going', 'in. Count it', 'going out.'], ['Conte na entrada.', 'Conte na', 'saída.']),
        (['Silver is', 'polished, not', 'discussed.'], ['Prata se lustra,', 'não se', 'discute.']),
        (['Bread for the', 'cellar step.', 'Leave it.'], ['Pão para o', 'degrau da adega.', 'Deixe.']),
        (['Wine: the old', 'rack is the', 'Countess\'s.'], ['Vinho: a prateleira', 'velha é da', 'Condessa.']),
    ],
    'feast': [
        (['Dinner at nine.', 'Not for all.'], ['Jantar às nove.', 'Não para todos.']),
        (['Seats are', 'placed. Do not', 'swap them.'], ['Lugares são', 'marcados. Não', 'troque.']),
        (['The cook asks', 'no questions', 'at the door.'], ['A cozinheira', 'não pergunta', 'à porta.']),
        (['Tea is served', 'at four. It is', 'only tea.'], ['O chá é servido', 'às quatro. É só', 'chá.']),
        (['Napkins are', 'counted.'], ['Guardanapos são', 'contados.']),
    ],
    'war': [
        (['Guards rotate', 'on the hour.'], ['A guarda muda', 'a cada hora.']),
        (['Silver stays', 'in the case.', 'For now.'], ['A prata fica', 'na vitrine.', 'Por ora.']),
        (['Doors are barred', 'from within.', 'Ask why not.'], ['Portas trancadas', 'por dentro.', 'Pergunte por quê.']),
    ],
    'crypt': [
        (['The family', 'rests below.', 'Knock first.'], ['A família', 'descansa abaixo.', 'Bata antes.']),
        (['Flowers weekly.', 'The nurse', 'knows which.'], ['Flores semanais.', 'A ama sabe', 'quais.']),
        (['A girl of nine', 'asked. There', 'was only', 'silence.'], ['Uma menina de', 'nove anos', 'perguntou. Só', 'silêncio.']),
    ],
}
BOOKS = [
    ('quiet', 'study', 'The Quiet Rule of the House', 'Steward Alaric Vane', [
        ('First: nobody is seen to feed. Second: nobody is seen to be hungry. Third: if you are seen, you were never here, and neither was the Countess.',
         'Primeiro: ninguém é visto se alimentando. Segundo: ninguém é visto com fome. Terceiro: se você for visto, nunca esteve aqui, e a Condessa também não.'),
        ('The staff are paid on the first. The first is not always a day. Some months it is a mood. Take what is offered and do not count it in front of her.',
         'A criadagem é paga no primeiro dia. O primeiro nem sempre é um dia. Alguns meses é um humor. Aceite o que for oferecido e não conte na frente dela.')]),
    ('nursery', 'sleep', 'A Letter from the Nurse', 'Nurse Edda', [
        ('The Countess asked me last night whether I thought she was a good mother to the house. I said the house was well kept. She said that was not what she had asked.',
         'A Condessa me perguntou ontem à noite se eu achava que ela era boa mãe para a casa. Respondi que a casa estava bem cuidada. Ela disse que não era isso que perguntara.')]),
    ('girl', 'holy', 'What the Girl Asked', 'Unsigned', [
        ('A child of nine, brought for the Rule, looked up and asked whether it hurt her. Not the mother. Not the priest. Her. The Countess was quiet for a long time, and then she asked the horse.',
         'Uma criança de nove anos, trazida para a Regra, olhou para cima e perguntou se doía nela. Não na mãe. Não no padre. Nela. A Condessa ficou calada muito tempo, e então perguntou ao cavalo.')]),
]
LORE, STORY = build(SID, NOTES, BOOKS, notes=60, wood='dark_oak', gap=4, seed=1)
