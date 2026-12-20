"""Phase 6 notices, fourth part: the Red Abbey (blood_citadel) and the asylum (plague_asylum), whose signs come from the dungeon engine's themes
(war, service, holy, crypt, living) instead of the story pass. `lore_phase6.extend(LORE)` adds them to the profile; `tools/sign_variety.py` swaps the repeated signs
of the finished template for them. Same format as tools/lore_phase6.py.
"""
from lore_phase6 import add

# ---------------------------------------------------------------- blood_citadel: the Red Abbey in the Nether, still keeping Lysenne's tithe
add('blood_citadel', 'war', """
Sentries pace the row. They do not wake it. | Sentinelas percorrem a fileira. Não a acordam.
The Abbey's doors are open. That is the defence. | As portas da Abadia estão abertas. Essa é a defesa.
Salt the sill. Nothing here needs keeping out. | Sal no limiar. Nada aqui precisa ser barrado.
Two on the stair, two on the roof, none at the door. | Dois na escada, dois no telhado, nenhum na porta.
Halberds on the wall. Prayers on the floor. | Alabardas na parede. Orações no chão.
The watch is a courtesy to the sleepers. | A ronda é uma cortesia aos que dormem.
Relieve the watch quietly. | Rendam a ronda em silêncio.
Report a cold hand to the Prioress. | Relate mão fria à Priora.
Vharn's road is one day east. Say nothing of it. | A estrada de Vharn fica a um dia a leste. Nada diga.
The tithe wagon leaves at the third bell. | A carroça do dízimo sai no terceiro toque.
""")
add('blood_citadel', 'service', """
Cups on the left shelf. | Taças na prateleira esquerda.
Clean cloth for each donor. | Pano limpo para cada doador.
The rota is on the door. Initial it. | A escala está na porta. Rubrique.
Honey for after. The sweetest first. | Mel para depois. O mais doce primeiro.
Warm the cup in both hands. | Aqueça a taça com as duas mãos.
Linen is changed at the fourth bell. | O linho é trocado no quarto toque.
Nobody is asked twice in a night. | Ninguém é pedido duas vezes numa noite.
Sit them down. Then ask. | Sente-os. Depois peça.
Blue cup: the old. Green: the young. | Taça azul: os velhos. Verde: os jovens.
Count the cups back in. All of them. | Conte as taças na volta. Todas.
Water first. Always water first. | Água primeiro. Sempre água primeiro.
The bread is for the one who gave. | O pão é de quem deu.
""")
add('blood_citadel', 'holy', """
Kneel at the rail. The floor is warm. | Ajoelhe no balaústre. O chão está quente.
The altar is a table. The table is open. | O altar é uma mesa. A mesa está aberta.
Compline is sung low. The sleepers listen. | As Completas são cantadas baixo. Os que dormem escutam.
A candle for each who gave and went home. | Uma vela por cada um que deu e voltou para casa.
A candle for each who gave and did not. | Uma vela por cada um que deu e não voltou.
We keep the tithe. We do not keep the givers. | Guardamos o dízimo. Não guardamos quem dá.
The Abbess's seat is empty. It is dusted. | O assento da Abadessa está vazio. É espanado.
Bless the cup. Do not bless the hunger. | Benza a taça. Não benza a fome.
Prime is at the second bell. Be silent. | Prima é ao segundo toque. Faça silêncio.
The choir is in the walls. Listen. | O coro está nas paredes. Escute.
""")
add('blood_citadel', 'crypt', """
The Abbey's dead, in the order they gave. | Os mortos da Abadia, na ordem em que deram.
No candle at the sixth row. She is expected. | Sem vela na sexta fileira. Ela é esperada.
Rest. The house is open. Someone may need it. | Descanse. A casa está aberta. Alguém pode precisar.
A cloth for each lid, changed on Fridays. | Um pano para cada tampa, trocado às sextas.
The plague year, in forty niches. | O ano da peste, em quarenta nichos.
They are not asleep. They are being kind. | Não estão dormindo. Estão sendo gentis.
Do not count the niches aloud. | Não conte os nichos em voz alta.
Names are cut small. A finger will do. | Nomes são gravados pequenos. Um dedo basta.
""")
add('blood_citadel', 'living', """
The rota is full. It was always full. | A escala está cheia. Sempre esteve.
Vials by the pound. Ingots by the pair. | Frascos por libra. Lingotes por par.
Ledger of the tithe: the sum is not the point. | Livro do dízimo: a soma não é o ponto.
The Prioress reads aloud on Sundays. | A Priora lê em voz alta aos domingos.
Letters from the Overworld go unanswered. | Cartas do Mundo Superior ficam sem resposta.
Do not leave the Abbey by the road. | Não deixe a Abadia pela estrada.
The Nether is loud. The Abbey is not. | O Nether é barulhento. A Abadia não.
Keep the door. Someone may need it. | Guarde a porta. Alguém pode precisar.
Count the ones who came back for bread. | Conte os que voltaram pelo pão.
""")

