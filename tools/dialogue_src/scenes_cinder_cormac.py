"""Cinder Pact: the arc of Cormac Embers, Archivist."""
from dialogue_lib import S, N, O, T


def t(en, pt):
    return T((en, pt))


SCENES = []
CAST = {'cormac': ('Cormac Embers, Archivist', 'cinder', 'Burns the names of the dead into ashbooks so they are kept, and recites a name whenever death is spoken of. His oldest book lists those King Sareth had burned alive.')}
FLAGS = {
    'cormac_name_given': 'The player gave Cormac the name of someone of their own to keep in an ashbook.',
    'cormac_ashbook_known': 'The player knows that Cormac\'s ashbook holds the true names of those King Sareth ordered burned alive.',
    'cormac_book_copied': 'The player made a second copy of the ashbook and carries it.',
    'cormac_read_aloud': 'The player stood with Cormac while he read the burned aloud to the Cinder.',
    'cormac_book_closed': 'The player persuaded or forced Cormac to keep the ashbook shut.',
    'cormac_name_added': 'At the end, the player asked that their own name be kept in the ashbook.',
}
RIPPLES = {}
RUMOURS = {'ashbook': ("They say the Archivist of the Cinder has a book that will not stay shut, and that it has more names in it than the Cinder has graves.", "Dizem que o Arquivista das Cinzas tem um livro que não fica fechado, e que há nele mais nomes do que as Cinzas têm túmulos.")}

SCENES.append(S('cormac_1', 'cormac', {
    'start': N(t("Ishel Warren, cooper. Forgive me, you said good evening and somebody died in it. Is there anyone of yours who is dead and not yet written down?",
                 "Ishel Warren, tanoeiro. Perdoe, você disse boa noite e alguém morreu nela. Há alguém seu que esteja morto e ainda não esteja escrito?"), [
        O(t("There is. I will tell you the name.", "Há. Vou lhe dizer o nome."), 'give', do=['flag:cormac_name_given', 'conscience:-1', 'esteem:cinder:+3']),
        O(t("There are more that I made dead.", "Há mais os que eu matei."), 'made', do=['conscience:+1']),
        O(t("[Lantern] I brought a light for your shelves.", "[Lanterna] Trouxe uma luz para as suas estantes."), 'light', if_=['item:minecraft:lantern*1'], show=True,
          why=t("[Lantern] you have none with you", "[Lanterna] você não traz nenhuma"), do=['take:minecraft:lantern*1', 'esteem:cinder:+4']),
        O(t("No. Good evening.", "Não. Boa noite."), 'no'),
    ]),
    'give': N(t("Again, more slowly, with the part they were called at home. There. Now if you forget them, they are not lost, and you are permitted to forget a little.",
                "De novo, mais devagar, com o jeito que chamavam em casa. Pronto. Agora, se você esquecer, a pessoa não se perde, e você tem licença de esquecer um pouco."), end=True),
    'made': N(t("Those too, if you have the names. No? Then describe a shoe, a laugh, the colour of a coat; I have entered men under worse.",
                "Esses também, se souber os nomes. Não? Então descreva um sapato, uma risada, a cor de um casaco; já dei entrada a gente com menos."), [
        O(t("Describe the last one.", "Descrever o último."), 'give', do=['flag:cormac_name_given', 'conscience:-2']),
        O(t("I did not look at them.", "Eu não olhei para eles."), 'no', do=['conscience:+2']),
    ]),
    'light': N(t("A light that does not eat anything. You cannot know what a relief that is in this house. You may read any shelf but the lowest.",
                 "Uma luz que não come nada. Você não imagina o alívio que é isso nesta casa. Pode ler qualquer estante menos a de baixo."), [
        O(t("What is on the lowest?", "O que há na de baixo?"), 'lowest'),
        O(t("Then I will read the others.", "Então vou ler as outras."), 'end', do=['esteem:cinder:+1']),
    ]),
    'lowest': N(t("My handwriting, when I was young and it was very good. I have spent thirty years wishing that I had been worse at penmanship.",
                  "A minha letra, de quando eu era moço e ela era muito boa. Passei trinta anos desejando ter tido uma caligrafia pior."), end=True),
    'no': N(t("Then good evening, and may you be a long time becoming my work.",
              "Então boa noite, e que você demore muito a virar trabalho meu."), end=True),
}, tags=['char:cormac', 'faction:cinder', 'arc:1', 'kind:arc', 'needs:level>=55']))

