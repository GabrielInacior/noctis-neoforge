"""Phase 6 notices: more distinct texts for the structures whose story pass repeated the same few signs (docs/INTERIORS_STRUCTURES.md, seventeenth batch).

`tools/story_lore.build()` merges `extra(sid)` into the table of a profile before it builds the Lore, so every rich_<id>.py profile that goes through `build` gets the new
notices without being edited. One string per notice: 'English | Portuguese' (a notice is wrapped to the 90 pixel sign width by `story_lore.even`, 4 lines at most, so keep a
text under about 60 characters). A purpose is where the story pass finds the notice (hall = no furniture of its own nearby, so `hall` is the general pool of a building).

The names and rules used here that docs/LORE.md does not carry are recorded in its section 13 ("Canon-proposed lore of the structures") with what they depend on.
"""
X = {}


def add(sid, purpose, block):
    rows = X.setdefault(sid, {}).setdefault(purpose, [])
    for ln in block.strip().splitlines():
        ln = ln.strip()
        if ln:
            en, pt = ln.split(' | ')
            rows.append(f'{en}|{pt}')


def extra(sid):
    """{purpose: ['en|pt', ...]} of the phase 6 notices of a structure (empty when it has none)."""
    return X.get(sid, {})


# ---------------------------------------------------------------- vharn_citadel: the Exile's fortress (forge, Gate, Draugr barracks)
add('vharn_citadel', 'hall', """
Visitors state their business, then their debts. | Visitantes declaram seu assunto, depois suas dívidas.
Warm yourself. The fire is the only courtesy. | Aqueça-se. O fogo é a única cortesia.
Vharn does not receive. He is found. | Vharn não recebe. É encontrado.
Soot on the sill means the watch has passed. | Fuligem no parapeito: a ronda já passou.
We left the Compact. We did not leave each other. | Deixamos o Pacto. Não deixamos uns aos outros.
Do not ask who was cast out first. | Não pergunte quem foi expulso primeiro.
The stair is steep so the tired turn back. | A escada é íngreme para os cansados voltarem.
Doors here open outward. For the fire's sake. | Aqui as portas abrem para fora. Por causa do fogo.
Boots off the iron. It remembers footsteps. | Botas fora do ferro. Ele lembra de passos.
A cold hearth is reported to the warden. | Lareira fria se comunica ao guardião.
Every wall here was a gift of someone's anger. | Cada parede aqui foi dádiva da raiva de alguém.
The Gate hums on the third night. Do not hum back. | O Portão zumbe na terceira noite. Não zumbi de volta.
""")
add('vharn_citadel', 'war', """
Pikes down at the Gate, up on the stair. | Lanças baixas no Portão, altas na escada.
Draugr drill at the second bell. Stay clear. | Os Draugr treinam no segundo toque. Afaste-se.
A dented shield is an honest shield. | Escudo amassado é escudo honesto.
Forge-sworn mail is hung, never stacked. | Malha jurada à forja se pendura, nunca se empilha.
Halberd: haft oiled, blade bare. | Alabarda: cabo untado, lâmina nua.
Wardens eat after the watch, not before. | Guardiões comem depois da ronda, não antes.
Report smoke on the road. Smoke is never nothing. | Relate fumaça na estrada. Fumaça nunca é nada.
Quench in the trough. Never in the well. | Tempere na gamela. Nunca no poço.
The Gate is held, not guarded. | O Portão é mantido, não guardado.
""")
add('vharn_citadel', 'store', """
Ash is sold to the Cradle road. Do not sweep it. | A cinza vai para a estrada do Berço. Não varra.
Iron by weight. Coal by faith. | Ferro por peso. Carvão por fé.
Bellows leather: oiled monthly. | Couro de fole: untado todo mês.
Clinker bin. Gloves first. | Caixa de escória. Luvas primeiro.
Hammers hang by their owners' marks. | Martelos pendem pela marca de seus donos.
Spare tongs. Ask the smith. Then ask again. | Tenazes extras. Pergunte ao ferreiro. Depois de novo.
Charcoal sacks: three high, not four. | Sacos de carvão: três de altura, não quatro.
""")
add('vharn_citadel', 'sleep', """
Bunks warm from the last shift. Bring a lamp. | Beliches mornos do último turno. Traga uma lamparina.
A Draugr bunk is not for visitors. | Beliche de Draugr não é para visitas.
Sleep with the forge at your back. | Durma com a forja às costas.
No curtains. We have nothing to hide but the fire. | Sem cortinas. Só escondemos o fogo.
Wake for the horn. Not for the dark. | Acorde pelo toque do chifre. Não pelo escuro.
Boots by the bed. Gloves in the boots. | Botas junto à cama. Luvas nas botas.
""")
add('vharn_citadel', 'study', """
Roll of the Gate-keepers, oldest at the top. | Rol dos guardiões do Portão, o mais antigo no topo.
Maps are copied by hand. Hands are not copied. | Mapas se copiam à mão. Mãos não se copiam.
The Compact's writ is kept here for burning. | O mandado do Pacto é guardado aqui para queimar.
A list of what the fire has been asked to forget. | Lista do que pediram ao fogo para esquecer.
Road tolls: paid in coal, not coin. | Pedágios da estrada: pagos em carvão, não moeda.
""")
add('vharn_citadel', 'feast', """
Stew is thick enough to stand a spoon. | O ensopado é grosso o bastante para firmar a colher.
Ale cooled on the forge sill. It is warm anyway. | Cerveja esfriada no peitoril da forja. Está morna igual.
Eat standing if the horn is near. | Coma de pé se o chifre estiver perto.
The ladle belongs to the cook. Mind your hands. | A concha é do cozinheiro. Cuidado com as mãos.
Salt is dear. Do not ask for more. | Sal é caro. Não peça mais.
""")
add('vharn_citadel', 'holy', """
The anvil is where oaths are made small and true. | A bigorna é onde juramentos ficam pequenos e verdadeiros.
Sparks are the forge's prayer. Let them rise. | Faíscas são a prece da forja. Deixe-as subir.
No names are carved here. Only marks. | Aqui não se gravam nomes. Só marcas.
Stand still when the hammer falls. | Fique parado quando o martelo cair.
""")
add('vharn_citadel', 'crypt', """
Gate-keepers, in the order they held it. | Guardiões, na ordem em que a mantiveram.
No names. The marks on the lid are the names. | Sem nomes. As marcas na tampa são os nomes.
They stood until they were relieved. Nobody came. | Ficaram até serem rendidos. Ninguém veio.
""")

