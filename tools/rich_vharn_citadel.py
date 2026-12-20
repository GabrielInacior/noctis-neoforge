"""The Vharn Citadel (vharn_citadel): the Exile's fortress at the road to the Cradle.

Vharn would not give up his fire. The Compact cast him out for it and he built a citadel round the thing he refused to put down: a forge that is never allowed to go
out, a barracks of the Draugr who followed him, and a Gate he keeps because he was the first to. Notices are the smiths' and the gate-wardens': short, hot, practical.
Hung by tools/story_pass.py.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from story_lore import build  # noqa: E402

SID = 'vharn_citadel'
NOTES = {
    'hall': [
        (['Vharn keeps the', 'Gate. Vharn', 'keeps the fire.'], ['Vharn guarda o', 'Portão. Vharn', 'guarda o fogo.']),
        (['The road to the', 'Cradle starts', 'here.'], ['A estrada para o', 'Berço começa', 'aqui.']),
        (['Exiles drink', 'first. Then', 'the road.'], ['Exilados bebem', 'primeiro. Depois', 'a estrada.']),
        (['Do not put the', 'fire down. It', 'will not rise.'], ['Não largue o', 'fogo. Ele não', 'volta a subir.']),
        (['Cast out is', 'not cast away.'], ['Expulso não é', 'descartado.']),
    ],
    'war': [
        (['The Gate is', 'watched at all', 'hours. By us.'], ['O Portão é', 'vigiado em todas', 'as horas. Por nós.']),
        (['Armour: oiled', 'at dawn.', 'Blades: sharp.'], ['Armadura untada', 'ao amanhecer.', 'Lâminas afiadas.']),
        (['Sentry: report', 'what you see,', 'not what you fear.'], ['Sentinela: relate', 'o que vê, não', 'o que teme.']),
        (['No Compact', 'warrant stands', 'in this hall.'], ['Nenhum mandado do', 'Pacto vale', 'neste salão.']),
        (['Pikes are not', 'for show.'], ['Lanças não são', 'para exibição.']),
    ],
    'store': [
        (['Coal: weighed.', 'Iron: counted.', 'Fire: not.'], ['Carvão: pesado.', 'Ferro: contado.', 'Fogo: não.']),
        (['Take only what', 'the forge needs.'], ['Leve só o que a', 'forja precisa.']),
        (['Ingots to the', 'left. Slag to', 'the pit.'], ['Lingotes à', 'esquerda. Escória', 'ao fosso.']),
        (['The Cinder Heart', 'is not stored.', 'It is kept.'], ['O Coração de Brasa', 'não se guarda.', 'Se mantém.']),
    ],
    'sleep': [
        (['The Host rests', 'in shifts.', 'The fire does not.'], ['O Bando descansa', 'em turnos.', 'O fogo não.']),
        (['Coffins are', 'banked, not', 'locked.'], ['Caixões são', 'enfileirados,', 'não trancados.']),
        (['Bunk by watch,', 'not by rank.'], ['Beliche por', 'turno, não por', 'posto.']),
    ],
    'study': [
        (['Maps of the', 'road. Keep them', 'dry.'], ['Mapas da', 'estrada. Mantenha', 'secos.']),
        (['Keepers of the', 'Gate are listed', 'first.'], ['Guardiões do', 'Portão listados', 'primeiro.']),
        (['What the Pilgrim', 'Key opens is', 'not the Gate.'], ['O que a Chave do', 'Peregrino abre', 'não é o Portão.']),
    ],
    'feast': [
        (['Food is hot', 'or it is not', 'food.'], ['Comida é quente', 'ou não é', 'comida.']),
        (['Sit with your', 'watch.'], ['Sente-se com', 'seu turno.']),
        (['No toasts to the', 'Compact.'], ['Sem brindes ao', 'Pacto.']),
    ],
    'holy': [
        (['The forge is a', 'shrine. Do not', 'spit.'], ['A forja é um', 'santuário. Não', 'cuspa.']),
        (['A hand on the', 'anvil before', 'you swear.'], ['Uma mão na', 'bigorna antes', 'de jurar.']),
    ],
    'crypt': [
        (['Those who held', 'the Gate before', 'us. Rest.'], ['Os que seguraram', 'o Portão antes', 'de nós. Descansem.']),
        (['Vharn knew', 'each by name.'], ['Vharn conhecia', 'cada um pelo', 'nome.']),
    ],
}
BOOKS = [
    ('fire', 'study', 'Why I Kept the Fire', 'Vharn', [
        ('They asked me to put it down. A small thing, a gesture, in a room with a ring of the old ones watching. I looked at what I was holding and I understood that if I put it down I would not be able to say I had ever held it.',
         'Pediram que eu o largasse. Uma coisa pequena, um gesto, numa sala com um círculo dos antigos olhando. Olhei para o que segurava e entendi que, se o largasse, não poderia dizer que alguma vez o segurara.'),
        ('So I kept it, and they cast me out, and I have not regretted it for one hour. I have regretted it for a great many minutes, which is different, and which I will not discuss.',
         'Então o guardei, e eles me expulsaram, e não me arrependi nem por uma hora. Arrependi-me por muitos minutos, o que é diferente, e não vou discutir.')]),
    ('gate', 'war', 'On the Gate', 'Warden Eskil', [
        ('We were the first keepers of it, and the Compact has forgotten that, which suits both parties. The Gate does not need to be defended. It needs to be remembered.',
         'Fomos os primeiros guardiões dele, e o Pacto esqueceu isso, o que convém aos dois lados. O Portão não precisa ser defendido. Precisa ser lembrado.')]),
    ('smith', 'store', 'The Smith\'s Complaint', 'Smith Orm', [
        ('The Heart takes a ton of coal a week and gives back nothing a person can hold. I do not complain. I weigh the coal. I write the weight. I am told that is the work.',
         'O Coração consome uma tonelada de carvão por semana e não devolve nada que alguém possa segurar. Não reclamo. Peso o carvão. Anoto o peso. Dizem que esse é o trabalho.')]),
]
LORE, STORY = build(SID, NOTES, BOOKS, notes=90, wood='crimson', gap=2, seed=5)
