"""The Dawn Bastion (dawn_bastion): the Dawn Order's fortress, a garrison that was told to hold the line and not ask what the line was for.

Notices are the garrison's: duty rosters, silver counts, vigil orders, and the quiet additions of the knights who read the sentence twice. Hung by tools/story_pass.py.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from story_lore import build  # noqa: E402

SID = 'dawn_bastion'
NOTES = {
    'hall': [
        (['The Bastion', 'holds. That is', 'the order.'], ['O Bastião', 'resiste. Essa é', 'a ordem.']),
        (['Report to the', 'watch officer.', 'Then report.'], ['Apresente-se ao', 'oficial de guarda.', 'Depois relate.']),
        (['Light the beacon', 'at dusk. Not', 'before.'], ['Acenda o farol', 'ao anoitecer.', 'Não antes.']),
        (['Doubt goes to', 'the chaplain.', 'Not the wall.'], ['Dúvida vai ao', 'capelão. Não à', 'muralha.']),
    ],
    'war': [
        (['Silver on the', 'left. Steel on', 'the right.'], ['Prata à esquerda.', 'Aço à', 'direita.']),
        (['Sentries: eyes', 'out, not up.'], ['Sentinelas: olhos', 'fora, não', 'para cima.']),
        (['Arrows counted', 'in, counted out.'], ['Flechas contadas', 'na entrada e', 'na saída.']),
        (['The wall is the', 'Order. Stand', 'behind it.'], ['A muralha é a', 'Ordem. Fique', 'atrás dela.']),
        (['Drill at', 'second bell.'], ['Treino ao', 'segundo sino.']),
    ],
    'sleep': [
        (['Bunk assigned.', 'Not chosen.'], ['Beliche designado.', 'Não escolhido.']),
        (['Boots by the', 'bed. Ready.'], ['Botas junto à', 'cama. Prontas.']),
        (['Rest. Dawn', 'does not wait.'], ['Descanse. A aurora', 'não espera.']),
    ],
    'store': [
        (['Stores sealed', 'at dusk.'], ['Provisões seladas', 'ao anoitecer.']),
        (['Silver shot is', 'issued one by', 'one.'], ['Balas de prata', 'saem uma a', 'uma.']),
        (['Take only what', 'the roll says.'], ['Leve só o que o', 'rol diz.']),
    ],
    'holy': [
        (['Vigil: nine', 'knights. One', 'candle each.'], ['Vigília: nove', 'cavaleiros. Uma', 'vela cada.']),
        (['The dawn prayer', 'is said facing', 'east.'], ['A prece da aurora', 'diz-se voltado', 'a leste.']),
    ],
    'feast': [
        (['Mess at dawn', 'and dusk.'], ['Rancho ao amanhecer', 'e ao', 'anoitecer.']),
        (['No ale on', 'watch.'], ['Sem cerveja', 'de guarda.']),
    ],
    'study': [
        (['Rolls kept by', 'the quartermaster.'], ['Róis guardados', 'pelo intendente.']),
        (['Reports: dated,', 'signed, true.'], ['Relatórios: datados,', 'assinados,', 'verdadeiros.']),
    ],
}
BOOKS = [
    ('watch', 'war', 'The Watch Book', 'Captain Reeve', [
        ('Day forty-one. Nothing at the wall. The men are restless in the way of men who were told something would come. I have ordered a drill, because a drill has an end.',
         'Dia quarenta e um. Nada na muralha. Os homens estão inquietos, como quem foi avisado de que algo viria. Ordenei um treino, porque um treino tem fim.'),
        ('Day forty-two. A boy at the gate asked what we were guarding. I told him the road. He asked from whom. I told him the Order knew. He said, "Then why doesn\'t the Order say?"',
         'Dia quarenta e dois. Um menino no portão perguntou o que guardávamos. Disse que a estrada. Perguntou de quem. Disse que a Ordem sabia. Ele disse: "Então por que a Ordem não diz?"')]),
    ('chaplain', 'holy', 'The Chaplain\'s Notes', 'Chaplain Odo', [
        ('Doubt is a form of vigil. I tell them this and it comforts them for an hour. The hour after is mine.',
         'A dúvida é uma forma de vigília. Eu lhes digo isso e os conforta por uma hora. A hora seguinte é minha.')]),
    ('quarter', 'store', 'The Quartermaster\'s Roll', 'Quartermaster Hale', [
        ('Silver: three hundred and twelve pieces. Steel: more than we need. Forgiveness: none on the roll, and I have been asked three times whether it ought to be.',
         'Prata: trezentas e doze peças. Aço: mais do que precisamos. Perdão: nenhum no rol, e me perguntaram três vezes se deveria constar.')]),
]
LORE, STORY = build(SID, NOTES, BOOKS, notes=60, wood='spruce', gap=3, seed=8)
