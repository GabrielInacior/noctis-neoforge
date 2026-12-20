"""The Verdict (Phase 4): the last Tessera of a vampire, played in the Hall of Oaths at the altar of the Elder the player swore to.

The Echo steps forward. The other three Tesserae burn in the Corona and one socket is dark. Three ways to close it, each a defining
choice with its own confirmation: take it (patricide), use the secret told in the `_own` scene (betrayal), or say what the Elder wanted
(befriending). The effects are `verdict:kill|betray|befriend`, resolved by br.noctis.Verdict; the script carries no rule of its own.
"""
from dialogue_lib import S, N, O, T


def t(en, pt):
    return T((en, pt))


SCENES = []
FLAGS = {}
RIPPLES = {}
RUMOURS = {}
CAST = {}


def verdict(line, slug, d):
    def o(key, go, **kw):
        return O(t(*d[key]), go, **kw)

    SCENES.append(S(f'oath_{line}_verdict', slug, {
        'start': N(t(*d['start']), [
            o('q_take', 'take', weight='defining', do=['verdict:kill'], confirm=t(*d['c_take'])),
            o('q_secret', 'secret', weight='defining', do=['verdict:betray'], confirm=t(*d['c_secret'])),
            o('q_want', 'want', weight='defining', do=['verdict:befriend'], confirm=t(*d['c_want'])),
            O(t("Not yet. The table can wait.", "Ainda não. A mesa pode esperar."), 'later'),
        ]),
        'take': N(t(*d['take']), end=True),
        'secret': N(t(*d['secret']), end=True),
        'want': N(t(*d['want']), end=True),
        'later': N(t(*d['later']), end=True),
    }, tags=['char:' + slug, 'line:' + line, 'kind:oath', 'trigger:oath', 'lore', 'phase:verdict']))


verdict('vesper', 'maren', dict(
    start=("The Hall is quiet in the way it is quiet when a table has been laid for four and three have eaten. \"There is a socket left,\" says the Echo of Countess Maren, in the Countess's own tone. \"I told you they would probably kill me. I should like to have chosen well. Choose.\"",
           "O Salão está quieto do jeito de uma mesa posta para quatro em que três já comeram. \"Resta um encaixe\", diz o Eco da Condessa Maren, no tom da própria Condessa. \"Eu disse que provavelmente me matariam. Eu gostaria de ter escolhido bem. Escolha.\""),
    q_take=("The Tessera is mine. I will take it from you.", "A Tessera é minha. Vou tomá-la de você."),
    c_take=("Strike down your own Elder. The Tessera will be Slain. Your oath is broken for good: you keep what you learned, the Echo never speaks to you again, and the House will hunt you.",
            "Derrubar a sua própria Anciã. A Tessera será Tomada à Força. O juramento se rompe de vez: você guarda o que aprendeu, o Eco nunca mais lhe fala, e a Casa vai caçá-lo."),
    q_secret=("Hang the cast of the girl from the stable, or the Court hears of it.", "Pendure o molde da menina do estábulo, ou a Corte fica sabendo."),
    c_secret=("Use her secret against her. The Tessera will be Stolen. She lives, ashamed; the Echo shuts you out of its lessons for seven days, and the Prince of Vesper becomes your enemy.",
              "Usar o segredo dela contra ela. A Tessera será Roubada. Ela vive, envergonhada; o Eco o exclui das lições por sete dias, e o Príncipe de Vesper vira seu inimigo."),
    q_want=("It is a cast of nine years old. Hang it, Countess. It was the only true one.", "É o molde de uma menina de nove anos. Pendure-o, Condessa. Era o único verdadeiro."),
    c_want=("Say what she wanted. The Tessera will be Given. The Echo becomes a portrait, the House has no living Elder, and you head your own blood.",
            "Dizer o que ela queria. A Tessera será Dada. O Eco vira um retrato, a Casa fica sem Anciã viva, e você passa a chefiar o seu próprio sangue."),
    take=("The Echo does not flinch. \"Good,\" it says, a thing it has never said, and then the Hall takes off its gloves. Somewhere very far away a cast is rattling in a drawer.",
          "O Eco não recua. \"Bom\", diz, coisa que nunca disse, e então o Salão tira as luvas. Em algum lugar muito longe um molde chacoalha numa gaveta."),
    secret=("\"Ah.\" The Echo is still for as long as an Echo can be. \"A drawer is a poor place to keep a secret from someone who was told where it was.\" The Tessera comes out of her hand like a coin out of a purse.",
            "\"Ah.\" O Eco fica imóvel o quanto um Eco consegue. \"Uma gaveta é lugar ruim para esconder um segredo de quem foi avisado de onde ele estava.\" A Tessera sai da mão dela como uma moeda de uma bolsa."),
    want=("The Echo looks at the empty wall for a long moment. \"Nine,\" it says. \"She asked whether it hurt me.\" It puts the Tessera in your hand, and the wall, for the first time, has a frame on it.",
          "O Eco olha a parede vazia por um longo momento. \"Nove\", diz. \"Ela perguntou se doía em mim.\" Põe a Tessera na sua mão, e a parede, pela primeira vez, tem uma moldura."),
    later=("\"Take your time. I have so very little left to spend it on.\"", "\"Leve o tempo que precisar. Tenho tão pouco em que gastá-lo.\""),
))