# ---------------------------------------------------------------- ashen_warren: Dagan the Lean's pack camp
add('ashen_warren', 'hall', """
Pups sleep inside the ring. Always inside. | Filhotes dormem dentro do círculo. Sempre dentro.
Whoever finds the door open says nothing. | Quem achar a porta aberta não diz nada.
The warren has one rule: count. | A toca tem uma regra: contar.
Nineteen winters, and the count is the same. | Dezenove invernos, e a conta é a mesma.
Wolves in every country. Wolves at every door. | Lobos em todos os países. Lobos em toda porta.
Dagan hunts. We keep the fires. | Dagan caça. Nós mantemos as fogueiras.
Do not whistle at night. It sounds like calling. | Não assobie à noite. Soa como chamado.
Ash is smeared on the threshold. Step over it. | Cinza no limiar. Passe por cima.
Visitors are sniffed. Be patient. | Visitantes são farejados. Tenha paciência.
Whatever it was, it came in smiling. | Fosse o que fosse, entrou sorrindo.
Hush. The wind has a name tonight. | Silêncio. O vento tem nome esta noite.
Nobody sleeps at the door. Nobody. | Ninguém dorme na porta. Ninguém.
Hunting is for the strong. Counting is for everyone. | Caçar é para os fortes. Contar é para todos.
The pups ask where the others went. Say: hunting. | Os filhotes perguntam onde os outros foram. Diga: caçando.
""")
add('ashen_warren', 'sleep', """
Litter of the dry spring. Do not wake. | Ninhada da primavera seca. Não acorde.
Aska's den. She bites in her sleep. | Toca de Aska. Ela morde dormindo.
Four pups here. Count them twice. | Quatro filhotes aqui. Conte duas vezes.
The smallest den holds the oldest rule. | A menor toca guarda a regra mais antiga.
Straw changed at the new moon. | Palha trocada na lua nova.
Hide beds are for the injured. | Camas de couro são para os feridos.
The warm wall is for the youngest. | A parede quente é para os mais novos.
Nobody sleeps deep. That is not a fault. | Ninguém dorme fundo. Não é defeito.
""")
add('ashen_warren', 'store', """
Venison, hung four days. | Veado, quatro dias pendurado.
Salt fish for the lean moon. | Peixe salgado para a lua magra.
The rendering pot: cold by morning. | A panela de gordura: fria até de manhã.
Hide stack. Rawest at the bottom. | Pilha de peles. As mais cruas embaixo.
Bone-marrow jars. Pups first. | Potes de tutano. Filhotes primeiro.
Lamp oil: one thumb a night. | Óleo de lamparina: um dedo por noite.
Sacks of acorn flour. Keep dry. | Sacos de farinha de bolota. Mantenha seco.
""")
add('ashen_warren', 'war', """
Scars are counted at the fire. | Cicatrizes são contadas na fogueira.
Fangs sharpened on the grey stone. | Presas afiadas na pedra cinzenta.
The hunt leaves at dusk. Return with the sun. | A caçada sai ao anoitecer. Volte com o sol.
Lone wolves are not lone. Someone follows. | Lobo solitário não é solitário. Alguém segue.
Whoever hunts the Warren is already known. | Quem caça a Toca já é conhecido.
Take the scent from the doorway. Say nothing. | Tire o rastro da porta. Não diga nada.
Spears are for those who cannot change. | Lanças são para quem não pode mudar.
""")
add('ashen_warren', 'holy', """
Bones on the stone, once a moon. | Ossos na pedra, uma vez por lua.
Howl for the ones who did not come back. | Uive pelos que não voltaram.
The moon was kind once. We remember it. | A lua já foi gentil. Nós lembramos.
A bowl of ash for the thing we do not name. | Uma tigela de cinza para o que não nomeamos.
""")
add('ashen_warren', 'feast', """
The kill is shared. The grief is shared. | A caça se divide. O luto se divide.
Eat quickly. Look up often. | Coma rápido. Olhe para cima sempre.
Broth for the weak, marrow for the young. | Caldo para os fracos, tutano para os jovens.
Sit with your back to the wall. | Sente-se de costas para a parede.
""")

