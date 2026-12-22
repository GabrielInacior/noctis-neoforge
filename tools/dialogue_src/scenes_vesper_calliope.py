"""House Vesper: the arc of Calliope Rook, Archivist, and her teaching hub."""
from dialogue_lib import S, N, O, T


def t(en, pt):
    return T((en, pt))


SCENES = []
CAST = {'calliope': ('Calliope Rook, Archivist of House Vesper', 'vesper',
                     'Dry, pedantic, deadpan footnotes. She keeps the ledger of breaches of the Masquerade and sells copies of it to the Dawn, because the Prince burned her sister.')}
FLAGS = {
    'calliope_corrected': 'The player corrected a date in Calliope\'s archive, and she has not forgiven or forgotten it.',
    'calliope_girl_spared': 'The player recorded the lamplighter girl as unreliable, so nobody would be sent for her.',
    'calliope_girl_reported': 'The player let the lamplighter girl go into the breach ledger by name.',
    'calliope_sells_names': 'The player knows that Calliope sells copies of the breach ledger to the Dawn Order.',
    'calliope_secret_kept': 'The player did not give Calliope to the Prince.',
    'calliope_edited': 'The player made Calliope sell only the names of vampires who have killed.',
    'calliope_denounced': 'The player gave Calliope to the Prince for selling the breach ledger.',
    'calliope_sister_named': 'The player wrote the name of Calliope\'s sister back into the House register.',
}
RIPPLES = {}
RUMOURS = {
    'calliope_leaks': ('Somebody in House Vesper sells names by the line, and writes a very tidy hand.',
                       'Alguém na Casa Vesper vende nomes por linha, e tem uma letra muito caprichada.'),
    'masq_witness_talks': ('There is a child in Vesper Town who saw teeth where teeth should not be, and she tells it the same way every time.',
                           'Tem uma criança em Vesper Town que viu dentes onde não devia haver dentes, e conta sempre do mesmo jeito.'),
}

SCENES.append(S('calliope_1', 'calliope', {
    'start': N(t("This is the Belfry archive. It contains every breach of the Masquerade since 1611, indexed by parish, method and degree of idiocy. For the record, you are standing on 1740.",
                 "Este é o arquivo do Campanário. Contém toda quebra da Máscara desde 1611, indexada por paróquia, método e grau de imbecilidade. Para constar, você está pisando em 1740."), [
        O(t("What is the highest degree of idiocy?", "Qual é o grau máximo de imbecilidade?"), 'idiocy'),
        O(t("This card is misdated. 1612 had no thirty-first of June.", "Esta ficha está com a data errada. 1612 não teve 31 de junho."), 'date', do=['flag:calliope_corrected']),
        O(t("[House Vesper] I have come to read my own entry.", "[Casa Vesper] Vim ler o meu próprio verbete."), 'entry', if_=['line:vesper'], show=True,
          why=t("[House Vesper] only the sworn have an entry here", "[Casa Vesper] só os juramentados têm verbete aqui")),
        O(t("I will step off 1740 and go.", "Vou descer de 1740 e ir embora."), 'leave'),
    ]),
    'idiocy': N(t("Seven. A gentleman of this house transformed into a bat during his own wedding toast. Footnote: the marriage was upheld, the bride having seen worse from his mother.",
                  "Sete. Um cavalheiro desta casa virou morcego durante o brinde do próprio casamento. Nota de rodapé: o casamento foi mantido, pois a noiva já tinha visto coisa pior da sogra."), [
        O(t("I intend to be a six at most.", "Pretendo ser, no máximo, um seis."), 'welcome', do=['esteem:vesper:+2']),
        O(t("And what happens to the witnesses?", "E o que acontece com as testemunhas?"), 'witness'),
    ]),
    'date': N(t("Silence, of an archival quality. You are correct. I have cited that card in nine monographs, and I will now have to hate you with full references.",
                "Silêncio, de qualidade arquivística. Você tem razão. Citei essa ficha em nove monografias, e agora vou ter de odiar você com todas as referências."), [
        O(t("I look forward to the bibliography.", "Aguardo a bibliografia."), 'welcome', do=['esteem:vesper:+3']),
    ]),
    'entry': N(t("One line so far. Sworn to the House, table manners adequate, not yet a problem. It is the word yet that I am proud of.",
                 "Uma linha, por enquanto. Juramento feito à Casa, modos à mesa adequados, ainda não é um problema. É do ainda que eu me orgulho."), [
        O(t("Keep it short.", "Mantenha curto."), 'welcome'),
    ]),
    'witness': N(t("They receive a line in the left column, and later a line in the right. I recommend against asking what the right column is for until you have eaten.",
                   "Recebem uma linha na coluna da esquerda e, mais tarde, uma linha na da direita. Recomendo não perguntar para que serve a coluna da direita antes de ter comido."), [
        O(t("Noted.", "Anotado."), 'welcome'),
        O(t("I am asking now.", "Estou perguntando agora."), 'right', do=['conscience:-1']),
    ]),
    'right': N(t("Date of death. The column is remarkably well kept up. For the record, I did not design the ledger; I merely improved the handwriting.",
                 "Data da morte. É uma coluna notavelmente em dia. Para constar, não fui eu que inventei o livro; eu só melhorei a letra."), end=True),
    'welcome': N(t("Then come back when you have a question worth footnoting. I teach the young how not to appear in this room, a service for which I am thanked roughly once a century.",
                   "Então volte quando tiver uma pergunta que mereça nota de rodapé. Eu ensino os jovens a não aparecer nesta sala, serviço pelo qual me agradecem mais ou menos uma vez por século."), end=True),
    'leave': N(t("Mind 1741. It was a bad year and it is loose.",
                 "Cuidado com 1741. Foi um ano ruim e está solto."), end=True),
}, tags=['char:calliope', 'faction:vesper', 'arc:1', 'kind:arc', 'trigger:talk']))

