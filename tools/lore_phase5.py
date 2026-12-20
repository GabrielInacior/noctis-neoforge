"""Story tables of the phase-5 profiles (tools/rich_<id>.py shims import their table from here).

One table per structure id: `notes` maps a purpose (hall, study, holy, war, sleep, store, feast, crypt) to compact strings
'English line/English line|Linha em portugues/linha', `books` lists (book id, purpose, title, author, [(English page, Portuguese page), ...]) and `story` the knobs of
tools/story_pass.py (notes wanted, sign wood, spacing, seed). The lore is that of docs/LORE.md section 5 (the Elders' wants and secrets) and is kept short; what
the document does not say is invented minimally and listed in the CHANGELOG ("Invented, to confirm").
"""

T = {}


def table(sid, rows, books, **story):
    T[sid] = (rows, books, story)


def parse(notes):
    out = {}
    for purpose, rows in notes.items():
        out[purpose] = []
        for r in rows:
            en, pt = r.split('|')
            out[purpose].append((en.split('/'), pt.split('/')))
    return out


table('ember_bastion', {
    'hall': ['The Host keeps/its accounts./All of them.|A Hoste guarda/as suas contas./Todas elas.',
             'Debts are carried,/not paid.|Dívidas se carregam,/não se pagam.',
             'No one leaves/owing. So no/one leaves.|Ninguém sai devendo./Então ninguém/sai.',
             'Steinar does not/forgive. He keeps.|Steinar não perdoa./Ele guarda.',
             'Watch the horizon/for a grey horse.|Vigie o horizonte/atrás de um cavalo/cinzento.'],
    'war': ['Blades are oiled/by those who/owe them.|Lâminas são untadas/por quem as deve.',
            'The forge fire/never goes out.|O fogo da forja/nunca se apaga.',
            'One horn: muster./Two: a debt called.|Um toque: reunir./Dois: dívida cobrada.',
            'Armour is signed/for, then worn.|Armadura se assina,/depois se veste.'],
    'store': ['Ember coal:/count it twice.|Brasa de carvão:/conte duas vezes.',
              'Powder dry,/ledgers drier.|Pólvora seca,/livros mais secos.',
              'Take what you/owe, not what/you want.|Leve o que deve,/não o que quer.'],
    'sleep': ['Bunks by/seniority of debt.|Beliches por/antiguidade de dívida.',
              'Boots on. The/horse may come.|Botas calçadas./O cavalo pode vir.'],
    'feast': ['Supper is salted/with accounts.|A ceia é salgada/com contas.',
              'The empty place/is for the/grey horse.|O lugar vazio/é do cavalo/cinzento.'],
    'study': ['The Host\'s book:/no page is closed.|O livro da Hoste:/nenhuma página fecha.',
              'Every name has a/column. Every/column, a sum.|Todo nome tem coluna./Toda coluna,/uma soma.'],
}, [('host', 'study', 'The Host\'s Ledger', 'Quartermaster Gunnar Ash', [
        ('Mutton, forty pounds, owed by the second company. Coal, six sacks, owed to the first. A grey horse, one, owed by nobody, because nobody will say who gave it. The Host carries every line and closes none.',
         'Carneiro, quarenta libras, devido pela segunda companhia. Carvão, seis sacos, devido à primeira. Um cavalo cinzento, um, devido por ninguém, porque ninguém diz quem o deu. A Hoste carrega cada linha e não fecha nenhuma.')]),
    ('horse', 'war', 'A Sergeant\'s Note', 'Sergeant Tove', [
        ('We keep the last stall empty and the hay fresh. The year before he slept, Steinar told me it is for the horse. I asked what horse and he said the one that will come, and then he looked at the road for a long time, the way you look at a bill.',
         'Mantemos a última baia vazia e o feno fresco. No ano antes de adormecer, Steinar me disse que é para o cavalo. Perguntei que cavalo e ele disse o que virá, e então olhou a estrada por muito tempo, do jeito que se olha uma conta.')])],
    notes=110, wood='spruce', gap=2, seed=11, posts=True)