# ---------------------------------------------------------------- ember_bastion: Steinar's Host (Cinder Pact keep)
add('ember_bastion', 'hall', """
Write your debt on the wall. The wall remembers. | Escreva sua dívida na parede. A parede lembra.
The Host does not hurry. The Host is owed. | A Hoste não se apressa. A Hoste é credora.
Welcome. State what you owe, and to whom. | Bem-vindo. Diga o que deve, e a quem.
The Regent keeps Steinar's seat warm. | O Regente mantém aquecido o assento de Steinar.
Steinar sleeps. His ledger does not. | Steinar dorme. O livro dele não.
Debts are inherited, like eyes. | Dívidas são herdadas, como os olhos.
Nobody here is forgiven. Nobody is forgotten. | Aqui ninguém é perdoado. Ninguém é esquecido.
The road to the Palace starts at the Bastion. | A estrada para o Palácio começa no Bastião.
Hang your cloak on the left. Hang your pride at the door. | Pendure a capa à esquerda. O orgulho, na porta.
Embers keep better than promises. | Brasas duram mais que promessas.
A guest is a debtor who has not been told. | Hóspede é devedor que ainda não foi avisado.
Sareth's seal is the only one that counts. | O selo de Sareth é o único que vale.
""")
add('ember_bastion', 'war', """
Muster in the yard when the second horn sounds. | Reunir no pátio quando o segundo chifre soar.
Pay the armourer in kind. | Pague ao armeiro em espécie.
A broken blade is returned. An oath is kept. | Lâmina quebrada se devolve. Juramento se guarda.
Count the arrows. Then count the men. | Conte as flechas. Depois os homens.
The gate is shut at the first star. | O portão fecha na primeira estrela.
Sentry: one lantern, one horn, no sleep. | Sentinela: uma lanterna, um chifre, nenhum sono.
Archers on the east wall at dusk. | Arqueiros na muralha leste ao anoitecer.
Rust is a debt too. Oil it. | Ferrugem também é dívida. Unte.
Spear butts are for knocking. | Cabos de lança são para bater à porta.
""")
add('ember_bastion', 'store', """
Barrel nine: pitch. Do not light a pipe. | Barril nove: piche. Não acenda cachimbo.
Cheese for the long watch. Count it. | Queijo para a vigília longa. Conte.
Kindling is owed to the hearth, always. | Gravetos são devidos à lareira, sempre.
Salt pork: two barrels. One is for the grey horse. | Porco salgado: dois barris. Um é para o cavalo cinzento.
Grain by the sack, ledgered by the pound. | Grão por saco, anotado por libra.
Lanterns refilled at noon. | Lanternas reabastecidas ao meio-dia.
Tallow candles. Wax is for the Palace. | Velas de sebo. Cera é para o Palácio.
""")
add('ember_bastion', 'sleep', """
Bunk 12 is unpaid. Do not sit on it. | O beliche 12 está em dívida. Não sente nele.
Snore and owe a round. | Roncou, deve uma rodada.
The last bunk is always kept. | O último beliche é sempre guardado.
Rest. The Host will wake you for what you owe. | Descanse. A Hoste o acordará pelo que deve.
Hammocks by the east wall: the night watch. | Redes na parede leste: a ronda da noite.
Blankets are loaned. Not given. | Cobertores são emprestados. Não dados.
""")
add('ember_bastion', 'feast', """
Table of the second company. Mind the third seat. | Mesa da segunda companhia. Cuidado com o terceiro assento.
Roast on Sundays. The rest is gruel. | Assado aos domingos. O resto é mingau.
Toast: To the Host. To the debt. To the road. | Brinde: À Hoste. À dívida. À estrada.
Whoever cooks is owed a favour. | Quem cozinha merece um favor.
Crumbs go to the dogs, not the walls. | Migalhas vão aos cães, não às paredes.
""")
add('ember_bastion', 'study', """
Page 41 is torn. It was always torn. | A página 41 está rasgada. Sempre esteve.
Names inked in red are settled. In black, open. | Nomes em vermelho estão quitados. Em preto, abertos.
Receipts: kept. Apologies: not accepted. | Recibos: guardados. Desculpas: não aceitas.
The roll is read aloud on the first of the month. | O rol se lê em voz alta no dia primeiro.
""")
add('ember_bastion', 'holy', """
A candle for each debt that was forgiven. There are none. | Uma vela por cada dívida perdoada. Não há nenhuma.
Pray for the horse. It owes nothing. | Reze pelo cavalo. Ele não deve nada.
""")