verdict('strigoi', 'rada', dict(
    start=("Under the nave the Hall has laid a hearthstone that was not there. \"Three of them lit,\" says the Echo of Baba Rada, sitting on it, \"and one cold. I know what is owed and what is not. Which are you?\"",
           "Sob a nave o Salão pôs uma pedra de lareira que não estava ali. \"Três acesos\", diz o Eco de Baba Rada, sentado nela, \"e um frio. Sei o que se deve e o que não se deve. Qual é você?\""),
    q_take=("I have come up the stairs for it.", "Subi a escada por ela."),
    c_take=("Strike down your own Elder. The Tessera will be Slain. Your oath is broken for good: you keep what you learned, the Echo never speaks to you again, and the House will hunt you.",
            "Derrubar a sua própria Anciã. A Tessera será Tomada à Força. O juramento se rompe de vez: você guarda o que aprendeu, o Eco nunca mais lhe fala, e a Casa vai caçá-lo."),
    q_secret=("The back door sticks, and the mill man looks. Give it up.", "A porta dos fundos emperra, e o homem do moinho olha. Entregue-a."),
    c_secret=("Use her secret against her. The Tessera will be Stolen. She lives, ashamed; the Echo shuts you out of its lessons for seven days, and the Prince of the Strigoi becomes your enemy.",
              "Usar o segredo dela contra ela. A Tessera será Roubada. Ela vive, envergonhada; o Eco o exclui das lições por sete dias, e o Príncipe dos Strigoi vira seu inimigo."),
    q_want=("I will leave a heel of bread on the step, for you.", "Vou deixar um pedaço de pão no degrau, para a senhora."),
    c_want=("Say what she wanted. The Tessera will be Given. The Echo becomes a portrait, the House has no living Elder, and you head your own blood.",
            "Dizer o que ela queria. A Tessera será Dada. O Eco vira um retrato, a Casa fica sem Anciã viva, e você passa a chefiar o seu próprio sangue."),
    take=("The kettle goes off the boil. \"Come down, then,\" says the Echo, and the floor of the Hall remembers it was once a cellar. The roots are awake, and they know your boots.",
          "A chaleira para de ferver. \"Então desça\", diz o Eco, e o chão do Salão lembra que já foi um porão. As raízes estão acordadas e conhecem as suas botas."),
    secret=("The Echo takes a very long time to put the cup down. \"That was the only door I left unlocked in six hundred years, and you walked through it to the girl.\" The Tessera comes out of her chest like a cold coal.",
            "O Eco demora muito a pousar a xícara. \"Foi a única porta que deixei destrancada em seiscentos anos, e você passou por ela para chegar à menina.\" A Tessera sai do peito dela como um carvão frio."),
    want=("The Echo turns its face to the hearth so that you cannot see it. \"Buy it warm,\" it says. \"She will leave it cold.\" The Tessera is in your hand before you notice it has been given.",
          "O Eco vira o rosto para a lareira para que você não o veja. \"Compre-o quente\", diz. \"Ela vai deixá-lo frio.\" A Tessera está na sua mão antes de você notar que foi dada."),
    later=("\"The step is cold already. A night more will not matter to it.\"", "\"O degrau já está frio. Mais uma noite não faz diferença para ele.\""),
))