table('lilin_spire', {
    'hall': ['Callers wait/to be read.|Visitantes esperam/para serem lidos.',
             'The Court is/pleased to see you./Smile.|A Corte está feliz/em vê-lo./Sorria.',
             'Roses are not/admired aloud.|Rosas não se/admiram em voz alta.',
             'Courtesy is a/staircase. Count/the steps.|Cortesia é uma escada./Conte os degraus.'],
    'study': ['Mother Naamah writes/in her sleep.|A Mãe Naamah escreve/dormindo.',
              'The verb is still/missing.|O verbo ainda/está faltando.',
              'Letters to the sun/leave at dawn.|Cartas ao sol/saem ao amanhecer.'],
    'holy': ['Pray to the sun/in writing only.|Reze ao sol/somente por escrito.',
             'Kneel to the thorn,/not the rose.|Ajoelhe ao espinho,/não à rosa.'],
    'sleep': ['Sleep until/summoned.|Durma até/ser chamado.',
              'The curtains are/lined. Open gently.|As cortinas têm forro./Abra devagar.'],
    'store': ['Gifts are received,/not opened.|Presentes são recebidos,/não abertos.'],
}, [('spire', 'study', 'A Letter to the Sun', 'Mother Naamah', [
        ('Dear sun, I have the subject and the object and the tense you use when you forgive. I do not have the verb. A woman walked into your light laughing and called one word back to me. I am told you heard it. I would like it returned.',
         'Querido sol, tenho o sujeito e o objeto e o tempo que você usa quando perdoa. Não tenho o verbo. Uma mulher entrou na sua luz rindo e gritou uma palavra de volta para mim. Dizem que você a ouviu. Gostaria que a devolvesse.')])],
    notes=26, wood='dark_oak', gap=2, seed=5, posts=True)

table('ivory_keep', {
    'hall': ['The Pale keep the/house of the living./Quietly.|Os Pálidos guardam/a casa dos vivos./Em silêncio.',
             'Rent is due in/what comes for them.|O aluguel se paga/com o que vem atrás deles.',
             'Knock twice. We know/who is asleep.|Bata duas vezes./Sabemos quem dorme.',
             'A heel of bread/on the cellar step.|Um pedaço de pão/no degrau do porão.'],
    'study': ['Ledgers of the living:/each name a roof.|Livros dos vivos:/cada nome, um teto.',
              'Read in silence. The/paper is older/than you.|Leia em silêncio./O papel é mais velho/que você.',
              'Strike a name only/when the roof falls.|Risque um nome só/quando o teto cair.'],
    'holy': ['We do not pray./We keep watch.|Não rezamos./Vigiamos.',
             'A candle for each/door we kept shut.|Uma vela por cada/porta que mantivemos fechada.'],
    'war': ['Guard the sleepers,/not the stones.|Guarde os que dormem,/não as pedras.',
            'Ivory is cold./So is the work.|O marfim é frio./O trabalho também.'],
    'store': ['Salt, candles, and/the bread that/is left.|Sal, velas e o/pão que sobrou.'],
    'sleep': ['Sleep, living./We are awake.|Durmam, vivos./Nós estamos acordados.',
              'The windows are/shut. Please keep/them so.|As janelas estão/fechadas. Mantenha/assim.'],
    'crypt': ['The last of the blood/who breathes: leave/bread.|O último do sangue/que respira: deixe pão.'],
}, [('rent', 'study', 'The Rent Roll', 'Steward Ilse Marrow', [
        ('Forty households under the keep, unnamed to the town. The rent is not coin. It is what comes for them: a drunk magistrate in the third winter, two brothers with a hook in the sixth, a priest who counted heads. It is paid the same night, and the roll is not shown.',
         'Quarenta famílias sob a fortaleza, sem nome para a cidade. O aluguel não é moeda. É o que vem atrás delas: um magistrado bêbado no terceiro inverno, dois irmãos com um gancho no sexto, um padre que contava cabeças. Paga-se na mesma noite, e o rol não é mostrado.')])],
    notes=36, wood='birch', gap=3, seed=9)