# ---------------------------------------------------------------- frost_longhouse: Hrodulf's hall (Frostfang)
add('frost_longhouse', 'hall', """
Hrodulf is at the high seat. Mind your tongue. | Hrodulf está no alto assento. Cuidado com a língua.
Three wars. Three peaces. No fourth. | Três guerras. Três pazes. Sem quarta.
Wipe your boots. The floor is swept for cousins. | Limpe as botas. O chão é varrido para os primos.
Wolf, man, or neither: knock on the post. | Lobo, homem ou nenhum: bata no poste.
Quarrels are carried outside. Weather is inside. | Brigas vão lá fora. O mau tempo fica dentro.
The longhouse is long so the quarrel is slow. | A casa é longa para a briga ser lenta.
Four months. We do not say more. | Quatro meses. Não dizemos mais.
Blood on Monday. Mead on Friday. | Sangue na segunda. Hidromel na sexta.
Beams are carved with every guest-right kept. | As vigas levam entalhe de cada hospitalidade cumprida.
A stranger counts as a cousin until Friday. | Forasteiro vale como primo até sexta.
Hrodulf says: one honest insult beats ten kindnesses. | Hrodulf diz: um insulto honesto vale dez gentilezas.
""")
add('frost_longhouse', 'feast', """
The long table seats forty. It is rarely full. | A mesa longa leva quarenta. Raramente lota.
Pass the horn, do not keep it. | Passe o chifre, não o guarde.
Meat on the bone. Teeth are for the bone. | Carne no osso. Dentes são para o osso.
The skald is fed first. Songs are costly. | O skald come primeiro. Canções custam caro.
Spill a drop for the ones who are not here. | Derrame uma gota pelos que não estão aqui.
Ale for the weather. Mead for the news. | Cerveja para o tempo. Hidromel para as notícias.
""")
add('frost_longhouse', 'sleep', """
The box-bed by the fire is for the old. | A cama-baú junto ao fogo é dos velhos.
Furs are shared. So is the draught. | Peles são divididas. A corrente de ar também.
Cousins sleep in the loft, in rows. | Os primos dormem no sótão, enfileirados.
Cradle by the hearth. Rock it in passing. | Berço junto à lareira. Balance ao passar.
Quiet after the third horn. | Silêncio depois do terceiro chifre.
""")
add('frost_longhouse', 'store', """
Barley, stacked against the north wall. | Cevada, empilhada na parede norte.
Smoked cod. It is older than it looks. | Bacalhau defumado. É mais velho do que parece.
Furs for the first frost. Count them at snow. | Peles para a primeira geada. Conte na neve.
Mead casks. Do not tap the red one. | Barris de hidromel. Não fure o vermelho.
Candle stubs are saved for the stones. | Tocos de vela são guardados para as pedras.
""")
add('frost_longhouse', 'war', """
Shields hang by clan colour. | Escudos pendem pela cor do clã.
Axes by the door. Peace is inside. | Machados à porta. A paz fica dentro.
A notched axe is a story. Ask. | Machado com mossa é uma história. Pergunte.
Spear-length apart in the yard. | A um cabo de lança de distância no pátio.
""")
add('frost_longhouse', 'holy', """
The stone near the door is Liv's. Do not move it. | A pedra junto à porta é de Liv. Não a mova.
Names on the rafters, one for each winter. | Nomes nas vigas, um para cada inverno.
Hold the horn up for the first snow. | Erga o chifre para a primeira neve.
""")