SCENES.append(S('cormac_2', 'cormac', {
    'start': N(t("The lowest shelf holds one book, chained, and warm to the touch. Cormac has fallen asleep over his desk with ash on his cheek.",
                 "Na estante de baixo há um único livro, acorrentado, morno ao toque. Cormac dormiu sobre a mesa, com cinza no rosto."), [
        O(t("Open it.", "Abri-lo."), 'open', do=['conscience:+1']),
        O(t("Wake him and ask.", "Acordá-lo e perguntar."), 'ask', do=['conscience:-1']),
        O(t("[Veil Charm] Lay the charm on the chain and read through the cover.", "[Amuleto do Véu] Pôr o amuleto na corrente e ler através da capa."), 'charm', if_=['item:noctis:veil_charm*1'], show=True,
          why=t("[Veil Charm] you do not carry one", "[Amuleto do Véu] você não carrega um")),
    ], speaker='narrator'),
    'open': N(t("Every page is a street. Under each street are names, and beside each name the same two words in his writing: burned living. At the foot of every page is the signature of the king.",
                "Cada página é uma rua. Debaixo de cada rua há nomes, e ao lado de cada nome as mesmas duas palavras, na letra dele: queimado vivo. Ao pé de toda página está a assinatura do rei."), [
        O(t("Turn around. He is awake.", "Virar-se. Ele está acordado."), 'know', do=['flag:cormac_ashbook_known']),
    ], speaker='narrator'),
    'charm': N(t("The names come up through the leather like heat. Children have been entered by height, where nobody knew what they were called. Behind you, without lifting his head, Cormac says: so now there are two of us.",
                 "Os nomes sobem pelo couro feito calor. Há crianças registradas pela altura, onde ninguém sabia como se chamavam. Atrás de você, sem levantar a cabeça, Cormac diz: agora somos dois."), [
        O(t("Tell me.", "Conte."), 'know', do=['flag:cormac_ashbook_known', 'esteem:cinder:+2']),
    ], speaker='narrator'),
    'ask': N(t("Coll and Aine Garvey, Weir Street. You asked and somebody died in the asking. It is the people Sareth had burned alive, all of them, with their true names, because he had the other records burned after.",
               "Coll e Aine Garvey, Rua do Açude. Você perguntou e alguém morreu na pergunta. É a gente que Sareth mandou queimar viva, toda ela, com os nomes verdadeiros, porque depois ele mandou queimar os outros registros."), [
        O(t("How many?", "Quantos?"), 'know', do=['flag:cormac_ashbook_known']),
    ]),
    'know': N(t("Six thousand and twelve. I was his clerk; I wrote the orders, and then I went round at night and wrote down whom the orders had been. I do not know whether that is one crime or a crime and a half.",
                "Seis mil e doze. Eu era o escrivão dele; escrevia as ordens, e depois dava a volta de noite e escrevia quem as ordens tinham sido. Não sei se isso é um crime ou um crime e meio."), [
        O(t("It should exist twice. I will copy it.", "Isso precisa existir duas vezes. Eu copio."), 'copy', if_=['item:minecraft:book*3'], show=True,
          why=t("[Books] you need three blank volumes", "[Livros] são precisos três volumes"), do=['take:minecraft:book*3', 'flag:cormac_book_copied', 'conscience:-2', 'rumour:ashbook'], weight='major'),
        O(t("It was both. Keep writing.", "Foram as duas coisas. Continue escrevendo."), 'write', do=['esteem:cinder:+3']),
        O(t("The king would pay well to know this book is here.", "O rei pagaria bem para saber que esse livro está aqui."), 'threat', do=['give:noctis:cinder_opal*6', 'conscience:+3', 'grudge:+5'], weight='major'),
    ]),
    'copy': N(t("It takes nine nights. He reads and you write, and on the fifth night you notice that you have begun saying them aloud as you go.",
                "Leva nove noites. Ele lê e você escreve, e na quinta noite você percebe que começou a dizê-los em voz alta enquanto escreve."), end=True, speaker='narrator'),
    'write': N(t("Thank you. Most people who find out want me to feel better, and it is so tiring.",
                 "Obrigado. Quase todo mundo que descobre quer que eu me sinta melhor, e isso cansa tanto."), end=True),
    'threat': N(t("He unhooks the purse himself and counts it out. He does not argue. When he reaches the last opal he says a name, and it takes you a moment to understand that it is yours.",
                  "Ele mesmo solta a bolsa e conta o dinheiro. Não discute. Ao chegar à última opala, diz um nome, e você leva um instante para entender que é o seu."), end=True, speaker='narrator'),
}, tags=['char:cormac', 'faction:cinder', 'arc:2', 'kind:arc', 'needs:flag:seen_cormac_1']))