table('frost_longhouse', {
    'hall': ['Guest-right: three/nights, one knife.|Direito de hóspede:/três noites, uma faca.',
             'Insults are/logged by day.|Insultos são/anotados por dia.',
             'Hrodulf started/three wars. Each/was just.|Hrodulf começou/três guerras. Todas/foram justas.',
             'The cousins come/on Friday.|Os primos chegam/na sexta.',
             'A small stone sits/by the door. Do/not ask.|Uma pedra pequena fica/junto à porta./Não pergunte.'],
    'feast': ['Meat goes to the/eldest, then/the loud.|A carne vai ao mais/velho, depois/ao barulhento.',
              'The horn is passed/to the left.|O chifre passa/para a esquerda.',
              'Mead is for those/who came back.|Hidromel é de quem/voltou.'],
    'sleep': ['Furs by the fire/for the young.|Peles junto ao fogo/para os jovens.',
              'Never step over/a sleeper.|Nunca passe por cima/de quem dorme.'],
    'store': ['Salt the winter./Count the hooks.|Salgue o inverno./Conte os ganchos.',
              'Furs are counted/at first snow.|As peles são contadas/na primeira neve.'],
    'war': ['Spears face the/door.|Lanças voltadas/para a porta.',
            'Axes sleep with/their owners.|Machados dormem/com os donos.'],
    'holy': ['The stones remember/the names.|As pedras lembram/os nomes.',
             'Howl once for/each who fell.|Uive uma vez por/cada um que caiu.'],
}, [('skald', 'feast', 'What the Skald Sings', 'Skald Ingrun', [
        ('She sings the first war as an insult that was paid for, the second as a debt that was not, the third as a morning. She does not sing the cairn. When she reaches the place where it would go, she sets down the harp and pours the horn out on the floor.',
         'Ela canta a primeira guerra como um insulto que foi pago, a segunda como uma dívida que não foi, a terceira como uma manhã. Não canta o monte de pedras. Quando chega ao lugar onde ele entraria, larga a harpa e derrama o chifre no chão.')]),
    ('guest', 'hall', 'Guest-Right', 'Marit the Eldest', [
        ('Three nights under the roof, a knife you may keep, and a seat where you may be seen. On the fourth night you are family or you are leaving. Both are honourable. Neither is discussed at table.',
         'Três noites sob o teto, uma faca que pode guardar e um lugar onde possa ser visto. Na quarta noite você é da família ou está partindo. Ambos são honrados. Nenhum se discute à mesa.')])],
    notes=90, wood='spruce', gap=3, seed=13)

table('winter_lodge', {
    'hall': ['A lodge is a roof/and a rule.|Um albergue é um teto/e uma regra.',
             'Wanderers: sign/the wall.|Andarilhos: assinem/a parede.',
             'Wet boots by/the fire.|Botas molhadas/junto ao fogo.',
             'The door is never/barred. Never/unwatched.|A porta nunca é trancada./Nunca desvigiada.'],
    'sleep': ['Two to a bed./Wolves first.|Dois por cama./Lobos primeiro.'],
    'store': ['Wood in, wood out./Leave it as you/found it.|Lenha entra, lenha sai./Deixe como achou.'],
    'feast': ['One pot, one ladle./Share.|Uma panela, uma concha./Divida.'],
}, [('rule', 'hall', 'The Lodge Rule', 'Keeper Ulla', [
        ('Whoever comes in from the cold is warmed before they are asked. Whoever has been warmed is asked one thing: what are you running from. The lodge keeps the answer and never repeats it.',
         'Quem entra do frio é aquecido antes de ser interrogado. Quem foi aquecido é perguntado uma coisa: do que você foge. O albergue guarda a resposta e nunca a repete.')])],
    notes=14, wood='spruce', gap=3, seed=3, posts=True)

