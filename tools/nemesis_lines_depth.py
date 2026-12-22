"""Lines of the depth round (docs/NEMESIS.md, "Depth round"): the duellist's honour, a coward's return, a bounty hunter, vengeance, a spared
enemy that turns, a ghost at its grave. {bloc: {category: [(English, Portuguese)]}}. Placeholders as in nemesis_lines.py; %5$s is the dead one
in a vengeance line. Portuguese never puts a gendered adjective on the speaker (the speaker may be a woman or a man)."""
LINES = {
    'house': {
        'again.TOOK_FROM_YOU': [
            ("I took something from your pack, %1$s. A keepsake. You will forgive me, or you will come for it.", "Tirei algo da sua mochila, %1$s. Uma lembrança. Você me perdoa, ou vem buscar."),
            ("Do you miss it yet? %2$s I relieved you of something. I have been wearing it ever since.", "Já sente falta? %2$s aliviei você de algo. Desde então uso isso."),
            ("A gentleman never takes without leaving a note. Consider this the note.", "Quem tem educação não leva sem deixar um bilhete. Considere isto o bilhete."),
            ("You do carry such interesting things, %1$s. I could not help myself.", "Você carrega coisas tão interessantes, %1$s. Não resisti."),
        ],
        'again.TOOK_FROM_YOU+w': [
            ("I have kept %3$s, %1$s. It is in a good place, and so, for the moment, are you.", "Guardei %3$s, %1$s. Está em um bom lugar, e você também, por ora."),
            ("%3$s was mine the moment I lifted it. You may earn it back.", "%3$s foi meu no instante em que o ergui. Você pode merecê-lo de volta."),
        ],
        'honour': [
            ("You are bleeding on my floor, %1$s. Mend yourself. I shall wait; waiting is one of the few things I do well.", "Você está sangrando no meu piso, %1$s. Cure-se. Esperarei; esperar é uma das poucas coisas que faço bem."),
            ("Not like this. Not when you can barely stand. Recover, and then we shall be properly introduced.", "Assim não. Não quando mal se sustenta de pé. Recupere-se, e então seremos devidamente apresentados."),
            ("Good manners do not finish the unready. Take your breath.", "Boas maneiras não acabam com quem não está pronto. Tome fôlego."),
            ("I will give you this one moment, %1$s. It is the only gift of mine you will ever want.", "Darei a você este momento, %1$s. É o único presente meu que você algum dia vai querer."),
        ],
        'return': [
            ("You thought me gone. I merely went to fetch the guests.", "Você achou que eu tinha ido embora. Apenas fui buscar os convidados."),
            ("I did say I would return, %1$s. I did not say I would return alone.", "Eu disse que voltaria, %1$s. Não disse que voltaria só."),
            ("I have healed, I have rested, and I have brought company. Shall we begin again?", "Já me recuperei, descansei e trouxe companhia. Recomeçamos?"),
            ("For every wound you gave me, I have invited a friend to repay it.", "Para cada ferida que você me deu, convidei um amigo para retribuir."),
        ],
        'bounty': [
            ("There is a price on you, %1$s, and I do like to be paid.", "Há um preço por você, %1$s, e eu gosto de receber o que me devem."),
            ("Forgive the intrusion. Business. Nothing personal until it becomes so.", "Perdoe a intrusão. Negócios. Nada pessoal, até virar pessoal."),
            ("Somebody paid handsomely for your name. I am merely the delivery.", "Alguém pagou bem pelo seu nome. Sou apenas a entrega."),
            ("Your reputation is worth a good deal on the market, %1$s.", "Sua reputação vale bastante no mercado, %1$s."),
            ("I was told you carry something I should like to carry myself.", "Disseram que você carrega algo que eu gostaria de carregar."),
        ],
        'vengeance': [
            ("%5$s was of my house, and you ended that life. The house sends me.", "%5$s era da minha casa, e você acabou com essa vida. A casa me envia."),
            ("You took %5$s from me, %1$s. I have come to take the difference.", "Você me tirou %5$s, %1$s. Vim tirar a diferença."),
            ("Grief is a patient hunter. It found you.", "O luto é um caçador paciente. Ele achou você."),
            ("I swore on the name of %5$s. Do not make me break it.", "Jurei pelo nome de %5$s. Não me faça quebrar o juramento."),
            ("There is a chair empty at our table because of you. I intend to fill it with something of yours.", "Há uma cadeira vazia na nossa mesa por sua causa. Pretendo enchê-la com algo seu."),
        ],
        'traitor': [
            ("You spared me, %1$s. How very generous. How very unwise.", "Você me poupou, %1$s. Que generosidade. Que imprudência."),
            ("To be shown mercy is lovely. To repay it in a different coin is lovelier.", "Receber misericórdia é bonito. Pagá-la em outra moeda é mais bonito ainda."),
            ("I did think about the debt. I decided I preferred the knife.", "Pensei na dívida. Decidi que preferia a faca."),
            ("You should have finished the work. I would have.", "Você devia ter terminado o serviço. Eu teria."),
        ],
        'ghost': [
            ("You stand where they put me, %1$s. It is colder than it looks.", "Você pisa onde me puseram, %1$s. É mais frio do que parece."),
            ("Someone loved me, once. Look how quickly it was replaced with a stone.", "Alguém me amou, um dia. Veja como logo trocaram isso por uma pedra."),
            ("They think I am gone. I am only elsewhere, and patient.", "Pensam que parti. Estou apenas em outro lugar, com paciência."),
            ("Tell whoever did this that I am still counting.", "Diga a quem fez isto que ainda estou contando."),
        ],
    },
    'pack': {
        'again.TOOK_FROM_YOU': [
            ("I took from your pack, %1$s. Your smell is on it. I will keep it close.", "Tirei algo da sua mochila, %1$s. Seu cheiro está nisso. Vou manter por perto."),
            ("Hah. You walked about with a hole in your pack. I filled it with nothing.", "Ha. Você andou com um buraco na mochila. Eu o enchi de nada."),
            ("Shiny things should not be carried by soft hands. I took it.", "Coisas brilhantes não devem ficar em mãos moles. Eu levei."),
            ("Find me if you want it back. I am not hard to find.", "Ache-me se quiser de volta. Não sou difícil de achar."),
        ],
        'again.TOOK_FROM_YOU+w': [
            ("%3$s hangs on my belt now, %1$s. Come and take it, with your teeth.", "%3$s está no meu cinto agora, %1$s. Venha pegar, com os dentes."),
            ("I like %3$s. I will keep it until you are dead or clever.", "Gostei de %3$s. Fico com isso até você morrer ou aprender."),
        ],
        'honour': [
            ("Down and bleeding. No. A wolf does not bite a pup on its back. Get up.", "No chão e sangrando. Não. Lobo não morde filhote de barriga para cima. Levante."),
            ("Take your breath. I will not take a fight I have already won.", "Tome fôlego. Não aceito uma luta que já ganhei."),
            ("Eat something. Bind it. I wait.", "Coma algo. Faça um curativo. Eu espero."),
            ("A hurt rival is a bad story. Mend, and we make a good one.", "Rival ferido é história ruim. Cure-se, e fazemos uma boa."),
        ],
        'return': [
            ("Ha! You thought the pack gone. The pack was only fetching its teeth.", "Ha! Você achou que a matilha tinha ido. A matilha só foi buscar os dentes."),
            ("I went to heal. I came back with brothers and sisters of the snow.", "Fui me curar. Voltei com irmãos e irmãs da neve."),
            ("One wolf you could kill. Try the rest.", "Um lobo você matava. Experimente os outros."),
            ("I licked the wounds. Now the pack licks yours, with teeth.", "Lambi as feridas. Agora a matilha lambe as suas, com os dentes."),
        ],
        'bounty': [
            ("There is meat on your head, %1$s. I am hungry.", "Há carne na sua cabeça, %1$s. Estou com fome."),
            ("Big price for a small animal. Good for me.", "Preço grande para animal pequeno. Bom para mim."),
            ("Someone wants you stopped. I want the silver. Same road.", "Alguém quer você parado. Eu quero a prata. Mesmo caminho."),
            ("I followed your smell for three days. I have earned this.", "Segui seu cheiro por três dias. Mereci isto."),
            ("You carry bones that are mine. I will have them.", "Você carrega ossos que são meus. Vou tê-los."),
        ],
        'vengeance': [
            ("%5$s ran with me, and you ended that. I smell your hands, %1$s.", "%5$s corria comigo, e você acabou com isso. Sinto o cheiro das suas mãos, %1$s."),
            ("You took %5$s. The pack counts, and your count has come.", "Você levou %5$s. A matilha conta, e a sua conta chegou."),
            ("I howled for %5$s for three nights. Now I hunt.", "Uivei por %5$s por três noites. Agora eu caço."),
            ("Blood for blood. That is the whole of the law.", "Sangue por sangue. Essa é toda a lei."),
            ("I did not come to talk. I came to finish what you started.", "Não vim conversar. Vim terminar o que você começou."),
        ],
        'traitor': [
            ("You let me go. Soft. I will not.", "Você me deixou ir. Mole. Eu não deixo."),
            ("The pack does not forgive being spared. It forgets, and then it bites.", "A matilha não perdoa ser poupada. Esquece, e depois morde."),
            ("I thought about the debt on the long road. It was heavy. I left it on the road.", "Pensei na dívida na estrada longa. Era pesada. Deixei na estrada."),
            ("Nice trap. You walked in smiling.", "Boa armadilha. Você entrou sorrindo."),
        ],
        'ghost': [
            ("You smell of living things. I miss that.", "Você tem cheiro de gente viva. Sinto falta disso."),
            ("They put stones on me. I wanted the snow.", "Puseram pedras em mim. Eu queria a neve."),
            ("Tell the pack I did not go quiet.", "Diga à matilha que não fui em silêncio."),
            ("The one who did it still walks. Tell them I walk too.", "Quem fez isso ainda anda. Diga que eu também ando."),
        ],
    },
    'order': {
        'again.TOOK_FROM_YOU': [
            ("I have confiscated an item from your pack, %1$s. A receipt will not be issued.", "Confisquei um item da sua mochila, %1$s. Não será emitido recibo."),
            ("What I took from you is in evidence. You may petition for its return.", "O que tirei de você está em custódia como prova. Você pode pedir a devolução."),
            ("Possession is a matter of procedure. I have followed mine.", "Posse é questão de procedimento. Eu segui o meu."),
            ("It was in your pack. It is now in the Order's keeping. The matter is closed.", "Estava na sua mochila. Agora está sob a guarda da Ordem. O assunto está encerrado."),
        ],
        'again.TOOK_FROM_YOU+w': [
            ("%3$s has been entered in the inventory of my office, %1$s. Appeal in writing.", "%3$s foi lançado no inventário do meu gabinete, %1$s. Recorra por escrito."),
            ("I hold %3$s on behalf of the Order. You may claim it by hearing.", "Mantenho %3$s em nome da Ordem. Você pode reivindicá-lo em audiência."),
        ],
        'honour': [
            ("The rite forbids it: a wounded opponent is not a lawful one. Recover.", "O rito proíbe: um adversário ferido não é um adversário legítimo. Recupere-se."),
            ("Bind your wounds. The Order does not execute the unfit. It reports them.", "Cuide dos ferimentos. A Ordem não executa os incapazes. Registra-os."),
            ("I will stay my hand as long as it takes to say a prayer. Use it.", "Deterei a mão pelo tempo de uma oração. Aproveite."),
            ("Justice is not served by a collapse. Stand, and answer.", "Justiça não se faz com um colapso. Levante-se e responda."),
        ],
        'return': [
            ("One engagement lost. Not the war. Reinforcements are present.", "Um combate perdido. Não a guerra. Há reforços presentes."),
            ("The Order has reviewed your last conduct. We return with more hands.", "A Ordem revisou sua última conduta. Voltamos com mais mãos."),
            ("I was recalled, supplied, and instructed to close the matter.", "Recebi ordem de voltar, com suprimentos, para encerrar o assunto."),
            ("The wound has closed. The file has not.", "A ferida fechou. O processo não."),
        ],
        'bounty': [
            ("A warrant has been posted against you, %1$s. I am carrying it out.", "Um mandado foi expedido contra você, %1$s. Eu o executo."),
            ("The Order pays for heresy. Your case has been appraised.", "A Ordem paga por heresia. Seu caso foi avaliado."),
            ("Procedure requires me to announce myself. I am announcing myself.", "O procedimento exige que eu me anuncie. Estou me anunciando."),
            ("There is a sum, there is a name, and the name is yours.", "Há uma quantia, há um nome, e o nome é o seu."),
            ("The relics you carry belong to the Order. I am here to recover them.", "As relíquias que você carrega pertencem à Ordem. Vim recuperá-las."),
        ],
        'vengeance': [
            ("%5$s took the oath beside me. The Order does not call this revenge. It calls it a debt.", "%5$s fez o juramento ao meu lado. A Ordem não chama isto de vingança. Chama de dívida."),
            ("You killed %5$s. The ledger is open, and I am its pen.", "Você matou %5$s. O livro está aberto, e eu sou a pena."),
            ("I have prayed for %5$s. The prayer ends today.", "Rezei por %5$s. A oração termina hoje."),
            ("There is no statute of limitations on what you took.", "Não há prescrição para o que você tirou."),
            ("My oath is simple: find you. The rest is paperwork.", "Meu juramento é simples: achar você. O resto é burocracia."),
        ],
        'traitor': [
            ("You showed mercy, %1$s. The Order notes it as a weakness.", "Você teve misericórdia, %1$s. A Ordem registra isso como fraqueza."),
            ("Mercy is not in the rite. I have corrected the omission.", "Misericórdia não consta do rito. Corrigi a omissão."),
            ("I thank you for the time. I used it to write a better report.", "Agradeço o tempo. Usei-o para escrever um relatório melhor."),
            ("You lacked thoroughness. The Order never does.", "Faltou minúcia a você. À Ordem nunca falta."),
        ],
        'ghost': [
            ("My burial followed the book. The book did not say it would be so cold.", "Meu enterro seguiu o livro. O livro não disse que faria tanto frio."),
            ("Do not pray for me. I have heard the prayers. They are very short.", "Não reze por mim. Já ouvi as orações. São muito curtas."),
            ("I am present, though not accounted for.", "Estou presente, embora sem registro."),
            ("Report this to whoever replaced me: I am not finished with them.", "Informe a quem me substituiu: ainda não terminei com essa pessoa."),
        ],
    },
}