# ---------------------------------------------------------------- plague_asylum: Matron, Dr Pym and the wards
add('plague_asylum', 'service', """
Bed 14: do not move it. | Leito 14: não o mova.
Diet: broth, bread, silence. | Dieta: caldo, pão, silêncio.
Linen is boiled on Tuesdays. | O linho é fervido às terças.
Matron's tea is at four. Not before. | O chá da Matrona é às quatro. Não antes.
Windows painted shut. | Janelas pintadas fechadas.
Keep the kettle low. They startle. | Mantenha a chaleira baixa. Eles se assustam.
Gloves are boiled with the linen. | Luvas são fervidas com o linho.
Every spoon is counted. | Cada colher é contada.
Take the pulse. Then take the keys. | Tome o pulso. Depois as chaves.
Do not answer the bell after nine. | Não atenda o sino depois das nove.
The mop is for the corridor. The ward cleans itself. | O esfregão é para o corredor. A ala se limpa sozinha.
Nurses: smile on the stair, not in the ward. | Enfermeiras: sorriam na escada, não na ala.
""")
add('plague_asylum', 'crypt', """
The cold room is cold on purpose. | A sala fria é fria de propósito.
Ward 4: no visitors, no doctors, no plan. | Ala 4: sem visitas, sem médicos, sem planta.
Drawers are labelled by number. Not name. | Gavetas são rotuladas por número. Não nome.
Lime on the stair. Lime on the sill. | Cal na escada. Cal no peitoril.
Do not read the chart aloud. | Não leia a ficha em voz alta.
Chains are for the night. Straps for the day. | Correntes são da noite. Tiras, do dia.
The bell rings from inside. Ignore it. | O sino toca por dentro. Ignore.
Log screams as weather. | Registre gritos como clima.
The drain is not for blood. Mostly. | O ralo não é para sangue. Quase sempre.
Restraints are removed at dawn, if dawn. | Contenções são retiradas ao amanhecer, se houver.
Wipe the table. Then the floor. Then the wall. | Limpe a mesa. Depois o chão. Depois a parede.
""")
add('plague_asylum', 'living', """
Dr Pym is in. Dr Pym is always in. | O Dr. Pym está. O Dr. Pym sempre está.
Matron reads every letter. Twice. | A Matrona lê toda carta. Duas vezes.
Patients keep numbers, not names. | Pacientes têm números, não nomes.
The garden is for the doctors. | O jardim é dos médicos.
Staff: initial the sheet at the stair. | Equipe: rubrique a folha na escada.
Rounds at six, ten, two, and whenever. | Rondas às seis, dez, duas e quando for.
The clock in the hall is two minutes slow. Keep it so. | O relógio do saguão atrasa dois minutos. Mantenha.
A patient who laughs is logged. | Paciente que ri é anotado.
A patient who is silent is logged twice. | Paciente que se cala é anotado duas vezes.
Curtains are drawn at the first scream. | Cortinas são fechadas ao primeiro grito.
Do not call it a cure. Call it a regimen. | Não chame de cura. Chame de regime.
""")
add('plague_asylum', 'holy', """
The chapel is unheated. It is thought to help. | A capela não é aquecida. Acredita-se que ajude.
Hymns are limited to three verses. | Hinos são limitados a três versos.
Pray silently. The ward is listening. | Reze em silêncio. A ala escuta.
Confession is heard on Wednesdays. | A confissão é ouvida às quartas.
A candle for each patient. The wick is short. | Uma vela por paciente. O pavio é curto.
Bless the ward. Do not bless the door. | Benza a ala. Não benza a porta.
""")