# ---------------------------------------------------------------- bloodmaw_camp: a Bloodmaw war camp (Dagan's pack on the march)
add('bloodmaw_camp', 'hall', """
Strangers wait. The scouts decide. | Forasteiros esperam. Os batedores decidem.
This camp moves. So do you. | Este acampamento se move. Você também.
Fire low. Eyes high. | Fogo baixo. Olhos altos.
Name the nearest village. Do not name the next. | Diga a aldeia mais próxima. Não diga a seguinte.
No bell. No lamp. No song. | Sem sino. Sem lamparina. Sem canção.
Whoever takes the rear takes the scent. | Quem fecha a marcha leva o rastro.
Camp is struck by the second dawn. | O acampamento se desfaz na segunda aurora.
Half the pack sleeps. Half the pack counts. | Metade da matilha dorme. Metade conta.
The tally is kept by those who can still count. | A conta é feita por quem ainda sabe contar.
""")
add('bloodmaw_camp', 'war', """
Spear-points blackened with ash. | Pontas de lança enegrecidas com cinza.
Packs march in threes. Never in twos. | Matilhas marcham em três. Nunca em dois.
The horn is blown once. Do not wait for twice. | O chifre soa uma vez. Não espere a segunda.
Drag marks lead west. Follow quietly. | Marcas de arrasto levam a oeste. Siga em silêncio.
Broken wheels are left as warning. | Rodas quebradas ficam como aviso.
""")
add('bloodmaw_camp', 'store', """
Dried meat. Take a strip, leave a bone. | Carne seca. Leve uma tira, deixe um osso.
Tallow, wicks, flint. | Sebo, pavios, sílex.
The water skins are counted at sunrise. | Os odres são contados ao amanhecer.
""")
add('bloodmaw_camp', 'sleep', """
Sleep in your cloak. Boots under your head. | Durma de capa. Botas sob a cabeça.
Tents are not owned. They are inherited. | Tendas não têm dono. São herdadas.
One eye open. The other is the sentry's. | Um olho aberto. O outro é do sentinela.
""")