SCENES.append(S('cormac_3', 'cormac', {
    'start': N(t("I have been thinking that a name which is only kept is only half kept. I would like to read them aloud, in the square of the Forge City, from the first to the last. It will take four days.",
                 "Ando pensando que um nome só guardado está guardado pela metade. Queria lê-los em voz alta, na praça da Cidade da Forja, do primeiro ao último. Vai levar quatro dias."), [
        O(t("Sareth is ash. There is nobody left to stop you.", "Sareth é cinza. Não sobrou quem impeça."), 'free', if_=['flag:kethra_sareth_burnt'], show=True,
          why=t("[The king] Sareth still sits his throne", "[O rei] Sareth continua no trono")),
        O(t("Then I will stand beside you for four days.", "Então fico do seu lado por quatro dias."), 'stand', do=['conscience:-2']),
        O(t("They will kill you by the second page.", "Matam você antes da segunda página."), 'kill'),
    ]),
    'free': N(t("Sareth Unburnt, king. I find he goes in with the others. Is that obscene? I have argued with myself all week, and in the end he also burned, and he also had a name.",
                "Sareth Incombusto, rei. Descubro que ele entra junto com os outros. É obsceno? Discuti comigo a semana inteira, e no fim das contas ele também ardeu, e também tinha nome."), [
        O(t("Put him last.", "Ponha ele por último."), 'read', do=['flag:cormac_read_aloud', 'rumour:ashbook', 'esteem:cinder:+6', 'conscience:-2'], weight='major'),
        O(t("Not on the same page as them. Leave him out.", "Na mesma página que eles, não. Deixe ele de fora."), 'read', do=['flag:cormac_read_aloud', 'rumour:ashbook', 'esteem:cinder:+3', 'conscience:+1'], weight='major'),
    ]),
    'kill': N(t("Very possibly. Bran Teague, bellman, who also said a true thing in a square. I am seventy-one and I write things down for a living; what were you hoping I would die of?",
                "É bem possível. Bran Teague, pregoeiro, que também disse uma coisa verdadeira numa praça. Tenho setenta e um anos e vivo de anotar coisas; de que você esperava que eu morresse?"), [
        O(t("Then we do it, and I will be the wall behind you.", "Então vamos, e eu serei o muro às suas costas."), 'stand', do=['conscience:-1']),
        O(t("Of nothing, yet. Keep it shut.", "De nada, por enquanto. Mantenha fechado."), 'shut', do=['flag:cormac_book_closed', 'esteem:cinder:+2'], weight='major'),
    ]),
    'stand': N(t("On the first morning they throw cinders. On the second a woman shouts back a name before he reaches it, and on the third the square is reading ahead of him. Do you stay for the fourth?",
                 "Na primeira manhã atiram borralho. Na segunda, uma mulher grita um nome de volta antes que ele chegue nele, e na terceira a praça está lendo na frente dele. Você fica para a quarta?"), [
        O(t("To the last name.", "Até o último nome."), 'read', do=['flag:cormac_read_aloud', 'rumour:ashbook', 'esteem:cinder:+5', 'conscience:-2'], weight='major'),
        O(t("End it now, before the guards find their nerve.", "Acabar agora, antes que os guardas criem coragem."), 'shut', do=['flag:cormac_book_closed', 'conscience:+1']),
    ], speaker='narrator'),
    'read': N(t("When he closes the book he has no voice left at all. The square waits. Then somebody at the back says, loudly and on his behalf, the name that comes next: Cormac.",
                "Quando fecha o livro, ele não tem mais voz nenhuma. A praça espera. Então alguém lá atrás diz, alto e por ele, o nome que vem depois: Cormac."), end=True, speaker='narrator'),
    'shut': N(t("Then not this year. He buckles the chain himself. They have been patient, he says; it is the one talent of the dead.",
                "Então não este ano. Ele mesmo afivela a corrente. Eles têm sido pacientes, diz; é o único talento dos mortos."), end=True, speaker='narrator'),
}, tags=['char:cormac', 'faction:cinder', 'arc:3', 'kind:arc', 'needs:flag:seen_cormac_2', 'needs:flag:cormac_ashbook_known']))