SCENES.append(S('calliope_2', 'calliope', {
    'start': N(t("A lamplighter's girl in Vesper Town saw a footman of the Manor drink from a coachman. She is twelve. I require somebody to hear what she saw and tell me how it ought to be written.",
                 "A filha de um acendedor de lampiões em Vesper Town viu um lacaio da Mansão beber de um cocheiro. Tem doze anos. Preciso de alguém que ouça o que ela viu e me diga como isso deve ser escrito."), [
        O(t("Why does the wording matter?", "Por que a redação importa?"), 'wording'),
        O(t("I will go and hear her.", "Vou lá ouvi-la."), 'girl'),
        O(t("[Lilin] I could make her forget the whole street.", "[Lilin] Eu poderia fazê-la esquecer a rua inteira."), 'lilin', if_=['line:lilin'], show=True,
          why=t("[Lilin Coven] that is a craft of the coven", "[Sabá Lilin] isso é ofício do sabá")),
        O(t("I do not interview children for a death list.", "Não entrevisto crianças para uma lista de morte."), 'refuse', do=['conscience:-1', 'esteem:vesper:-3']),
    ]),
    'wording': N(t("If I write witness, competent, someone visits her before Lent. If I write child, imaginative, subject to fevers, nobody does. You would be astonished how many lives are decided by the second adjective.",
                   "Se eu escrevo testemunha, idônea, alguém a visita antes da Quaresma. Se escrevo criança, imaginativa, sujeita a febres, ninguém vai. Você ficaria espantado com quantas vidas se decidem no segundo adjetivo."), [
        O(t("Then I will go and find her feverish.", "Então vou lá e vou achá-la febril."), 'girl'),
    ]),
    'girl': N(t("The girl tells it on a ladder, lighting the Manor lamps one by one. She saw the teeth, the cuff buttons and the colour of the gravel, and she finishes by asking whether it hurt the coachman, because nobody has told her.",
                "A menina conta em cima de uma escada, acendendo os lampiões da Mansão um por um. Viu os dentes, os botões do punho e a cor do cascalho, e termina perguntando se doeu no cocheiro, porque ninguém lhe disse."), [
        O(t("Write her down as feverish.", "Escreva que estava com febre."), 'spared', do=['flag:calliope_girl_spared', 'conscience:-2', 'esteem:vesper:-2'], weight='major'),
        O(t("Write her down as she is. A competent witness.", "Escreva como ela é. Testemunha idônea."), 'reported', do=['flag:calliope_girl_reported', 'conscience:+2', 'esteem:vesper:+5', 'rumour:masq_witness_talks', 'ripple:5d:witness_talks'], weight='major'),
        O(t("Write nothing until the footman is dealt with.", "Não escreva nada até resolverem o lacaio."), 'footman'),
    ]),
    'lilin': N(t("You could, and she would spend her life feeling that she had left a kettle on. I have indexed the outcomes. I still prefer it to the right column, but you should hear her first.",
                 "Poderia, e ela passaria a vida com a sensação de ter deixado uma chaleira no fogo. Tenho os desfechos indexados. Ainda prefiro isso à coluna da direita, mas você deveria ouvi-la antes."), [
        O(t("Then I will hear her.", "Então vou ouvi-la."), 'girl'),
    ]),
    'footman': N(t("A procedurally elegant suggestion. Remove the breach and there is nothing to have witnessed. The footman will object, of course, with his hands.",
                   "Uma sugestão processualmente elegante. Remova a quebra e não há o que ter testemunhado. O lacaio vai se opor, naturalmente, com as mãos."), [
        O(t("Then I will hear his objection.", "Então vou ouvir a objeção dele."), 'end', do=['quest.start:masquerade', 'flag:calliope_girl_spared'], weight='major'),
        O(t("On reflection, she had a fever.", "Pensando bem, ela estava com febre."), 'spared', do=['flag:calliope_girl_spared', 'conscience:-1'], weight='major'),
    ]),
    'spared': N(t("Child, imaginative, subject to fevers. She blots it with great care. For the record, that is the most beautiful false sentence I have written this year.",
                  "Criança, imaginativa, sujeita a febres. Ela passa o mata-borrão com muito cuidado. Para constar, é a frase falsa mais bonita que escrevi este ano."), end=True),
    'reported': N(t("Then it is written. She takes a long time over the girl's surname, longer than the letters require, and does not look up until you have gone.",
                    "Então está escrito. Ela demora no sobrenome da menina, mais do que as letras exigem, e não levanta os olhos até você ter saído."), end=True),
    'refuse': N(t("Then I will send somebody with fewer objections and a worse ear. You should know that is usually how the right column grows.",
                  "Então mandarei alguém com menos objeções e um ouvido pior. Convém você saber que é assim que a coluna da direita costuma crescer."), end=True),
}, tags=['char:calliope', 'faction:vesper', 'arc:2', 'kind:arc', 'trigger:talk', 'needs:flag:seen_calliope_1']))