table('winter_moot', {
    'hall': ['Speak once./Listen twice.|Fale uma vez./Escute duas.',
             'The stone passes/left.|A pedra passa/para a esquerda.',
             'Who holds the stone/holds the floor.|Quem segura a pedra/tem a palavra.',
             'Votes are counted/in howls.|Votos são contados/em uivos.'],
    'holy': ['The moon hears/everything.|A lua ouve/tudo.',
             'Nothing is decided/under a cloud.|Nada se decide/sob nuvem.'],
    'war': ['No blades inside/the ring.|Nenhuma lâmina/dentro do círculo.'],
    'feast': ['Break bread after/the vote, not before.|Parta o pão depois/do voto, não antes.'],
}, [('moot', 'hall', 'Rules of the Moot', 'Eldest Marit', [
        ('The moot is held on the dark of the moon, so that nobody can say the light was kind to them. Every pack speaks once, in the order it arrived. What is agreed is carved on the post. What is not agreed is carried home and carved on nothing.',
         'O conselho acontece na lua nova, para que ninguém diga que a luz foi gentil. Cada matilha fala uma vez, na ordem em que chegou. O que se acorda é entalhado no poste. O que não se acorda vai para casa e não é entalhado em nada.')])],
    notes=16, wood='spruce', gap=3, seed=4, posts=True)

table('lantern_hospice', {
    'hall': ['Lanterns stay lit/for the unwell.|As lanternas ficam acesas/para os doentes.',
             'Wash your hands./Then pray.|Lave as mãos./Depois reze.',
             'Visiting: dawn/and dusk.|Visitas: aurora/e crepúsculo.',
             'Quiet. Someone/is mending.|Silêncio. Alguém/está melhorando.'],
    'sleep': ['Cots 1 to 9./Cot 4 is not empty.|Leitos 1 a 9./O leito 4 não está vazio.',
              'Fever cots at/the north wall.|Leitos de febre/na parede norte.',
              'Do not wake/the sleeping.|Não acorde/quem dorme.'],
    'store': ['Linen is counted/each morning.|O linho é contado/toda manhã.',
              'Herbs by name,/never by guess.|Ervas pelo nome,/nunca por palpite.'],
    'holy': ['Pray for the sick./Then wash the floor.|Reze pelos doentes./Depois lave o chão.',
             'A lantern for each/one who recovered.|Uma lanterna por cada/um que se curou.'],
    'study': ['The chart is/the truth. Not/the prayer.|A ficha é a verdade./Não a prece.'],
}, [('chart', 'study', 'The Hospice Chart', 'Sister Maud', [
        ('Cot 4, a boy of nine, the fever broke on the third night. I wrote that down in the margin where the Order does not look. The Order counts the ones we lose. I count the ones who walk out, and I light them a lantern, and there are more lanterns than the Order knows.',
         'Leito 4, um menino de nove anos, a febre cedeu na terceira noite. Anotei isso na margem onde a Ordem não olha. A Ordem conta os que perdemos. Eu conto os que saem andando e acendo uma lanterna para eles, e há mais lanternas do que a Ordem sabe.')])],
    notes=20, wood='birch', gap=2, seed=6, posts=True)

table('vigil_chapel', {
    'holy': ['Vigil from dusk/to dawn.|Vigília do crepúsculo/à aurora.',
             'One candle,/one name.|Uma vela,/um nome.',
             'Do not sit./Watch.|Não sente./Vigie.',
             'Nine candles: one/innocent, eight/we did not read twice.|Nove velas: um/inocente, oito que/não lemos duas vezes.'],
    'hall': ['Knock softly./Someone is/watching.|Bata de leve./Alguém está/vigiando.',
             'Leave your/weapon at the/door. Not your doubt.|Deixe a arma/na porta. Não a/dúvida.'],
}, [('vigil', 'holy', 'The Vigil Book', 'Brother Tobias', [
        ('The vigil has no hours. A knight comes, lights a candle for a name the Order would rather forget, and stands until the candle is short. Nobody speaks. Nobody is asked what the name was. The wax is saved and made again into candles.',
         'A vigília não tem horas. Um cavaleiro chega, acende uma vela por um nome que a Ordem preferiria esquecer e fica até a vela encurtar. Ninguém fala. Ninguém pergunta qual era o nome. A cera é guardada e feita de novo em velas.')])],
    notes=10, wood='spruce', gap=3, seed=2)