SCENES.append(S('cormac_4a', 'cormac', {
    'start': N(t("They come every day now, to add one. A grandfather, a midwife, a boy known only as Sparrow. I have had to take an apprentice and then another, and I have not slept so well in thirty years.",
                 "Agora vêm todo dia, acrescentar um. Um avô, uma parteira, um menino conhecido só por Pardal. Tive de arranjar um aprendiz e depois outro, e faz trinta anos que não durmo tão bem."), [
        O(t("Is there room for one more?", "Cabe mais um?"), 'mine'),
        O(t("Paper for your apprentices.", "Papel para os seus aprendizes."), 'paper', if_=['item:minecraft:paper*32'], show=True,
          why=t("[Paper] you need thirty-two sheets", "[Papel] são precisas trinta e duas folhas"), do=['take:minecraft:paper*32', 'esteem:cinder:+5', 'give:noctis:cinder_charm*1']),
        O(t("Sleep well, then.", "Então durma bem."), 'sleep'),
    ]),
    'mine': N(t("He looks at you over his spectacles for long enough to be impolite. Whose?",
                "Ele olha para você por cima dos óculos por tempo suficiente para ser falta de educação. De quem?"), [
        O(t("Mine. In advance.", "O meu. Adiantado."), 'advance', do=['flag:cormac_name_added'], weight='major'),
        O(t("The last person I did not spare.", "O da última pessoa que eu não poupei."), 'spare', do=['conscience:-3']),
    ], speaker='narrator'),
    'advance': N(t("I will leave the second date open. Do make it difficult for me to fill in.",
                   "Deixo a segunda data em aberto. Faça o favor de me dificultar o preenchimento."), end=True),
    'spare': N(t("Then that is the heaviest kind of entry, and it takes the longest to dry. Sit with it until it has.",
                 "Então esse é o registro mais pesado, e o que mais demora a secar. Fique com ele até secar."), end=True),
    'paper': N(t("Blank paper. It is the most frightening gift a man can give an archivist. Take this charm; something should be given back that will not burn.",
                 "Papel em branco. É o presente mais assustador que se pode dar a um arquivista. Leve este amuleto; alguma coisa tem de ser devolvida que não queime."), end=True),
    'sleep': N(t("Maud Tierney, nurse, who used to say that to me. Thank you, I had not thought of her in years.",
                 "Maud Tierney, ama, que me dizia isso. Obrigado, fazia anos que eu não pensava nela."), end=True),
}, tags=['char:cormac', 'faction:cinder', 'arc:4a', 'kind:arc', 'needs:flag:seen_cormac_3', 'needs:flag:cormac_read_aloud']))

SCENES.append(S('cormac_4b', 'cormac', {
    'start': N(t("The book has started to smoke at night. Six thousand people in one binding, and they have noticed that they were not read. I put it out each morning, and each morning it is a little further along.",
                 "O livro deu para fumegar de noite. Seis mil pessoas numa encadernação só, e elas repararam que não foram lidas. Apago toda manhã, e toda manhã ele está um pouco mais adiantado."), [
        O(t("Then read to them. Here. Only the two of us.", "Então leia para eles. Aqui. Só nós dois."), 'quiet'),
        O(t("[Copy] Let it burn. I carry the second copy.", "[Cópia] Deixe queimar. Eu trago a segunda."), 'copy', if_=['flag:cormac_book_copied'], show=True,
          why=t("[Copy] there is only the one book in the world", "[Cópia] só existe esse livro no mundo"), do=['esteem:cinder:+4']),
        O(t("Let it burn. Be free of it.", "Deixe queimar. Livre-se disso."), 'burn', do=['conscience:+3'], weight='major'),
    ]),
    'quiet': N(t("He reads in a whisper, four hundred a night, and you hold the candle. Somewhere in the second week the smoke stops. There are pages he asks you to read, because he cannot.",
                 "Ele lê num sussurro, quatrocentos por noite, e você segura a vela. Em algum ponto da segunda semana a fumaça para. Há páginas que ele pede que você leia, porque ele não consegue."), [
        O(t("Read them.", "Lê-las."), 'done', do=['flag:cormac_read_aloud', 'conscience:-2', 'esteem:cinder:+4'], weight='major'),
        O(t("They are his to finish.", "Cabe a ele terminar."), 'end', do=['esteem:cinder:+1']),
    ], speaker='narrator'),
    'copy': N(t("Then I may be an old man with an ordinary fire. He sits and watches it take the binding, saying them along with it, and he is never once behind.",
                "Então posso ser um velho com uma lareira comum. Ele se senta e olha o fogo pegar a encadernação, dizendo os nomes junto, e não se atrasa nenhuma vez."), end=True),
    'burn': N(t("It takes eleven minutes. Afterwards he asks you your name, politely, and then asks again, and you understand that whatever he used to hold names with has gone in with the book.",
                "Leva onze minutos. Depois ele pergunta o seu nome, com educação, e pergunta outra vez, e você entende que aquilo com que ele segurava os nomes foi junto com o livro."), end=True, speaker='narrator'),
    'done': N(t("Child, about this tall, red shoes, Weir Street. You read it, and he says: yes. Yes, that was her name.",
                "Criança, mais ou menos desta altura, sapatos vermelhos, Rua do Açude. Você lê, e ele diz: sim. Sim, era esse o nome dela."), end=True, speaker='narrator'),
}, tags=['char:cormac', 'faction:cinder', 'arc:4b', 'kind:arc', 'needs:flag:seen_cormac_3', 'needs:flag:cormac_book_closed']))