# ---------------------------------------------------------------- thornhide_grove: Hesper Rootbound's grove (Thornhide)
add('thornhide_grove', 'hall', """
Each tree here marks a grave. Do not climb. | Cada árvore aqui marca um túmulo. Não suba.
Hemlock grows where the water ran red. | A cicuta cresce onde a água correu vermelha.
Hesper is rooted. Come back in spring. | Hesper está enraizada. Volte na primavera.
Walk the path. The verge is a garden. | Siga o caminho. A margem é um jardim.
Ask before you pick. Everything asks back. | Pergunte antes de colher. Tudo pergunta de volta.
The oldest oak was a gallows once. | O carvalho mais velho já foi forca.
Moss grows on the north side of every name. | O musgo cresce no lado norte de cada nome.
No fire in the grove. The trees are listening. | Sem fogo no bosque. As árvores escutam.
Leave a seed for the one who comes next. | Deixe uma semente para quem vier depois.
Thorns grow in the direction of old wrongs. | Espinhos crescem na direção das velhas ofensas.
""")
add('thornhide_grove', 'holy', """
A name for every shoot. Water them at dusk. | Um nome para cada broto. Regue ao anoitecer.
The grove forgets nothing. Neither should you. | O bosque nada esquece. Você também não.
Press your palm to the bark. It will know you. | Encoste a palma na casca. Ela o reconhecerá.
Where the roots go deep, someone is resting. | Onde as raízes descem fundo, alguém repousa.
""")
add('thornhide_grove', 'store', """
Seeds in clay pots, labelled by grave. | Sementes em potes de barro, rotuladas por túmulo.
Bark strips, drying. Do not touch the dark ones. | Tiras de casca secando. Não toque nas escuras.
Sap jars. The yellow is medicine. The red is not. | Potes de seiva. A amarela é remédio. A vermelha não.
Hemlock, foxglove, nightshade. Gloves. | Cicuta, dedaleira, beladona. Luvas.
""")
add('thornhide_grove', 'sleep', """
A hammock of woven roots. Hesper's, when she sleeps. | Rede de raízes tecidas. De Hesper, quando dorme.
Bedding of fern. Shake out the ticks. | Cama de samambaia. Sacuda os carrapatos.
""")
add('thornhide_grove', 'war', """
Thorn hedges are grown, not built. | Cercas de espinhos crescem, não se constroem.
Snares at the grove's edge. Mind your feet. | Armadilhas na borda do bosque. Cuidado onde pisa.
""")