table('ashen_warren', {
    'hall': ['The door was never/broken.|A porta nunca/foi arrombada.',
             'Count the pups at/dusk. Count again.|Conte os filhotes ao/anoitecer. Conte de novo.',
             'Dagan is out/hunting. Always.|Dagan está caçando./Sempre.',
             'The pack hunts in/every country.|A matilha caça em/todos os países.'],
    'sleep': ['Dens by litter.|Tocas por ninhada.',
              'Sleep with one/ear awake.|Durma com um/ouvido acordado.',
              'Do not open the/small den.|Não abra a/toca pequena.'],
    'store': ['Bones kept for the/lean months.|Ossos guardados para/os meses magros.',
              'Smoked meat: the/pack first.|Carne defumada:/a matilha primeiro.'],
    'war': ['Teeth, then claws,/then talk.|Dentes, depois garras,/depois conversa.',
            'Ash on the/muzzle: hunting.|Cinza no focinho:/caçando.'],
    'holy': ['The moon owes/us a child.|A lua nos deve/um filho.',
             'Lay a bone on/the stone.|Deixe um osso/sobre a pedra.'],
    'feast': ['Eat fast. Eat/together.|Coma rápido./Coma junto.'],
}, [('dagan', 'hall', 'Dagan\'s Count', 'Dagan the Lean', [
        ('I count them every night, aloud, in the order they were born. The count has not changed in nineteen winters. The door was whole in the morning. I say that and nothing else, because the pack listens, and because I have not decided yet what I know.',
         'Eu os conto toda noite, em voz alta, na ordem em que nasceram. A conta não mudou em dezenove invernos. A porta estava inteira de manhã. Digo isso e nada mais, porque a matilha escuta e porque ainda não decidi o que sei.')])],
    notes=110, wood='dark_oak', gap=2, seed=17, posts='inside')

table('thornhide_grove', {
    'hall': ['Plant where people/were killed.|Plante onde pessoas/foram mortas.',
             'The stream is not/for drinking.|O riacho não é/para beber.',
             'Roots remember who/walked here.|Raízes lembram/quem passou aqui.'],
    'holy': ['The grove keeps the/count of the fallen.|O bosque guarda/a conta dos caídos.',
             'Water new shoots/with names.|Regue os brotos/com nomes.'],
    'sleep': ['Moss beds. Do not/wake the roots.|Camas de musgo. Não/acorde as raízes.'],
    'store': ['Seeds by grave.|Sementes por túmulo.',
              'Bark, sap, thorn:/all labelled.|Casca, seiva, espinho:/tudo rotulado.'],
    'war': ['Thorns point/outward.|Espinhos apontam/para fora.'],
}, [('hesper', 'holy', 'A Planting Book', 'Hesper Rootbound', [
        ('Where a garrison drank from the stream, I put hemlock along the bank, one plant for each man who was told to burn a village. I am not sorry. I write that down so that if I ever am, the book will argue with me.',
         'Onde uma guarnição bebia do riacho, plantei cicuta na margem, uma planta para cada homem a quem mandaram queimar uma aldeia. Não me arrependo. Escrevo isso para que, se um dia me arrepender, o livro discuta comigo.')])],
    notes=75, wood='dark_oak', gap=2, seed=8, posts=True, organic=True)