verdict('lilin', 'naamah', dict(
    start=("The pages of the Hall turn without wind. \"One sentence left unwritten,\" says the Echo of Mother Naamah, \"and I have been refusing to hear its last word for ninety years. You have three of the others in the Corona. Finish it, or finish me.\"",
           "As páginas do Salão viram sem vento. \"Resta uma frase por escrever\", diz o Eco da Mãe Naamah, \"e há noventa anos me recuso a ouvir a última palavra dela. Você tem três das outras na Corona. Termine-a, ou me termine.\""),
    q_take=("Then I finish you.", "Então termino a senhora."),
    c_take=("Strike down your own Elder. The Tessera will be Slain. Your oath is broken for good: you keep what you learned, the Echo never speaks to you again, and the House will hunt you.",
            "Derrubar a sua própria Anciã. A Tessera será Tomada à Força. O juramento se rompe de vez: você guarda o que aprendeu, o Eco nunca mais lhe fala, e a Casa vai caçá-lo."),
    q_secret=("You heard it in the field, and you have refused it since. Give me the Tessera or I say it.", "A senhora a ouviu no campo e a recusa desde então. Dê-me a Tessera ou eu a digo."),
    c_secret=("Use her secret against her. The Tessera will be Stolen. She lives, ashamed; the Echo shuts you out of its lessons for seven days, and the Prince of the Lilin becomes your enemy.",
              "Usar o segredo dela contra ela. A Tessera será Roubada. Ela vive, envergonhada; o Eco o exclui das lições por sete dias, e o Príncipe dos Lilin vira seu inimigo."),
    q_want=("The word was we. Come, Mother. Go on, before I cite you.", "A palavra era nós. Venha, Mãe. Vá em frente, antes que eu a cite."),
    c_want=("Say what she wanted. The Tessera will be Given. The Echo becomes a portrait, the House has no living Elder, and you head your own blood.",
            "Dizer o que ela queria. A Tessera será Dada. O Eco vira um retrato, a Casa fica sem Anciã viva, e você passa a chefiar o seu próprio sangue."),
    take=("Every page of the Hall lifts at once and the ink in it begins to move. \"A fair edit,\" says the Echo. \"I will make it as short as you can bear.\"",
          "Todas as páginas do Salão se erguem de uma vez e a tinta nelas começa a se mover. \"Uma revisão justa\", diz o Eco. \"Farei a mais curta que você aguentar.\""),
    secret=("The Echo reads the word aloud and does not like the sound of it. \"Wait,\" she says, and finds she is not able to. The Tessera slides out of her page like a bookmark.",
            "O Eco lê a palavra em voz alta e não gosta do som dela. \"Espere\", diz a senhora, e descobre que não consegue. A Tessera desliza da página como um marcador."),
    want=("\"We,\" says the Echo, and the whole Hall exhales. It is the first time it has ever sounded like a sentence that ends. She sets the Tessera on the lectern and does not look to see you take it.",
          "\"Nós\", diz o Eco, e o Salão inteiro expira. É a primeira vez que soa como uma frase que termina. Ela põe a Tessera no atril e não olha para ver você pegá-la."),
    later=("\"A sentence can wait. I am an expert.\"", "\"Uma frase pode esperar. Sou especialista.\""),
))