SCENES.append(S('calliope_3', 'calliope', {
    'start': N(t("Behind 1688 there is a second ledger, identical to the first, addressed to Anselm Draycott, Quartermaster of the Dawn. Calliope is standing behind you. That, she says, is misfiled.",
                 "Atrás de 1688 há um segundo livro, idêntico ao primeiro, endereçado a Anselm Draycott, intendente da Aurora. Calliope está atrás de você. Isso, diz ela, está arquivado no lugar errado."), [
        O(t("You sell them our names.", "Você vende os nossos nomes a eles."), 'sells', do=['flag:calliope_sells_names']),
        O(t("Misfiled by whom?", "Arquivado errado por quem?"), 'sells', do=['flag:calliope_sells_names']),
        O(t("[Esteem 30] Sit down, Calliope. Tell me who it was for.", "[Estima 30] Sente-se, Calliope. Me conte por quem foi."), 'sister', if_=['esteem>=30'], show=True,
          why=t("[Esteem 30] she does not trust you that far", "[Estima 30] ela não confia tanto em você"), do=['flag:calliope_sells_names']),
    ]),
    'sells': N(t("Fifty-three names in four years, at two silver the line. Every one had been careless in front of a mortal. I have been extremely rigorous about whom I murder.",
                 "Cinquenta e três nomes em quatro anos, a duas pratas a linha. Todos foram descuidados diante de um mortal. Tenho sido extremamente rigorosa quanto a quem assassino."), [
        O(t("Why?", "Por quê?"), 'sister'),
        O(t("You wrote a child's fate in an adjective, and this in ink.", "Você decide uma criança num adjetivo, e faz isto a tinta."), 'girl', if_=['flag:calliope_girl_spared']),
    ]),
    'girl': N(t("Yes. I can save them one at a time, with grammar, or I can bury the people who do the drinking. I have never found a way to do both in the same hand.",
                "Sim. Posso salvá-los um de cada vez, com gramática, ou posso enterrar quem bebe. Nunca achei um jeito de fazer as duas coisas com a mesma mão."), [
        O(t("And it began with whom?", "E começou com quem?"), 'sister'),
    ]),
    'sister': N(t("My sister Clio was seen feeding by a baker: a breach of the third degree. The Prince had her staked in the Castle yard at noon and required the Archivist, who was me, to record it. I got the time right to the minute.",
                  "Minha irmã Clio foi vista se alimentando por um padeiro: quebra de terceiro grau. O Príncipe mandou estaqueá-la no pátio do Castelo ao meio-dia e exigiu que a arquivista, que era eu, registrasse. Acertei a hora no minuto."), [
        O(t("And now you want his House written the same way.", "E agora você quer a Casa dele escrita do mesmo jeito."), 'choice'),
    ]),
    'choice': N(t("Line by line, until it is a short book. You now possess a fact which is worth my head. It would be professionally interesting to learn what you mean to do with it.",
                  "Linha por linha, até virar um livro curto. Você agora possui um fato que vale a minha cabeça. Seria de interesse profissional saber o que pretende fazer com ele."), [
        O(t("Nothing. It is misfiled.", "Nada. Está arquivado no lugar errado."), 'kept', do=['flag:calliope_secret_kept', 'conscience:-1'], weight='major'),
        O(t("Keep selling. But only the ones who have killed.", "Continue vendendo. Mas só os que mataram."), 'edited', do=['flag:calliope_secret_kept', 'flag:calliope_edited', 'quest.start:masquerade'], weight='major'),
        O(t("The Prince will have both ledgers.", "O Príncipe vai receber os dois livros."), 'denounced', do=['flag:calliope_denounced', 'conscience:+2', 'esteem:vesper:+10', 'rumour:calliope_leaks'], weight='defining',
          confirm=t("She will be executed as her sister was, and the Dawn will lose its source. This cannot be undone.", "Ela será executada como a irmã, e a Aurora perderá a fonte. Isso não pode ser desfeito.")),
    ]),
    'kept': N(t("She slides the second ledger back behind 1688, squares it with one finger, and says nothing for some time. Then: for the record, I had prepared remarks for every other answer.",
                "Ela desliza o segundo livro de volta para trás de 1688, alinha com um dedo e passa um tempo sem dizer nada. Depois: para constar, eu tinha um discurso pronto para todas as outras respostas."), end=True),
    'edited': N(t("An editorial policy. Revenge with inclusion criteria. I object to it enormously and I will begin tonight, and you will bring me proof of the killing for each entry, because I accept no uncited murderers.",
                  "Uma política editorial. Vingança com critérios de inclusão. Tenho enormes objeções e começo hoje à noite, e você vai me trazer prova da morte para cada verbete, porque não aceito assassino sem fonte."), end=True),
    'denounced': N(t("Then take them in order; he dislikes reading backwards. And tell the clerk who records the hour to check his watch against the Belfry. It runs four minutes slow.",
                     "Então leve na ordem; ele detesta ler de trás para a frente. E diga ao escrevente que for anotar a hora que confira o relógio pelo do Campanário. O dele atrasa quatro minutos."), end=True),
}, tags=['char:calliope', 'faction:vesper', 'arc:3', 'kind:arc', 'trigger:talk', 'needs:flag:seen_calliope_2']))