# ---------------------------------------------------------------- crimson_castle: Countess Maren's castle (four hundred and seventeen casts)
add('crimson_castle', 'war', """
Rooks on the wall at dusk. Wolves in the yard. | Corvos na muralha ao anoitecer. Lobos no pátio.
The Marshal inspects at the second bell. | O Marechal inspeciona ao segundo toque.
Hunters count our windows. | Caçadores contam nossas janelas.
Silver is left at the gatehouse. | A prata fica na guarita.
Whoever opens the east door answers for it. | Quem abrir a porta leste responde por isso.
Spare lanterns on the stair. Do not carry fire. | Lanternas sobressalentes na escada. Não leve fogo.
The wall is thin at the second window. Do not say. | A parede é fina na segunda janela. Não diga.
The drill is silent. So is the guard. | O treino é silencioso. A guarda também.
""")
add('crimson_castle', 'service', """
Bread for the household. Pudding for the Countess. | Pão para a casa. Morcela para a Condessa.
Do not carry a tray past the nursery door. | Não leve bandeja pela porta do quarto das crianças.
Linen on the left. Shrouds on the right. | Linho à esquerda. Mortalhas à direita.
The cellar door is locked. Check it twice. | A porta da adega está trancada. Confira duas vezes.
Scrub the stair at dawn. | Esfregue a escada ao amanhecer.
Guests who stay past the third course: ask Hesk. | Convidados após o terceiro prato: fale com Hesk.
The cook is not to be thanked. | A cozinheira não deve ser agradecida.
Salt, not sugar, for the Countess's tea. | Sal, não açúcar, para o chá da Condessa.
Wipe the mould. Not the plaster. | Limpe o mofo. Não o gesso.
""")
add('crimson_castle', 'holy', """
Saint Vesper has a niche. Do not fill it. | São Vesper tem um nicho. Não o preencha.
Brother Aldwin preaches at dusk. Attend. | O Irmão Aldwin prega ao anoitecer. Compareça.
Light one candle, not two. | Acenda uma vela, não duas.
She prays to no one. Be quiet about it. | Ela reza a ninguém. Seja discreto.
The oratory is cold by choice. | O oratório é frio por escolha.
""")
add('crimson_castle', 'crypt', """
Four hundred and seventeen, and none for her. | Quatrocentas e dezessete, e nenhuma para ela.
The bones are counted. They are still ours. | Os ossos são contados. Ainda são nossos.
Do not hold a mask to the light. | Não erga uma máscara contra a luz.
Cold keeps the faces from changing. | O frio impede os rostos de mudar.
Pray in the lower chapel. Not to it. | Reze na capela inferior. Não para ela.
Quiet. The casts are drying. | Silêncio. Os moldes estão secando.
""")
add('crimson_castle', 'living', """
The Countess receives on Thursdays. | A Condessa recebe às quintas.
Dust the casts on Friday. Gently. | Espane os moldes na sexta. Com delicadeza.
Do not sit in the empty frame. | Não sente na moldura vazia.
Osric's sums do not close. Do not tell him. | As contas de Osric não fecham. Não conte a ele.
Ink on the map room table is not a stain. | Tinta na mesa da sala dos mapas não é mancha.
Letters go out at dawn. Nothing comes in. | Cartas saem ao amanhecer. Nada entra.
The gallery is long. Walk it slowly. | A galeria é longa. Percorra-a devagar.
Wine casks: counted. Candles: counted. Faces: counted. | Barris: contados. Velas: contadas. Rostos: contados.
Marshal Vell takes no visitors. | O Marechal Vell não recebe visitas.
""")