table('nightblade_hideout', {
    'hall': ['Pass the potatoes.|Passe as batatas.',
             'Knock. Wait./Knock once.|Bata. Espere./Bata uma vez.',
             'No names. Only/jobs.|Sem nomes./Só trabalhos.',
             'Lamb whistles./Leave quietly.|Lamb assobia./Saia em silêncio.'],
    'store': ['Coin counted twice./Sacks not at all.|Moedas contadas duas/vezes. Sacos, nunca.',
              'The potatoes are/in the cellar. All/of them.|As batatas estão/no porão. Todas elas.'],
    'war': ['Daggers on the left./Poisons on the right.|Adagas à esquerda./Venenos à direita.',
            'Contracts are read,/then burned.|Contratos são lidos,/depois queimados.'],
    'sleep': ['Sleep light.|Durma leve.',
              'Cots are not/for guests.|Catres não são/para visitas.'],
    'study': ['The ledger of jobs:/who, when, and whether/better.|O livro de trabalhos:/quem, quando e se/melhor.'],
}, [('lamb', 'study', 'Mister Lamb\'s Rules', 'Mister Lamb', [
        ('Pass the potatoes to the man. Look at him. Decide, honestly, whether the world is better with him in it. If it is not, finish your potatoes first. A job done hungry is a job done angry, and angry is how people are remembered.',
         'Passe as batatas ao homem. Olhe para ele. Decida, com honestidade, se o mundo é melhor com ele nele. Se não for, termine as suas batatas primeiro. Trabalho feito com fome é trabalho feito com raiva, e raiva é como as pessoas são lembradas.'),
        ('I caught myself whistling after the last one. I have stopped whistling. I would like it noted that this is the only rule I have ever added.',
         'Percebi que assobiava depois do último. Parei de assobiar. Gostaria que ficasse registrado que esta é a única regra que já acrescentei.')])],
    notes=40, wood='dark_oak', gap=2, seed=12)

table('bloodmaw_camp', {
    'hall': ['Bloodmaw takes/what it counts.|A Bocasangrenta leva/o que conta.',
             'Strangers wait/at the fire.|Estranhos esperam/na fogueira.'],
    'war': ['Spears are sharpened/at dusk.|Lanças são afiadas/ao anoitecer.',
            'The pack marches/when the horn does.|A matilha marcha/quando o chifre soa.'],
    'store': ['Meat for the/march first.|Carne para a/marcha primeiro.'],
    'sleep': ['Sleep boots-on.|Durma de botas.'],
}, [('maw', 'war', 'A Scout\'s Tally', 'Scout Brenna', [
        ('Three villages seen, two empty, one afraid. The pack says afraid is a kind of empty. I say afraid is a kind of alive and I have not been told to count it.',
         'Três aldeias vistas, duas vazias, uma com medo. A matilha diz que medo é um tipo de vazio. Eu digo que medo é um tipo de vida e não me mandaram contá-lo.')])],
    notes=22, wood='dark_oak', gap=3, seed=14, posts=True)

def more(sid, rows):
    """Extra notices for a table already built (same compact form)."""
    for purpose, items in rows.items():
        T[sid][0].setdefault(purpose, []).extend(items)