SCENES.append(S('calliope_4a', 'calliope', {
    'start': N(t("Draycott has asked me for a particular page. He is paying ten times the rate, and the name at the top of it is yours. For the record, I have not yet answered him.",
                 "Draycott me pediu uma página em particular. Paga dez vezes a tarifa, e o nome no alto dela é o seu. Para constar, ainda não respondi."), [
        O(t("Send him a page. Make it boring.", "Mande uma página. Faça ser chata."), 'boring', do=['esteem:vesper:+2']),
        O(t("Sell it. I want to meet whoever comes.", "Venda. Quero conhecer quem vier."), 'bait', do=['quest.start:defence', 'conscience:+1'], weight='major'),
        O(t("[Editorial policy] Have I killed enough to qualify?", "[Política editorial] Já matei o bastante para entrar?"), 'policy', if_=['flag:calliope_edited'], show=True,
          why=t("[Editorial policy] you never gave her one", "[Política editorial] você nunca lhe deu uma")),
    ]),
    'boring': N(t("Residence uncertain, habits sedentary, known to collect stamps. He will spend a month watching a philatelist in Gravemoor. It is possibly my finest work of fiction.",
                  "Residência incerta, hábitos sedentários, coleciona selos. Ele vai passar um mês vigiando um filatelista em Gravemoor. É possivelmente a minha melhor obra de ficção."), [
        O(t("One more line. Write Clio's name back into the register.", "Mais uma linha. Escreva o nome da Clio de volta no registro."), 'clio', do=['flag:calliope_sister_named', 'conscience:-1'], weight='major'),
        O(t("I will take up stamps.", "Vou começar uma coleção."), 'end'),
    ]),
    'bait': N(t("Then stay near a door you like. I will record that you volunteered, so that there can be no confusion afterwards as to whose idea this was.",
                "Então fique perto de uma porta de que você goste. Vou registrar que você se ofereceu, para que depois não reste dúvida de quem foi a ideia."), end=True),
    'policy': N(t("I checked. You are a borderline case with an excellent footnote. I have decided that the footnote prevails.",
                  "Verifiquei. Você é um caso limítrofe com uma nota de rodapé excelente. Decidi que a nota prevalece."), end=True),
    'clio': N(t("She writes it slowly, between two Rooks a century apart. Clio Rook, sister. There is no column for that, she says, and rules one.",
                "Ela escreve devagar, entre dois Rook separados por um século. Clio Rook, irmã. Não existe coluna para isso, ela diz, e traça uma."), end=True),
}, tags=['char:calliope', 'faction:vesper', 'arc:4a', 'kind:arc', 'trigger:talk', 'needs:flag:seen_calliope_3', 'needs:flag:calliope_secret_kept']))