verdict('draugr', 'steinar', dict(
    start=("A bench has been set in the nave and a dead court sits on it, made of nothing but the Hall's attention. \"The docket is three entries long,\" says the Echo of Steinar Unpaid, \"and the fourth has your name. State it plainly. I will not be paid, but I will be told.\"",
           "Um banco foi posto na nave e um tribunal de mortos se senta nele, feito só da atenção do Salão. \"O registro tem três linhas\", diz o Eco de Steinar, o Não Pago, \"e a quarta tem o seu nome. Exponha com clareza. Não serei pago, mas serei informado.\""),
    q_take=("The Tessera is the debt. I am here to collect.", "A Tessera é a dívida. Vim cobrar."),
    c_take=("Strike down your own Elder. The Tessera will be Slain. Your oath is broken for good: you keep what you learned, the Echo never speaks to you again, and the House will hunt you.",
            "Derrubar o seu próprio Ancião. A Tessera será Tomada à Força. O juramento se rompe de vez: você guarda o que aprendeu, o Eco nunca mais lhe fala, e a Casa vai caçá-lo."),
    q_secret=("The horse was never a loan. Give me the Tessera, or the Host hears you were kind.", "O cavalo nunca foi empréstimo. Dê-me a Tessera, ou a Hoste ouve que o senhor foi bondoso."),
    c_secret=("Use his secret against him. The Tessera will be Stolen. He lives, ashamed; the Echo shuts you out of its lessons for seven days, and the Prince of the Draugr becomes your enemy.",
              "Usar o segredo dele contra ele. A Tessera será Roubada. Ele vive, envergonhado; o Eco o exclui das lições por sete dias, e o Príncipe dos Draugr vira seu inimigo."),
    q_want=("The debt is forgiven. The horse was a gift, and Orm knew it.", "A dívida está perdoada. O cavalo foi um presente, e Orm sabia."),
    c_want=("Say what he wanted. The Tessera will be Given. The Echo becomes a portrait, the House has no living Elder, and you head your own blood.",
            "Dizer o que ele queria. A Tessera será Dada. O Eco vira um retrato, a Casa fica sem Ancião vivo, e você passa a chefiar o seu próprio sangue."),
    take=("The dead court rises as one and the bench goes over. \"Collection,\" says the Echo, almost happily, \"is the only thing I was ever good at.\" The chains come out of the floor.",
          "O tribunal de mortos se levanta de uma vez e o banco tomba. \"Cobrança\", diz o Eco, quase feliz, \"é a única coisa em que fui bom.\" As correntes saem do chão."),
    secret=("Every head on the bench turns to the Echo, and none of them speaks. \"No receipt,\" says Steinar at last, \"is a theft.\" The Tessera leaves the docket with a sound like a page torn.",
            "Todas as cabeças do banco se viram para o Eco, e nenhuma fala. \"Sem recibo\", diz Steinar por fim, \"é furto.\" A Tessera sai do registro com um som de página rasgada."),
    want=("The court is quiet for the length of a held breath. \"Entered,\" says the Echo, in a voice you have not heard it use. \"Closed.\" It puts the Tessera on the bench, and the bench, for the first time, has a chair empty on purpose.",
          "O tribunal fica quieto pelo tempo de um fôlego contido. \"Registrado\", diz o Eco, numa voz que você nunca ouviu. \"Encerrado.\" Põe a Tessera no banco, e o banco, pela primeira vez, tem uma cadeira vazia de propósito."),
    later=("\"The docket will keep. It always does.\"", "\"O registro espera. Sempre espera.\""),
))


# ---- the wolves (Phase 5): the Echoes of the five wolf altars

