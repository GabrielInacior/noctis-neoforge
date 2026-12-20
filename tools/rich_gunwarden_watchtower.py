"""The Gunwarden Watchtower (gunwarden_watchtower): Marshal Dorcas Reed's post, where the whole art is waiting for one shot at the right thing.

Reed wants hands that can wait. Her secret: wildflowers on the north watchtower sill, with claw marks under them (docs/LORE.md section 5). Notices are the watch's: short,
flat, plain, with the odd tenderness of someone who keeps a flower alive in a place built for killing. Hung by tools/story_pass.py.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from story_lore import build  # noqa: E402

SID = 'gunwarden_watchtower'
NOTES = {
    'hall': [
        (['One shot.', 'The right thing.'], ['Um tiro.', 'A coisa certa.']),
        (['Wait. Then wait', 'more.'], ['Espere. Depois', 'espere mais.']),
        (['Reed is on the', 'roof. Do not', 'startle her.'], ['Reed está no', 'telhado. Não a', 'assuste.']),
        (['Breathe out.', 'Then squeeze.'], ['Expire. Depois', 'aperte.']),
    ],
    'war': [
        (['Powder dry.', 'Flint sharp.', 'Hands steady.'], ['Pólvora seca.', 'Pederneira afiada.', 'Mãos firmes.']),
        (['Silver ball:', 'one per shooter,', 'one per night.'], ['Bala de prata: uma', 'por atirador, uma', 'por noite.']),
        (['Do not shoot', 'what you cannot', 'name.'], ['Não atire no que', 'não souber', 'nomear.']),
        (['Rifles stay on', 'the rack. Loaded', 'on the wall.'], ['Rifles ficam na', 'estante. Carregados', 'na muralha.']),
        (['Range cards are', 'on the left.'], ['Cartas de alcance', 'à esquerda.']),
    ],
    'sleep': [
        (['Bunk by watch.', 'Boots on.'], ['Beliche por turno.', 'Botas', 'calçadas.']),
        (['Sleep light.', 'Wake easy.'], ['Durma leve.', 'Acorde', 'fácil.']),
    ],
    'store': [
        (['Ammunition is', 'counted twice.'], ['Munição é contada', 'duas vezes.']),
        (['Lead, powder,', 'patches. Nothing', 'else.'], ['Chumbo, pólvora,', 'buchas. Nada', 'mais.']),
    ],
    'study': [
        (['The log is', 'honest or it is', 'nothing.'], ['O diário é', 'honesto ou não', 'é nada.']),
        (['Wind, light,', 'distance. In that', 'order.'], ['Vento, luz,', 'distância. Nessa', 'ordem.']),
    ],
    'feast': [
        (['Tea is hot.', 'Do not spill', 'on the map.'], ['O chá está quente.', 'Não derrame no', 'mapa.']),
        (['Eat while it', 'is quiet.'], ['Coma enquanto', 'está quieto.']),
    ],
    'holy': [
        (['A flower on the', 'north sill.', 'Do not move it.'], ['Uma flor no', 'peitoril norte.', 'Não a mova.']),
    ],
}
BOOKS = [
    ('shot', 'study', 'On the Shot', 'Marshal Dorcas Reed', [
        ('A rifle is a question asked once. The craft is knowing whether you have been asked. Most nights the right answer is to lower it, and the best I ever was in my life was the thousand nights I did.',
         'Um rifle é uma pergunta feita uma só vez. O ofício é saber se você foi perguntado. Na maioria das noites a resposta certa é baixá-lo, e o melhor que já fui na vida foi nas mil noites em que o fiz.'),
        ('There are wildflowers on the north sill. I did not plant them. There are claw marks beneath them, small, as if something climbed up to look. I leave the flowers where they are.',
         'Há flores silvestres no peitoril norte. Não as plantei. Há marcas de garras abaixo delas, pequenas, como se algo tivesse subido para olhar. Deixo as flores onde estão.')]),
    ('watch', 'war', 'The Night Watch Log', 'Gunner Tam', [
        ('Third watch. A shape at the treeline, moving slowly, not hunting. I put the sights on it and I did not know what it was and I did not fire. Reed said that was the correct night.',
         'Terceiro turno. Uma forma na linha das árvores, movendo-se devagar, sem caçar. Pus a mira nela e não soube o que era e não atirei. Reed disse que foi a noite certa.')]),
    ('wind', 'study', 'The Wind Book', 'Gunner Tam', [
        ('Wind from the north, light, steady. Reed taught me to read it on the grass before the flag: grass tells you first, the flag tells you after, and a man tells you last. I write down all three and trust the first.',
         'Vento do norte, leve, constante. Reed me ensinou a lê-lo na grama antes da bandeira: a grama avisa primeiro, a bandeira depois, e o homem por último. Anoto os três e confio no primeiro.')]),
    ('range', 'war', 'Range Cards', 'Marshal Dorcas Reed', [
        ('Eighty paces to the stump, one hundred and forty to the ford, two hundred to the dead pine. Past that I do not guess. A thing that is farther than the dead pine is not my business tonight.',
         'Oitenta passos até o toco, cento e quarenta até o vau, duzentos até o pinheiro morto. Além disso não adivinho. O que está além do pinheiro morto não é assunto meu esta noite.')]),
    ('powder', 'store', 'The Powder Count', 'Gunner Tam', [
        ('Powder, eleven kegs, dry. Silver balls, thirty-one, counted in front of Reed, who then counted them again without looking at me. That is not distrust. That is how she says she is paying attention.',
         'Pólvora, onze barris, seca. Balas de prata, trinta e uma, contadas na frente de Reed, que depois as contou de novo sem olhar para mim. Isso não é desconfiança. É como ela diz que está prestando atenção.')]),
]
LORE, STORY = build(SID, NOTES, BOOKS, notes=64, wood='spruce', gap=1, seed=9, posts='inside', shelves=18)