SCENES.append(S('calliope_4b', 'calliope', {
    'start': N(t("Her cell under the Castle has one window, facing east, which someone selected with care. She is correcting the warrant for her own execution. They have spelled sedition with a c.",
                 "A cela dela sob o Castelo tem uma janela, voltada para o leste, que alguém escolheu com cuidado. Ela está revisando o mandado da própria execução. Escreveram sedição com dois s."), [
        O(t("Is there anything you want done?", "Há alguma coisa que você queira que eu faça?"), 'wish'),
        O(t("Fifty-three people, Calliope.", "Cinquenta e três pessoas, Calliope."), 'fiftythree'),
        O(t("I brought you a last drink.", "Trouxe uma última bebida para você."), 'drink', if_=['item:noctis:blood_vial*1'], show=True,
          why=t("[Blood Vial] your hands are empty", "[Frasco de Sangue] você veio de mãos vazias")),
    ]),
    'wish': N(t("The entry for tomorrow. Whoever succeeds me will write traitor, which is accurate and incomplete. Go to the Belfry and add the second line: sister of Clio.",
                "O verbete de amanhã. Quem me suceder vai escrever traidora, que é exato e incompleto. Vá ao Campanário e acrescente a segunda linha: irmã de Clio."), [
        O(t("It will be there.", "Vai estar lá."), 'end', do=['flag:calliope_sister_named', 'conscience:-2', 'quest.start:funeral'], weight='major'),
        O(t("Traitor is enough.", "Traidora basta."), 'enough', do=['conscience:+2', 'esteem:vesper:+3'], weight='major'),
    ]),
    'fiftythree': N(t("Fifty-three. The Prince's figure is larger, and nobody has ever brought him a last visitor. I do not say it excuses me. I say it ought to be cited.",
                      "Cinquenta e três. O número do Príncipe é maior, e ninguém nunca lhe levou uma última visita. Não digo que me absolve. Digo que devia ser citado."), [
        O(t("What do you want done?", "O que você quer que eu faça?"), 'wish'),
    ]),
    'drink': N(t("She reads the label before she drinks, out of habit, and then reads it again. Someone with a name, she says. How unusual, to be kept company.",
                 "Ela lê o rótulo antes de beber, por hábito, e depois lê de novo. Alguém com nome, diz. Que raro, ter companhia."), [
        O(t("And your last instructions?", "E as suas últimas instruções?"), 'wish', do=['take:noctis:blood_vial*1', 'conscience:-1']),
    ]),
    'enough': N(t("Then it will be a very short entry. She goes back to the warrant and, after a moment, fixes sedition for them.",
                  "Então vai ser um verbete bem curto. Ela volta ao mandado e, depois de um instante, corrige a sedição para eles."), end=True),
}, tags=['char:calliope', 'faction:vesper', 'arc:4b', 'kind:arc', 'trigger:talk', 'needs:flag:seen_calliope_3', 'needs:flag:calliope_denounced']))