verdict('frost', 'hrodulf', dict(
    start=("The Hall has put snow on the floor, and the Echo of Hrodulf stands in it with his back to the wall, as an alpha does. \"A socket left,\" he says. \"I would rather you took it with your face toward me. Choose.\"",
           "O Salão pôs neve no chão, e o Eco de Hrodulf está nela com as costas na parede, como faz um alfa. \"Resta um encaixe\", diz. \"Eu preferiria que o tomasse de frente. Escolha.\""),
    q_take=("The Tessera is mine. Draw, old man.", "A Tessera é minha. Desembainhe, velho."),
    c_take=("Strike down your own alpha. The Tessera will be Slain. Your oath is broken for good: the Echo never speaks to you again, and the Pack will hunt you.",
            "Derrubar o seu próprio alfa. A Tessera será Tomada à Força. O juramento se rompe de vez: o Eco nunca mais lhe fala, e a Matilha vai caçá-lo."),
    q_secret=("The glove was bought at a fair, for a girl. Hand it over, or the longhouse hears.", "A luva foi comprada numa feira, para uma moça. Entregue, ou a casa comprida fica sabendo."),
    c_secret=("Use the glove against him. The Tessera will be Stolen. He lives, ashamed; the Echo shuts you out of its lessons for seven days, and the Prince of Frostfang becomes your enemy.",
              "Usar a luva contra ele. A Tessera será Roubada. Ele vive, envergonhado; o Eco o exclui das lições por sete dias, e o Príncipe de Frostfang vira seu inimigo."),
    q_want=("Lay it flat side down, Alpha. I will say Eyvind's name at the cairn.", "Assente com o lado chato para baixo, Alfa. Direi o nome do Eyvind no túmulo."),
    c_want=("Say what he wanted. The Tessera will be Given. The Echo becomes a standing stone, the House has no living Elder, and you head your own blood.",
            "Dizer o que ele queria. A Tessera será Dada. O Eco vira uma pedra erguida, a Casa fica sem Ancião vivo, e você passa a chefiar o seu próprio sangue."),
    take=("The Echo turns, slowly, so that its face is to you, and the snow on the floor goes red at the edges. \"There,\" it says. \"Now nobody can say you came up behind me.\"",
          "O Eco se vira devagar, de modo que o rosto fique para você, e a neve do chão avermelha nas bordas. \"Pronto\", diz. \"Agora ninguém pode dizer que você veio por trás.\""),
    secret=("\"A fair,\" says the Echo, and then, for a long moment, nothing. \"Forty years I have marched on a bargain. Keep it, then, and let me not hear what they would have said.\" The glass leaves the snow like a breath.",
            "\"Uma feira\", diz o Eco, e depois, por um longo momento, nada. \"Quarenta anos marchei por uma pechincha. Fique com ela, então, e que eu não ouça o que diriam.\" O vidro sai da neve como um sopro."),
    want=("The Echo lays a hand flat on the floor, and a small stone rises under it, flat side down. \"Eyvind,\" it says. It puts the Tessera in your hand, and the snow stops falling.",
          "O Eco pousa a mão aberta no chão, e uma pedra pequena sobe sob ela, com o lado chato para baixo. \"Eyvind\", diz. Põe a Tessera na sua mão, e a neve para de cair."),
    later=("\"Take your time. A winter is only a long afternoon.\"", "\"Leve o tempo que precisar. Um inverno é só uma tarde comprida.\""),
))