# ---------------------------------------------------------------- lilin_spire, ivory_keep, nightblade_hideout, gunwarden_watchtower, vesper_manor
add('lilin_spire', 'hall', """
Mind the thorns on the banister. | Cuidado com os espinhos do corrimão.
Courtesies are counted. So are omissions. | Cortesias são contadas. Omissões também.
The spire leans toward the sun. Politely. | A torre se inclina para o sol. Educadamente.
Do not mistake silence for peace. | Não confunda silêncio com paz.
The roses were cut at the window. They remember. | As rosas foram cortadas na janela. Elas lembram.
""")
add('lilin_spire', 'study', """
Sheets for the sun, drafted nightly. | Folhas para o sol, rascunhadas toda noite.
Ink dries slowly in the spire. It is waiting. | A tinta seca devagar na torre. Está esperando.
Do not offer a verb. She will know. | Não ofereça um verbo. Ela saberá.
""")
add('ivory_keep', 'hall', """
The keep is quiet so the houses can sleep. | A fortaleza é quieta para as casas dormirem.
Bread is left. Do not ask who takes it. | O pão é deixado. Não pergunte quem leva.
Doors below are never locked. Never opened. | As portas de baixo nunca são trancadas. Nunca abertas.
We were told to wait. We have waited well. | Mandaram esperar. Esperamos bem.
Strangers: wipe your feet. The sleepers are light. | Forasteiros: limpem os pés. Os que dormem têm sono leve.
Forty households. Forty reasons to be quiet. | Quarenta casas. Quarenta motivos para o silêncio.
The Steward counts rooftops, not heads. | A Intendente conta telhados, não cabeças.
Rent has been paid every night. Quietly. | O aluguel foi pago toda noite. Em silêncio.
""")
add('ivory_keep', 'store', """
Bread, salt, candles. In that order. | Pão, sal, velas. Nessa ordem.
Spare keys to doors we do not use. | Chaves reservas de portas que não usamos.
""")
add('nightblade_hideout', 'hall', """
Lamb says: good work is tidy work. | Lamb diz: bom trabalho é trabalho limpo.
The cellar door sticks. That is on purpose. | A porta do porão emperra. É de propósito.
Wipe the blade. Wipe the table. Wipe the thought. | Limpe a lâmina. Limpe a mesa. Limpe o pensamento.
A kettle on. Someone is always expected. | Chaleira no fogo. Sempre se espera alguém.
Whoever whistles pays for the tea. | Quem assobia paga o chá.
Knock like a neighbour. Leave like a stranger. | Bata como vizinho. Saia como estranho.
""")
add('nightblade_hideout', 'war', """
The needle is for stitching. Also for the other. | A agulha serve para costurar. Também para a outra coisa.
Count your knives going in, and out. | Conte suas facas ao entrar e ao sair.
""")
add('gunwarden_watchtower', 'hall', """
The wind tells you first. Listen. | O vento avisa primeiro. Escute.
Marshal Reed watches the north road. | A Marechal Reed vigia a estrada norte.
Count the stairs. They count you. | Conte os degraus. Eles contam você.
Do not lean on the parapet. It is old. | Não se apoie no parapeito. É velho.
The lamp is lit for travellers. And for her. | A lamparina acende para viajantes. E para ela.
Keep your voice down. Sound carries to the pass. | Fale baixo. O som chega até o desfiladeiro.
""")
add('gunwarden_watchtower', 'war', """
Targets are paper. Practice is not. | Alvos são de papel. A prática não.
Check the sight. Check it again. | Confira a mira. Confira de novo.
""")
add('vesper_manor', 'hall', """
The Countess keeps a candle for each unfinished letter. | A Condessa guarda uma vela para cada carta inacabada.
Mind the third stair. It is loud on purpose. | Cuidado com o terceiro degrau. Range de propósito.
Portraits are turned to the wall in the evening. | Retratos viram para a parede à noite.
Servants use the left stair. | Criados usam a escada da esquerda.
Do not ask about the nursery. | Não pergunte sobre o quarto das crianças.
""")
add('vesper_manor', 'study', """
Her letters are signed. Rarely sent. | Suas cartas são assinadas. Raramente enviadas.
Account book: year after year, the same sum. | Livro de contas: ano após ano, a mesma soma.
""")
add('vesper_manor', 'sleep', """
The blue room is for the guest who will stay. | O quarto azul é para o hóspede que ficará.
The nurse's chair is kept at the bed. | A cadeira da ama fica junto à cama.
""")
add('vesper_manor', 'crypt', """
Names scratched out, then carved again. | Nomes riscados, depois entalhados de novo.
The youngest is closest to the stair. | A mais nova fica perto da escada.
""")


import lore_phase6b  # noqa: E402,F401  (the second half of the tables)
import lore_phase6c  # noqa: E402,F401  (the general voice of the buildings that still repeated)


def extend(lore):
    """Add the phase 6 notices of a dungeon-engine profile (signs `p6_<theme><n>`, listed in lore.notes[theme]); the story-pass profiles get theirs through story_lore.build."""
    import story_lore
    for purpose, rows in X.get(lore.sid, {}).items():
        for i, r in enumerate(rows):
            en, pt = r.split('|')
            en, pt = story_lore.even([en], [pt])
            key = f'p6_{purpose}{i}'
            lore.signs[key] = (en, pt)
            if key not in lore.notes.setdefault(purpose, []):
                lore.notes[purpose].append(key)


import lore_phase6d  # noqa: E402,F401  (the Red Abbey and the asylum)