SCENES.append(S('calliope_teach', 'calliope', {
    'start': N(t("A question. I am required to be delighted. Choose a subject, and do try to choose one that can be indexed.",
                 "Uma pergunta. Sou obrigada a ficar encantada. Escolha um assunto, e procure escolher um que dê para indexar."), [
        O(t("Bloodlines and oaths.", "Linhagens e juramentos."), 'bloodlines'),
        O(t("The Blood Web.", "A Teia de Sangue."), 'web'),
        O(t("Arts, and how one uses them.", "Artes, e como se usam."), 'arts'),
        O(t("Something else.", "Outra coisa."), 'more'),
    ]),
    'more': N(t("The category other. It is where civilisations put their disasters.",
                "A categoria outros. É onde as civilizações guardam os seus desastres."), [
        O(t("The Masquerade.", "A Máscara."), 'masq'),
        O(t("Teach me what the House keeps off the syllabus.", "Ensine o que a Casa deixa fora do programa."), 'private', if_=['line:vesper', 'esteem>=25'], show=True,
          why=t("[House Vesper, Esteem 25] sworn, and trusted", "[Casa Vesper, Estima 25] com juramento, e com confiança"), do=['teach:masquerade'], weight='major'),
        O(t("Back to the other subjects.", "Voltar aos outros assuntos."), 'start'),
        O(t("That will be all.", "É só isso."), 'bye'),
    ]),
    'bloodlines': N(t("There are thirteen: four vampiric, five among the wolves and four among the hunters. A pact decides your resource and your first form. A bloodline is sworn on top of it, and decides your passive gifts, your arts, your armour set and your signature weapon.",
                      "São treze: quatro vampíricas, cinco entre os lobos e quatro entre os caçadores. O pacto decide o seu recurso e a sua primeira forma. A linhagem é jurada por cima dele, e decide os seus dons passivos, as suas artes, o seu conjunto de armadura e a sua arma própria."), [
        O(t("And how does one swear?", "E como se jura?"), 'oaths'),
        O(t("Another subject.", "Outro assunto."), 'start'),
    ]),
    'oaths': N(t("At its altar in the Hall of Oaths, which the Atlas or /noctis hall will open, or at once by using a crafted Oath book. One oath only. The Elixir of Oblivion will break it, and will take your pact and your Blood Level with it. Footnote: people do not read this footnote.",
                 "No altar dela no Salão dos Juramentos, que o Atlas ou /noctis hall abrem, ou na hora, usando um livro de Juramento fabricado. Um juramento só. O Elixir do Esquecimento o quebra, e leva junto o seu pacto e o seu Nível de Sangue. Nota de rodapé: ninguém lê esta nota de rodapé."), [
        O(t("Another subject.", "Outro assunto."), 'start'),
        O(t("Enough for tonight.", "Basta por hoje."), 'bye'),
    ]),
    'web': N(t("Press J, once sworn. Every Blood Level gives you two points, and every fifth level one more. A point buys one node, the node must touch something you already own, and some nodes will wait for a higher Blood Level regardless of your feelings.",
               "Tecle J, depois de jurar. Cada Nível de Sangue lhe dá dois pontos, e a cada cinco níveis vem mais um. Um ponto compra um nó, o nó precisa encostar em algo que você já tem, e alguns nós vão esperar um Nível de Sangue maior, a despeito dos seus sentimentos."), [
        O(t("What is out there on the Web?", "O que existe lá na Teia?"), 'spokes'),
        O(t("Another subject.", "Outro assunto."), 'start'),
    ]),
    'spokes': N(t("In the middle, the core of your pact: talents and innate powers. Around it, six spokes: Vitality, Might, Precision, Arcana, Guard and Shadow, each ending in a keystone that changes how you fight. A respec clears the build and keeps your Blood Level, a mercy history rarely offers.",
                  "No meio, o núcleo do seu pacto: talentos e poderes inatos. Em volta, seis raios: Vitalidade, Força, Precisão, Arcano, Guarda e Sombra, cada um terminando numa pedra angular que muda o seu jeito de lutar. A redistribuição apaga a build e mantém o seu Nível de Sangue, clemência que a história raramente concede."), [
        O(t("Another subject.", "Outro assunto."), 'start'),
        O(t("Enough for tonight.", "Basta por hoje."), 'bye'),
    ]),
    'arts': N(t("An art is learned by taking its node in the Blood Web. Your pact offers twelve and your bloodline twelve more. Each has an energy cost, a cooldown and a Blood Level, and using it builds mastery in that art, much as repetition builds a bore.",
                "Uma arte se aprende pegando o nó dela na Teia de Sangue. O seu pacto oferece doze e a sua linhagem, outras doze. Cada uma tem custo de energia, recarga e Nível de Sangue, e usá-la acumula maestria naquela arte, assim como a repetição acumula um chato."), [
        O(t("I have learned one. Now what?", "Aprendi uma. E agora?"), 'equip'),
        O(t("Another subject.", "Outro assunto."), 'start'),
    ]),
    'equip': N(t("Open the Arts tab of the Pact Menu (K) and put it in one of the five wheel slots; forms take the sixth. R casts the selected art, Z opens the wheel, V takes your form. Bloodline arts also accept a modifier, which you may change as often as your character permits.",
                 "Abra a aba Artes do Menu do Pacto (K) e ponha a arte num dos cinco espaços da roda; as formas ficam no sexto. R lança a arte selecionada, Z abre a roda, V assume a sua forma. As artes de linhagem aceitam ainda um modificador, que você pode trocar com a frequência que o seu caráter permitir."), [
        O(t("Another subject.", "Outro assunto."), 'start'),
        O(t("Enough for tonight.", "Basta por hoje."), 'bye'),
    ]),
    'masq': N(t("The living must not know. Feed or change shape before a waking villager and your Exposure rises, and the settlement remembers. It fades by one point a minute, which is slower than gossip.",
                "Os vivos não podem saber. Alimente-se ou mude de forma diante de um aldeão acordado e a sua Exposição sobe, e o povoado se lembra. Ela cai um ponto por minuto, o que é mais lento que fofoca."), [
        O(t("How high can it safely go?", "Até onde ela pode subir sem perigo?"), 'exposure'),
        O(t("Another subject.", "Outro assunto."), 'start'),
    ]),
    'exposure': N(t("At thirty, villagers sour. At sixty, the Dawn hunts you every night; at ninety an Inquisitor leads them, and killing that person takes forty off. So feed on sleepers, rest in your coffin, or perform the Rite of Purity with two emeralds and a bloodrose petal, which removes fifty.",
                   "Em trinta, os aldeões azedam. Em sessenta, a Aurora caça você toda noite; em noventa, um Inquisidor vem à frente, e matá-lo tira quarenta. Portanto, alimente-se de quem dorme, descanse no seu caixão, ou faça o Rito da Pureza com duas esmeraldas e uma pétala de rosa-sangue, que tira cinquenta."), [
        O(t("Set me some practical work.", "Me passe um trabalho prático."), 'end', do=['quest.start:masquerade', 'esteem:vesper:+2'], weight='major'),
        O(t("Another subject.", "Outro assunto."), 'start'),
        O(t("Enough for tonight.", "Basta por hoje."), 'bye'),
    ]),
    'private': N(t("How to be looked at directly and filed as furniture. It is not on the syllabus because the last three students used it to avoid me. Do not be the fourth.",
                   "Como fazer alguém olhar direto para você e anotar: mobília. Não está no programa porque os três últimos alunos usaram isso para me evitar. Não seja o quarto."), [
        O(t("I would not dream of it.", "Nem me passaria pela cabeça."), 'bye'),
        O(t("Another subject.", "Outro assunto."), 'start'),
    ]),
    'bye': N(t("Class dismissed. For the record, you asked fewer stupid questions than the median. I have written that down, and I will deny it.",
               "Aula encerrada. Para constar, você fez menos perguntas idiotas que a mediana. Anotei, e vou negar."), end=True),
}, tags=['char:calliope', 'faction:vesper', 'kind:teacher', 'lore', 'trigger:talk']))