verdict('moonhowl', 'oona', dict(
    start=("The Hall has lit a ring of lamps on the floor, and the Echo of Oona sits inside it. \"Three lit, and one that is asking,\" she says. \"It is always one that is asking. Answer me, for once, and not the way you would answer a lamp.\"",
           "O Salão acendeu um anel de lamparinas no chão, e o Eco de Oona está sentado dentro dele. \"Três acesas, e uma que pergunta\", diz. \"É sempre uma que pergunta. Responda-me, uma vez, e não como se responde a uma lamparina.\""),
    q_take=("The Tessera is mine. Put out the lamps.", "A Tessera é minha. Apague as lamparinas."),
    c_take=("Strike down your own Elder. The Tessera will be Slain. Your oath is broken for good: the Echo never speaks to you again, and the Hounds will hunt you.",
            "Derrubar a sua própria Anciã. A Tessera será Tomada à Força. O juramento se rompe de vez: o Eco nunca mais lhe fala, e os Cães vão caçá-lo."),
    q_secret=("Your name is the one thing you never answered. Give me the glass, or I will say it.", "O seu nome é a única coisa a que você nunca respondeu. Dê-me o vidro, ou eu o digo."),
    c_secret=("Use her lost name against her. The Tessera will be Stolen. She lives, answerless; the Echo shuts you out of its lessons for seven days.",
              "Usar o nome perdido dela contra ela. A Tessera será Roubada. Ela vive, sem resposta; o Eco o exclui das lições por sete dias."),
    q_want=("You were called Ysolt. I am answering you.", "Você se chamava Ysolt. Estou lhe respondendo."),
    c_want=("Say the name she lost. The Tessera will be Given. The Echo becomes a lamp, the Moonhowl has no living Elder, and you head your own blood.",
            "Dizer o nome que ela perdeu. A Tessera será Dada. O Eco vira uma lamparina, os Moonhowl ficam sem Anciã viva, e você passa a chefiar o seu próprio sangue."),
    take=("The lamps go out one at a time, from the far side of the ring toward you, as if somebody were walking round to blow them. \"Yes,\" the Echo says. \"That is what a moon does.\"",
          "As lamparinas se apagam uma a uma, do lado de lá do anel para o seu, como se alguém desse a volta soprando. \"Sim\", diz o Eco. \"É o que faz uma lua.\""),
    secret=("The Echo does not look up. \"Nobody has said that in a hundred years,\" she says, \"and you were not even there.\" She sets the glass on the floor between you, in the ring, where it was always going to go.",
            "O Eco não ergue os olhos. \"Ninguém diz isso há cem anos\", diz, \"e você nem estava lá.\" Põe o vidro no chão entre vocês, dentro do anel, onde sempre ia parar."),
    want=("\"Ysolt,\" says the Echo, in a voice that has been practising for a century to be steady. The lamps all light at once. She puts the glass in your hand, and answers the one question she never asked.",
          "\"Ysolt\", diz o Eco, numa voz que treinou um século para ser firme. As lamparinas se acendem todas juntas. Ela põe o vidro na sua mão e responde à única pergunta que nunca fez."),
    later=("\"The moon will come round again. It has no other habit.\"", "\"A lua volta. Não tem outro costume.\""),
))

verdict('bloodmaw', 'dagan', dict(
    start=("The Hall has put a bowl on the floor and a smell of rendered fat in the air, and the Echo of Dagan the Lean sits by it and does not eat. \"One socket empty,\" he says, \"as I am. I can smell what you are made of. Choose, and do not tell me you are not hungry.\"",
           "O Salão pôs uma tigela no chão e um cheiro de gordura derretida no ar, e o Eco de Dagan o Magro está ao lado e não come. \"Um encaixe vazio\", diz, \"como eu. Sinto de que você é feito. Escolha, e não me diga que não tem fome.\""),
    q_take=("The Tessera is mine. Fight me for it.", "A Tessera é minha. Lute comigo por ela."),
    c_take=("Strike down your own Elder. The Tessera will be Slain. Your oath is broken for good: the Echo never speaks to you again, and the Hunt will hunt you.",
            "Derrubar o seu próprio Ancião. A Tessera será Tomada à Força. O juramento se rompe de vez: o Eco nunca mais lhe fala, e a Caçada vai caçá-lo."),
    q_secret=("You ate the winter's last meat alone. Give me the glass, or the Hunt hears.", "O senhor comeu a última carne sozinho. Dê o vidro, ou a Caçada fica sabendo."),
    c_secret=("Use his hunger against him. The Tessera will be Stolen. He lives, ashamed; the Echo shuts you out of its lessons for seven days, and the Prince of the Ashen Pack becomes your enemy.",
              "Usar a fome dele contra ele. A Tessera será Roubada. Ele vive, envergonhado; o Eco o exclui das lições por sete dias, e o Príncipe da Matilha Cinzenta vira seu inimigo."),
    q_want=("Eat, Dagan. I have brought the first of the meat, and I will hunt the second.", "Coma, Dagan. Trouxe a primeira carne e caço a segunda."),
    c_want=("Say what a famine is owed. The Tessera will be Given. The Echo eats, the Ashen Pack has no living Elder, and you head your own blood.",
            "Dizer o que se deve a uma fome. A Tessera será Dada. O Eco come, a Matilha Cinzenta fica sem Ancião vivo, e você passa a chefiar o seu próprio sangue."),
    take=("The bowl is empty before it hits the floor. \"Good,\" says the Echo, and its ribs are a good deal clearer than they were. \"It is easier to be hungry at somebody.\"",
          "A tigela está vazia antes de bater no chão. \"Bom\", diz o Eco, e as costelas dele estão bem mais nítidas do que antes. \"É mais fácil ter fome de alguém.\""),
    secret=("The Echo does not deny it. \"The last of it,\" it says, \"and I could not tell you now what it tasted of.\" The glass comes out of his belt as if it had been waiting to be asked.",
            "O Eco não nega. \"O resto\", diz, \"e hoje não saberia dizer a que tinha gosto.\" O vidro sai do cinto dele como se esperasse ser pedido."),
    want=("The Echo eats, slowly, all of it, and does not once look up. When it has done, it wipes its mouth and puts the Tessera in your hand. \"That is what a famine is owed,\" it says. \"One mouthful, and somebody watching it go down.\"",
          "O Eco come, devagar, tudo, sem erguer os olhos nenhuma vez. Quando acaba, limpa a boca e põe a Tessera na sua mão. \"Isso é o que se deve a uma fome\", diz. \"Um bocado, e alguém olhando descer.\""),
    later=("\"I can wait. It is the only thing I have never been bad at.\"", "\"Eu espero. É a única coisa que nunca fiz mal.\""),
))