more('ember_bastion', {
    'hall': ['Ask the Regent what/Steinar is owed. Once.|Pergunte ao Regente o que/devem a Steinar. Uma vez.',
             'Marked: Paid./Nobody saw it.|Marcado: Pago./Ninguém viu isso.',
             'Paid in full is a/rumour. We carry on.|Quitado é um boato./Seguimos em frente.',
             'Rider at the gate?/Count the horses.|Cavaleiro no portão?/Conte os cavalos.',
             'The Host is not a/mob. We are a/creditor.|A Hoste não é turba./Somos credores.'],
    'war': ['Parade at dawn./Debts at dusk.|Parada ao amanhecer./Dívidas ao anoitecer.',
            'The wall owes us/a good winter.|A muralha nos deve/um bom inverno.',
            'Sharpen it for the/one who did not pay.|Afie-a para quem/não pagou.',
            'Grey hoof-prints?/Tell the Regent.|Pegadas cinzentas?/Avise o Regente.'],
    'store': ['Coal for the forge,/not the hearth.|Carvão para a forja,/não para a lareira.',
              'Barrels are the/Host\'s. So are you.|Os barris são da Hoste./Você também.',
              'Oil: seven jars./Mark each one.|Óleo: sete jarras./Marque cada uma.'],
    'sleep': ['Bed by rank of debt./Not by age.|Cama por dívida./Não por idade.',
              'The sergeant counts/you in. And out.|O sargento conta quem/entra. E quem sai.'],
    'feast': ['Gruel is not charity./It is an advance.|Mingau não é caridade./É um adiantamento.',
              'Never refuse the/Host\'s bread.|Nunca recuse o pão/da Hoste.'],
    'study': ['The long column is/for Steinar alone.|A coluna longa é só/de Steinar.',
              'Rolls: names, sums,/and one grey line.|Rolos: nomes, somas/e uma linha cinza.'],
})
more('frost_longhouse', {
    'hall': ['Hrodulf hears/insults on Mondays.|Hrodulf ouve insultos/às segundas.',
             'Cousins: Friday./Count the beds.|Primos: sexta./Conte as camas.',
             'Honest war, honest/peace. No third thing.|Guerra honesta, paz/honesta. Nada mais.',
             'He wants one wolf/insultable by Monday.|Ele quer um lobo/insultável até segunda.'],
    'feast': ['Skald sings after/the second horn.|O skald canta depois/do segundo chifre.',
              'Do not stare at/the empty seat.|Não encare o lugar/vazio.',
              'Toast the dead/once. Briefly.|Brinde aos mortos/uma vez. Rápido.'],
    'sleep': ['Snoring is a form/of loyalty.|Roncar é uma forma/de lealdade.',
              'The small cot is kept/made.|O catre pequeno é/mantido arrumado.'],
    'store': ['The winter meat is/for the winter.|A carne do inverno é/para o inverno.'],
    'war': ['Cousins bring their/own axes.|Primos trazem os/próprios machados.',
            'Insults are filed/under B for Battle.|Insultos são arquivados/em G de Guerra.'],
    'holy': ['Four months. Say/nothing. Leave a stone.|Quatro meses. Não diga/nada. Deixe uma pedra.'],
})
more('ashen_warren', {
    'hall': ['The den is quiet./That is the lesson.|A toca está quieta./Essa é a lição.',
             'He let it in. We/do not say who.|Ele deixou entrar. Não/dizemos quem.',
             'Dagan listens with/his back to you.|Dagan escuta de/costas para você.',
             'The Lean eat last.|Os Magros comem/por último.'],
    'sleep': ['Pups by the warm/wall. Elders by/the door.|Filhotes na parede/quente. Anciões/na porta.',
              'Dream quietly.|Sonhe baixo.'],
    'store': ['Fat is for winter./Bone is for/always.|Gordura é para o/inverno. Osso, para/sempre.',
              'Take one, leave/one for the lean.|Leve um, deixe um/para os magros.'],
    'war': ['We hunt in every/country.|Caçamos em todos/os países.',
            'Scent, then silence,/then jaw.|Faro, depois silêncio,/depois mandíbula.'],
    'holy': ['A bone laid down is/a promise kept.|Um osso deixado é/uma promessa cumprida.'],
    'feast': ['Share the kill, not/the credit.|Divida a caça,/não o crédito.'],
})
more('nightblade_hideout', {
    'hall': ['Mister Lamb is not/in. He is never in.|O Sr. Lamb não está./Nunca está.',
             'A good knife has a/sad story.|Uma boa faca tem/uma história triste.'],
    'war': ['Sharpen after, not/before. Calm hands.|Afie depois, não antes./Mãos calmas.',
            'No names in the/ledger. Only weights.|Sem nomes no livro./Só pesos.'],
    'store': ['Count coin in the/dark. It is quieter.|Conte moedas no escuro./É mais quieto.'],
    'sleep': ['Boots under the/pillow. Always.|Botas sob o travesseiro./Sempre.'],
    'study': ['Whistling is for/after the last job.|Assobiar é para depois/do último trabalho.'],
})