verdict('thornhide', 'hesper', dict(
    start=("The Hall has put a root through the floor, and the Echo of Hesper stands rooted in it with her eyes shut. \"There is a socket,\" she says, without opening them. \"I have been counting the seasons by it. You have come at the end of one. Choose.\"",
           "O Salão fez uma raiz atravessar o chão, e o Eco de Hesper está enraizado nela de olhos fechados. \"Há um encaixe\", diz, sem abri-los. \"Venho contando as estações por ele. Você chegou no fim de uma. Escolha.\""),
    q_take=("The Tessera is mine. I will bring a flame for it.", "A Tessera é minha. Trarei uma chama para ela."),
    c_take=("Strike down your own Elder. The Tessera will be Slain. Your oath is broken for good: the Echo never speaks to you again, and the Grove will hunt you.",
            "Derrubar a sua própria Anciã. A Tessera será Tomada à Força. O juramento se rompe de vez: o Eco nunca mais lhe fala, e o Bosque vai caçá-lo."),
    q_secret=("You cannot move. Give me the glass, or I will tell the grove you never could.", "A senhora não pode se mover. Dê-me o vidro, ou conto ao bosque que nunca pôde."),
    c_secret=("Use her rooting against her. The Tessera will be Stolen. She lives, still; the Echo shuts you out of its lessons for seven days.",
              "Usar o enraizamento dela contra ela. A Tessera será Roubada. Ela vive, imóvel; o Eco o exclui das lições por sete dias."),
    q_want=("I have carried you water. Drink, and let the roots rest.", "Trouxe-lhe água. Beba, e deixe as raízes descansarem."),
    c_want=("Say what a tree is owed. The Tessera will be Given. The Echo drinks, the Thornhide has no living Elder, and you head your own blood.",
            "Dizer o que se deve a uma árvore. A Tessera será Dada. O Eco bebe, os Thornhide ficam sem Anciã viva, e você passa a chefiar o seu próprio sangue."),
    take=("The root across the floor tightens, once, like a hand deciding, and then lets go. \"Fire,\" says the Echo, with a sort of relief. \"It is the only honest thing that has ever come to the grove.\"",
          "A raiz no chão se retesa, uma vez, como uma mão que decide, e então solta. \"Fogo\", diz o Eco, com certo alívio. \"É a única coisa honesta que já veio ao bosque.\""),
    secret=("\"Never could,\" the Echo says, and a leaf comes off her shoulder and lands, very slowly, on the floor. \"Take it, then, and tell nobody. A tree that cannot move still prefers to be thought of as patient.\"",
            "\"Nunca pude\", diz o Eco, e uma folha cai do ombro dela e pousa, muito devagar, no chão. \"Leve, então, e não conte a ninguém. Uma árvore que não se move ainda prefere ser tida por paciente.\""),
    want=("The Echo drinks, all of it, through the soles of its feet, and a single new green shoot comes up through the floor beside the root. \"A tree is owed the rain it did not ask for,\" it says, and puts the Tessera in your hand.",
          "O Eco bebe, tudo, pelas solas dos pés, e um único broto verde sobe pelo chão ao lado da raiz. \"Uma árvore merece a chuva que não pediu\", diz, e põe a Tessera na sua mão."),
    later=("\"There is no hurry. I have waited through worse than you.\"", "\"Não há pressa. Já esperei por coisa pior que você.\""),
))

verdict('bjorn', 'bjarnulf', dict(
    start=("The Hall has laid a board down the nave, with a horn on it for each of the four. The Echo of Bjarnulf sits at the head, and one place is empty. \"A guest! Sit, sit. There is a cup left, and it wants an answer. Choose, and mind the bear.\"",
           "O Salão estendeu uma mesa pela nave, com um corno para cada um dos quatro. O Eco de Bjarnulf está à cabeceira, e um lugar está vazio. \"Uma visita! Sente, sente. Sobrou um copo, e ele quer resposta. Escolha, e cuidado com o urso.\""),
    q_take=("The Tessera is mine. Stand, Jarl.", "A Tessera é minha. De pé, Jarl."),
    c_take=("Strike down your own Elder. The Tessera will be Slain. Your oath is broken for good: the Echo never speaks to you again, and the Hold will hunt you.",
            "Derrubar o seu próprio Ancião. A Tessera será Tomada à Força. O juramento se rompe de vez: o Eco nunca mais lhe fala, e a Fortaleza vai caçá-lo."),
    q_secret=("Ragnvald is your son, and he does not know. Give me the glass, or I tell him.", "Ragnvald é seu filho, e não sabe. Dê-me o vidro, ou eu conto a ele."),
    c_secret=("Use his son against him. The Tessera will be Stolen. He lives, ashamed; the Echo shuts you out of its lessons for seven days, and the Prince of Bjornheim becomes your enemy.",
              "Usar o filho dele contra ele. A Tessera será Roubada. Ele vive, envergonhado; o Eco o exclui das lições por sete dias, e o Príncipe de Bjornheim vira seu inimigo."),
    q_want=("To the king in his chain: that somebody stands when the first cup rises.", "Ao rei acorrentado: que alguém se levante quando o primeiro copo subir."),
    c_want=("Drink the toast he asked for. The Tessera will be Given. The Echo is a bench with a cup on it, the Bjorn have no living Elder, and you head your own blood.",
            "Beber o brinde que ele pediu. A Tessera será Dada. O Eco vira um banco com um copo, os Bjorn ficam sem Ancião vivo, e você passa a chefiar o seu próprio sangue."),
    take=("The Echo rises, and the board rises with it, all the way down the nave, benches and horns, and every cup on it goes up at once. \"There,\" it says, in a voice with no bear in it. \"Somebody stand for that.\"",
          "O Eco se ergue, e a mesa se ergue com ele, nave abaixo, bancos e cornos, e todo copo nela sobe de uma vez. \"Pronto\", diz, com uma voz sem urso nenhum. \"Que alguém se levante por isso.\""),
    secret=("The Echo sets its horn down with great care, as if it were full. \"Ragnvald,\" it says. \"Slapping the table.\" It puts the glass on the board and does not look at it again. \"Do not tell him how I was when he was born.\"",
            "O Eco pousa o corno com enorme cuidado, como se estivesse cheio. \"Ragnvald\", diz. \"Batendo na mesa.\" Põe o vidro na tábua e não olha mais para ele. \"Não conte a ele como eu estava quando nasceu.\""),
    want=("The Echo stands, and the benches scrape, four hundred of them, and every one is empty. \"Somebody stands,\" it says. It puts the Tessera in your hand, and sits, and for the first time all night the horn in its fist is only a horn.",
          "O Eco se levanta, e os bancos arrastam, quatrocentos, e todos vazios. \"Alguém se levanta\", diz. Põe a Tessera na sua mão, e senta, e pela primeira vez a noite toda o corno na mão dele é só um corno."),
    later=("\"Take your time. The bear is patient, and so is the beer.\"", "\"Leve o tempo que precisar. O urso é paciente, e a cerveja também.\""),
))
