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
    start=("The Hall is quiet in the way it is quiet when a table has been laid for four and three have eaten. There is a socket left, says the Echo of Countess Maren, in the Countess's own tone. I told you they would probably kill me. I should like to have chosen well. Choose.",
           "O Salão está quieto do jeito de uma mesa posta para quatro em que três já comeram. Resta um encaixe, diz o Eco da Condessa Maren, no tom da própria Condessa. Eu disse que provavelmente me matariam. Eu gostaria de ter escolhido bem. Escolha."),
    q_take=("The Tessera is mine. I will take it from you.", "A Tessera é minha. Vou tomá-la de você."),
    c_take=("Strike down your own Elder. The Tessera will be Slain. Your oath is broken for good: you keep what you learned, the Echo never speaks to you again, and the House will hunt you.",
            "Derrubar a sua própria Anciã. A Tessera será Tomada à Força. O juramento se rompe de vez: você guarda o que aprendeu, o Eco nunca mais lhe fala, e a Casa vai caçar você."),
    q_secret=("Hang the cast of the girl from the stable, or the Court hears of it.", "Pendure o molde da menina do estábulo, ou a Corte fica sabendo."),
    c_secret=("Use her secret against her. The Tessera will be Stolen. She lives, ashamed; the Echo shuts you out of its lessons for seven days, and the Prince of Vesper becomes your enemy.",
              "Usar o segredo dela contra ela. A Tessera será Roubada. Ela vive, envergonhada; o Eco o exclui das lições por sete dias, e o Príncipe de Vesper vira seu inimigo."),
    q_want=("It is a cast of nine years old. Hang it, Countess. It was the only true one.", "É o molde de uma menina de nove anos. Pendure-o, Condessa. Era o único verdadeiro."),
    c_want=("Say what she wanted. The Tessera will be Given. The Echo becomes a portrait, the House has no living Elder, and you head your own blood.",
            "Dizer o que ela queria. A Tessera será Dada. O Eco vira um retrato, a Casa fica sem Anciã viva, e você passa a chefiar o seu próprio sangue."),
    take=("The Echo does not flinch. Good, it says, a thing it has never said, and then the Hall takes off its gloves. Somewhere very far away a cast is rattling in a drawer.",
          "O Eco não recua. Bom, diz, coisa que nunca disse, e então o Salão tira as luvas. Em algum lugar muito longe um molde chacoalha numa gaveta."),
    secret=("Ah. The Echo is still for as long as an Echo can be. A drawer is a poor place to keep a secret from someone who was told where it was. The Tessera comes out of her hand like a coin out of a purse.",
            "Ah. O Eco fica imóvel o quanto um Eco consegue. Uma gaveta é lugar ruim para esconder um segredo de quem foi avisado de onde ele estava. A Tessera sai da mão dela como uma moeda de uma bolsa."),
    want=("The Echo looks at the empty wall for a long moment. Nine, it says. She asked whether it hurt me. It puts the Tessera in your hand, and the wall, for the first time, has a frame on it.",
          "O Eco olha a parede vazia por um longo momento. Nove, diz. Ela perguntou se doía em mim. Põe a Tessera na sua mão, e a parede, pela primeira vez, tem uma moldura."),
    later=("Take your time. I have so very little left to spend it on.", "Leve o tempo que precisar. Tenho tão pouco em que gastá-lo."),
))

verdict('strigoi', 'rada', dict(
    start=("Under the nave the Hall has laid a hearthstone that was not there. Three of them lit, says the Echo of Baba Rada, sitting on it, and one cold. I know what is owed and what is not. Which are you?",
           "Sob a nave o Salão pôs uma pedra de lareira que não estava ali. Três acesos, diz o Eco de Baba Rada, sentado nela, e um frio. Sei o que se deve e o que não se deve. Qual é você?"),
    q_take=("I have come up the stairs for it.", "Subi a escada por ela."),
    c_take=("Strike down your own Elder. The Tessera will be Slain. Your oath is broken for good: you keep what you learned, the Echo never speaks to you again, and the House will hunt you.",
            "Derrubar a sua própria Anciã. A Tessera será Tomada à Força. O juramento se rompe de vez: você guarda o que aprendeu, o Eco nunca mais lhe fala, e a Casa vai caçar você."),
    q_secret=("The back door sticks, and the mill man looks. Give it up.", "A porta dos fundos emperra, e o homem do moinho olha. Entregue-a."),
    c_secret=("Use her secret against her. The Tessera will be Stolen. She lives, ashamed; the Echo shuts you out of its lessons for seven days, and the Prince of the Strigoi becomes your enemy.",
              "Usar o segredo dela contra ela. A Tessera será Roubada. Ela vive, envergonhada; o Eco o exclui das lições por sete dias, e o Príncipe dos Strigoi vira seu inimigo."),
    q_want=("I will leave a heel of bread on the step, for you.", "Vou deixar um pedaço de pão no degrau, para a senhora."),
    c_want=("Say what she wanted. The Tessera will be Given. The Echo becomes a portrait, the House has no living Elder, and you head your own blood.",
            "Dizer o que ela queria. A Tessera será Dada. O Eco vira um retrato, a Casa fica sem Anciã viva, e você passa a chefiar o seu próprio sangue."),
    take=("The kettle goes off the boil. Come down, then, says the Echo, and the floor of the Hall remembers it was once a cellar. The roots are awake, and they know your boots.",
          "A chaleira para de ferver. Então desça, diz o Eco, e o chão do Salão lembra que já foi um porão. As raízes estão acordadas e conhecem as suas botas."),
    secret=("The Echo takes a very long time to put the cup down. That was the only door I left unlocked in six hundred years, and you walked through it to the girl. The Tessera comes out of her chest like a cold coal.",
            "O Eco demora muito a pousar a xícara. Foi a única porta que deixei destrancada em seiscentos anos, e você passou por ela para chegar à menina. A Tessera sai do peito dela como um carvão frio."),
    want=("The Echo turns its face to the hearth so that you cannot see it. Buy it warm, it says. She will leave it cold. The Tessera is in your hand before you notice it has been given.",
          "O Eco vira o rosto para a lareira para que você não o veja. Compre-o quente, diz. Ela vai deixá-lo frio. A Tessera está na sua mão antes de você notar que foi dada."),
    later=("The step is cold already. A night more will not matter to it.", "O degrau já está frio. Mais uma noite não faz diferença para ele."),
))

verdict('lilin', 'naamah', dict(
    start=("The pages of the Hall turn without wind. One sentence left unwritten, says the Echo of Mother Naamah, and I have been refusing to hear its last word for ninety years. You have three of the others in the Corona. Finish it, or finish me.",
           "As páginas do Salão viram sem vento. Resta uma frase por escrever, diz o Eco da Mãe Naamah, e há noventa anos me recuso a ouvir a última palavra dela. Você tem três das outras na Corona. Termine-a, ou me termine."),
    q_take=("Then I finish you.", "Então termino a senhora."),
    c_take=("Strike down your own Elder. The Tessera will be Slain. Your oath is broken for good: you keep what you learned, the Echo never speaks to you again, and the House will hunt you.",
            "Derrubar a sua própria Anciã. A Tessera será Tomada à Força. O juramento se rompe de vez: você guarda o que aprendeu, o Eco nunca mais lhe fala, e a Casa vai caçar você."),
    q_secret=("You heard it in the field, and you have refused it since. Give me the Tessera or I say it.", "A senhora a ouviu no campo e a recusa desde então. Dê-me a Tessera ou eu a digo."),
    c_secret=("Use her secret against her. The Tessera will be Stolen. She lives, ashamed; the Echo shuts you out of its lessons for seven days, and the Prince of the Lilin becomes your enemy.",
              "Usar o segredo dela contra ela. A Tessera será Roubada. Ela vive, envergonhada; o Eco o exclui das lições por sete dias, e o Príncipe dos Lilin vira seu inimigo."),
    q_want=("The word was we. Come, Mother. Go on, before I cite you.", "A palavra era nós. Venha, Mãe. Vá em frente, antes que eu a cite."),
    c_want=("Say what she wanted. The Tessera will be Given. The Echo becomes a portrait, the House has no living Elder, and you head your own blood.",
            "Dizer o que ela queria. A Tessera será Dada. O Eco vira um retrato, a Casa fica sem Anciã viva, e você passa a chefiar o seu próprio sangue."),
    take=("Every page of the Hall lifts at once and the ink in it begins to move. A fair edit, says the Echo. I will make it as short as you can bear.",
          "Todas as páginas do Salão se erguem de uma vez e a tinta nelas começa a se mover. Uma revisão justa, diz o Eco. Farei a mais curta que você aguentar."),
    secret=("The Echo reads the word aloud and does not like the sound of it. Wait, she says, and finds she is not able to. The Tessera slides out of her page like a bookmark.",
            "O Eco lê a palavra em voz alta e não gosta do som dela. Espere, diz a senhora, e descobre que não consegue. A Tessera desliza da página como um marcador."),
    want=("We, says the Echo, and the whole Hall exhales. It is the first time it has ever sounded like a sentence that ends. She sets the Tessera on the lectern and does not look to see you take it.",
          "Nós, diz o Eco, e o Salão inteiro expira. É a primeira vez que soa como uma frase que termina. Ela põe a Tessera no atril e não olha para ver você pegá-la."),
    later=("A sentence can wait. I am an expert.", "Uma frase pode esperar. Sou especialista."),
))

verdict('draugr', 'steinar', dict(
    start=("A bench has been set in the nave and a dead court sits on it, made of nothing but the Hall's attention. The docket is three entries long, says the Echo of Steinar Unpaid, and the fourth has your name. State it plainly. I will not be paid, but I will be told.",
           "Um banco foi posto na nave e um tribunal de mortos se senta nele, feito só da atenção do Salão. O registro tem três linhas, diz o Eco de Steinar, o Não Pago, e a quarta tem o seu nome. Exponha com clareza. Não serei pago, mas serei informado."),
    q_take=("The Tessera is the debt. I am here to collect.", "A Tessera é a dívida. Vim cobrar."),
    c_take=("Strike down your own Elder. The Tessera will be Slain. Your oath is broken for good: you keep what you learned, the Echo never speaks to you again, and the House will hunt you.",
            "Derrubar o seu próprio Ancião. A Tessera será Tomada à Força. O juramento se rompe de vez: você guarda o que aprendeu, o Eco nunca mais lhe fala, e a Casa vai caçar você."),
    q_secret=("The horse was never a loan. Give me the Tessera, or the Host hears you were kind.", "O cavalo nunca foi empréstimo. Dê-me a Tessera, ou a Hoste ouve da sua bondade."),
    c_secret=("Use his secret against him. The Tessera will be Stolen. He lives, ashamed; the Echo shuts you out of its lessons for seven days, and the Prince of the Draugr becomes your enemy.",
              "Usar o segredo dele contra ele. A Tessera será Roubada. Ele vive, envergonhado; o Eco o exclui das lições por sete dias, e o Príncipe dos Draugr vira seu inimigo."),
    q_want=("The debt is forgiven. The horse was a gift, and Orm knew it.", "A dívida está perdoada. O cavalo foi um presente, e Orm sabia."),
    c_want=("Say what he wanted. The Tessera will be Given. The Echo becomes a portrait, the House has no living Elder, and you head your own blood.",
            "Dizer o que ele queria. A Tessera será Dada. O Eco vira um retrato, a Casa fica sem Ancião vivo, e você passa a chefiar o seu próprio sangue."),
    take=("The dead court rises as one and the bench goes over. Collection, says the Echo, almost happily, is the only thing I was ever good at. The chains come out of the floor.",
          "O tribunal de mortos se levanta de uma vez e o banco tomba. Cobrança, diz o Eco, quase feliz, é a única coisa em que fui bom. As correntes saem do chão."),
    secret=("Every head on the bench turns to the Echo, and none of them speaks. No receipt, says Steinar at last, is a theft. The Tessera leaves the docket with a sound like a page torn.",
            "Todas as cabeças do banco se viram para o Eco, e nenhuma fala. Sem recibo, diz Steinar por fim, é furto. A Tessera sai do registro com um som de página rasgada."),
    want=("The court is quiet for the length of a held breath. Entered, says the Echo, in a voice you have not heard it use. Closed. It puts the Tessera on the bench, and the bench, for the first time, has a chair empty on purpose.",
          "O tribunal fica quieto pelo tempo de um fôlego contido. Registrado, diz o Eco, numa voz que você nunca ouviu. Encerrado. Põe a Tessera no banco, e o banco, pela primeira vez, tem uma cadeira vazia de propósito."),
    later=("The docket will keep. It always does.", "O registro espera. Sempre espera."),
))


# ---- the wolves (Phase 5): the Echoes of the five wolf altars

verdict('frost', 'hrodulf', dict(
    start=("The Hall has put snow on the floor, and the Echo of Hrodulf stands in it with his back to the wall, as an alpha does. A socket left, he says. I would rather you took it with your face toward me. Choose.",
           "O Salão pôs neve no chão, e o Eco de Hrodulf está nela com as costas na parede, como faz um alfa. Resta um encaixe, diz. Eu preferiria que o tomasse de frente. Escolha."),
    q_take=("The Tessera is mine. Draw, old man.", "A Tessera é minha. Desembainhe, velho."),
    c_take=("Strike down your own alpha. The Tessera will be Slain. Your oath is broken for good: the Echo never speaks to you again, and the Pack will hunt you.",
            "Derrubar o seu próprio alfa. A Tessera será Tomada à Força. O juramento se rompe de vez: o Eco nunca mais lhe fala, e a Matilha vai caçar você."),
    q_secret=("The glove was bought at a fair, for a girl. Hand it over, or the longhouse hears.", "A luva foi comprada numa feira, para uma moça. Entregue, ou a casa comprida fica sabendo."),
    c_secret=("Use the glove against him. The Tessera will be Stolen. He lives, ashamed; the Echo shuts you out of its lessons for seven days, and the Prince of Frostfang becomes your enemy.",
              "Usar a luva contra ele. A Tessera será Roubada. Ele vive, envergonhado; o Eco o exclui das lições por sete dias, e o Príncipe de Frostfang vira seu inimigo."),
    q_want=("Lay it flat side down, Alpha. I will say Eyvind's name at the cairn.", "Assente com o lado chato para baixo, Alfa. Direi o nome do Eyvind no túmulo."),
    c_want=("Say what he wanted. The Tessera will be Given. The Echo becomes a standing stone, the House has no living Elder, and you head your own blood.",
            "Dizer o que ele queria. A Tessera será Dada. O Eco vira uma pedra erguida, a Casa fica sem Ancião vivo, e você passa a chefiar o seu próprio sangue."),
    take=("The Echo turns, slowly, so that its face is to you, and the snow on the floor goes red at the edges. There, it says. Now nobody can say you came up behind me.",
          "O Eco se vira devagar, de modo que o rosto fique para você, e a neve do chão avermelha nas bordas. Pronto, diz. Agora ninguém pode dizer que você veio por trás."),
    secret=("A fair, says the Echo, and then, for a long moment, nothing. Forty years I have marched on a bargain. Keep it, then, and let me not hear what they would have said. The glass leaves the snow like a breath.",
            "Uma feira, diz o Eco, e depois, por um longo momento, nada. Quarenta anos marchei por uma pechincha. Fique com ela, então, e que eu não ouça o que diriam. O vidro sai da neve como um sopro."),
    want=("The Echo lays a hand flat on the floor, and a small stone rises under it, flat side down. Eyvind, it says. It puts the Tessera in your hand, and the snow stops falling.",
          "O Eco pousa a mão aberta no chão, e uma pedra pequena sobe sob ela, com o lado chato para baixo. Eyvind, diz. Põe a Tessera na sua mão, e a neve para de cair."),
    later=("Take your time. A winter is only a long afternoon.", "Leve o tempo que precisar. Um inverno é só uma tarde comprida."),
))

verdict('moonhowl', 'oona', dict(
    start=("The Hall has lit a ring of lamps on the floor, and the Echo of Oona sits inside it. Three lit, and one that is asking, she says. It is always one that is asking. Answer me, for once, and not the way you would answer a lamp.",
           "O Salão acendeu um anel de lamparinas no chão, e o Eco de Oona está sentado dentro dele. Três acesas, e uma que pergunta, diz. É sempre uma que pergunta. Responda-me, uma vez, e não como se responde a uma lamparina."),
    q_take=("The Tessera is mine. Put out the lamps.", "A Tessera é minha. Apague as lamparinas."),
    c_take=("Strike down your own Elder. The Tessera will be Slain. Your oath is broken for good: the Echo never speaks to you again, and the Hounds will hunt you.",
            "Derrubar a sua própria Anciã. A Tessera será Tomada à Força. O juramento se rompe de vez: o Eco nunca mais lhe fala, e os Cães vão caçar você."),
    q_secret=("Your name is the one thing you never answered. Give me the glass, or I will say it.", "O seu nome é a única coisa a que você nunca respondeu. Dê-me o vidro, ou eu o digo."),
    c_secret=("Use her lost name against her. The Tessera will be Stolen. She lives, answerless; the Echo shuts you out of its lessons for seven days.",
              "Usar o nome perdido dela contra ela. A Tessera será Roubada. Ela vive, sem resposta; o Eco o exclui das lições por sete dias."),
    q_want=("You were called Ysolt. I am answering you.", "Você se chamava Ysolt. Estou lhe respondendo."),
    c_want=("Say the name she lost. The Tessera will be Given. The Echo becomes a lamp, the Moonhowl has no living Elder, and you head your own blood.",
            "Dizer o nome que ela perdeu. A Tessera será Dada. O Eco vira uma lamparina, os Moonhowl ficam sem Anciã viva, e você passa a chefiar o seu próprio sangue."),
    take=("The lamps go out one at a time, from the far side of the ring toward you, as if somebody were walking round to blow them. Yes, the Echo says. That is what a moon does.",
          "As lamparinas se apagam uma a uma, do lado de lá do anel para o seu, como se alguém desse a volta soprando. Sim, diz o Eco. É o que faz uma lua."),
    secret=("The Echo does not look up. Nobody has said that in a hundred years, she says, and you were not even there. She sets the glass on the floor between you, in the ring, where it was always going to go.",
            "O Eco não ergue os olhos. Ninguém diz isso há cem anos, diz, e você nem estava lá. Põe o vidro no chão entre vocês, dentro do anel, onde sempre ia parar."),
    want=("Ysolt, says the Echo, in a voice that has been practising for a century to be steady. The lamps all light at once. She puts the glass in your hand, and answers the one question she never asked.",
          "Ysolt, diz o Eco, numa voz que treinou um século para ser firme. As lamparinas se acendem todas juntas. Ela põe o vidro na sua mão e responde à única pergunta que nunca fez."),
    later=("The moon will come round again. It has no other habit.", "A lua volta. Não tem outro costume."),
))

verdict('bloodmaw', 'dagan', dict(
    start=("The Hall has put a bowl on the floor and a smell of rendered fat in the air, and the Echo of Dagan the Lean sits by it and does not eat. One socket empty, he says, as I am. I can smell what you are made of. Choose, and do not tell me you are not hungry.",
           "O Salão pôs uma tigela no chão e um cheiro de gordura derretida no ar, e o Eco de Dagan o Magro está ao lado e não come. Um encaixe vazio, diz, como eu. Sinto de que você é feito. Escolha, e não me diga que não tem fome."),
    q_take=("The Tessera is mine. Fight me for it.", "A Tessera é minha. Lute comigo por ela."),
    c_take=("Strike down your own Elder. The Tessera will be Slain. Your oath is broken for good: the Echo never speaks to you again, and the Hunt will hunt you.",
            "Derrubar o seu próprio Ancião. A Tessera será Tomada à Força. O juramento se rompe de vez: o Eco nunca mais lhe fala, e a Caçada vai caçar você."),
    q_secret=("You ate the winter's last meat alone. Give me the glass, or the Hunt hears.", "O senhor comeu a última carne sozinho. Dê o vidro, ou a Caçada fica sabendo."),
    c_secret=("Use his hunger against him. The Tessera will be Stolen. He lives, ashamed; the Echo shuts you out of its lessons for seven days, and the Prince of the Ashen Pack becomes your enemy.",
              "Usar a fome dele contra ele. A Tessera será Roubada. Ele vive, envergonhado; o Eco o exclui das lições por sete dias, e o Príncipe da Matilha Cinzenta vira seu inimigo."),
    q_want=("Eat, Dagan. I have brought the first of the meat, and I will hunt the second.", "Coma, Dagan. Trouxe a primeira carne e caço a segunda."),
    c_want=("Say what a famine is owed. The Tessera will be Given. The Echo eats, the Ashen Pack has no living Elder, and you head your own blood.",
            "Dizer o que se deve a uma fome. A Tessera será Dada. O Eco come, a Matilha Cinzenta fica sem Ancião vivo, e você passa a chefiar o seu próprio sangue."),
    take=("The bowl is empty before it hits the floor. Good, says the Echo, and its ribs are a good deal clearer than they were. It is easier to be hungry at somebody.",
          "A tigela está vazia antes de bater no chão. Bom, diz o Eco, e as costelas dele estão bem mais nítidas do que antes. É mais fácil ter fome de alguém."),
    secret=("The Echo does not deny it. The last of it, it says, and I could not tell you now what it tasted of. The glass comes out of his belt as if it had been waiting to be asked.",
            "O Eco não nega. O resto, diz, e hoje não saberia dizer a que tinha gosto. O vidro sai do cinto dele como se esperasse ser pedido."),
    want=("The Echo eats, slowly, all of it, and does not once look up. When it has done, it wipes its mouth and puts the Tessera in your hand. That is what a famine is owed, it says. One mouthful, and somebody watching it go down.",
          "O Eco come, devagar, tudo, sem erguer os olhos nenhuma vez. Quando acaba, limpa a boca e põe a Tessera na sua mão. Isso é o que se deve a uma fome, diz. Um bocado, e alguém olhando descer."),
    later=("I can wait. It is the only thing I have never been bad at.", "Eu espero. É a única coisa que nunca fiz mal."),
))

verdict('thornhide', 'hesper', dict(
    start=("The Hall has put a root through the floor, and the Echo of Hesper stands rooted in it with her eyes shut. There is a socket, she says, without opening them. I have been counting the seasons by it. You have come at the end of one. Choose.",
           "O Salão fez uma raiz atravessar o chão, e o Eco de Hesper está enraizado nela de olhos fechados. Há um encaixe, diz, sem abri-los. Venho contando as estações por ele. Você chegou no fim de uma. Escolha."),
    q_take=("The Tessera is mine. I will bring a flame for it.", "A Tessera é minha. Trarei uma chama para ela."),
    c_take=("Strike down your own Elder. The Tessera will be Slain. Your oath is broken for good: the Echo never speaks to you again, and the Grove will hunt you.",
            "Derrubar a sua própria Anciã. A Tessera será Tomada à Força. O juramento se rompe de vez: o Eco nunca mais lhe fala, e o Bosque vai caçar você."),
    q_secret=("You cannot move. Give me the glass, or I will tell the grove you never could.", "A senhora não pode se mover. Dê-me o vidro, ou conto ao bosque que nunca pôde."),
    c_secret=("Use her rooting against her. The Tessera will be Stolen. She lives, still; the Echo shuts you out of its lessons for seven days.",
              "Usar o enraizamento dela contra ela. A Tessera será Roubada. Ela vive, imóvel; o Eco o exclui das lições por sete dias."),
    q_want=("I have carried you water. Drink, and let the roots rest.", "Trouxe-lhe água. Beba, e deixe as raízes descansarem."),
    c_want=("Say what a tree is owed. The Tessera will be Given. The Echo drinks, the Thornhide has no living Elder, and you head your own blood.",
            "Dizer o que se deve a uma árvore. A Tessera será Dada. O Eco bebe, os Thornhide ficam sem Anciã viva, e você passa a chefiar o seu próprio sangue."),
    take=("The root across the floor tightens, once, like a hand deciding, and then lets go. Fire, says the Echo, with a sort of relief. It is the only honest thing that has ever come to the grove.",
          "A raiz no chão se retesa, uma vez, como uma mão que decide, e então solta. Fogo, diz o Eco, com certo alívio. É a única coisa honesta que já veio ao bosque."),
    secret=("Never could, the Echo says, and a leaf comes off her shoulder and lands, very slowly, on the floor. Take it, then, and tell nobody. A tree that cannot move still prefers to be thought of as patient.",
            "Nunca pude, diz o Eco, e uma folha cai do ombro dela e pousa, muito devagar, no chão. Leve, então, e não conte a ninguém. Uma árvore que não se move ainda prefere ser tida por paciente."),
    want=("The Echo drinks, all of it, through the soles of its feet, and a single new green shoot comes up through the floor beside the root. A tree is owed the rain it did not ask for, it says, and puts the Tessera in your hand.",
          "O Eco bebe, tudo, pelas solas dos pés, e um único broto verde sobe pelo chão ao lado da raiz. Uma árvore merece a chuva que não pediu, diz, e põe a Tessera na sua mão."),
    later=("There is no hurry. I have waited through worse than you.", "Não há pressa. Já esperei por coisa pior que você."),
))

verdict('bjorn', 'bjarnulf', dict(
    start=("The Hall has laid a board down the nave, with a horn on it for each of the four. The Echo of Bjarnulf sits at the head, and one place is empty. A guest! Sit, sit. There is a cup left, and it wants an answer. Choose, and mind the bear.",
           "O Salão estendeu uma mesa pela nave, com um corno para cada um dos quatro. O Eco de Bjarnulf está à cabeceira, e um lugar está vazio. Uma visita! Sente, sente. Sobrou um copo, e ele quer resposta. Escolha, e cuidado com o urso."),
    q_take=("The Tessera is mine. Stand, Jarl.", "A Tessera é minha. De pé, Jarl."),
    c_take=("Strike down your own Elder. The Tessera will be Slain. Your oath is broken for good: the Echo never speaks to you again, and the Hold will hunt you.",
            "Derrubar o seu próprio Ancião. A Tessera será Tomada à Força. O juramento se rompe de vez: o Eco nunca mais lhe fala, e a Fortaleza vai caçar você."),
    q_secret=("Ragnvald is your son, and he does not know. Give me the glass, or I tell him.", "Ragnvald é seu filho, e não sabe. Dê-me o vidro, ou eu conto a ele."),
    c_secret=("Use his son against him. The Tessera will be Stolen. He lives, ashamed; the Echo shuts you out of its lessons for seven days, and the Prince of Bjornheim becomes your enemy.",
              "Usar o filho dele contra ele. A Tessera será Roubada. Ele vive, envergonhado; o Eco o exclui das lições por sete dias, e o Príncipe de Bjornheim vira seu inimigo."),
    q_want=("To the king in his chain: that somebody stands when the first cup rises.", "Ao rei acorrentado: que alguém se levante quando o primeiro copo subir."),
    c_want=("Drink the toast he asked for. The Tessera will be Given. The Echo is a bench with a cup on it, the Bjorn have no living Elder, and you head your own blood.",
            "Beber o brinde que ele pediu. A Tessera será Dada. O Eco vira um banco com um copo, os Bjorn ficam sem Ancião vivo, e você passa a chefiar o seu próprio sangue."),
    take=("The Echo rises, and the board rises with it, all the way down the nave, benches and horns, and every cup on it goes up at once. There, it says, in a voice with no bear in it. Somebody stand for that.",
          "O Eco se ergue, e a mesa se ergue com ele, nave abaixo, bancos e cornos, e todo copo nela sobe de uma vez. Pronto, diz, com uma voz sem urso nenhum. Que alguém se levante por isso."),
    secret=("The Echo sets its horn down with great care, as if it were full. Ragnvald, it says. Slapping the table. It puts the glass on the board and does not look at it again. Do not tell him how I was when he was born.",
            "O Eco pousa o corno com enorme cuidado, como se estivesse cheio. Ragnvald, diz. Batendo na mesa. Põe o vidro na tábua e não olha mais para ele. Não conte a ele como eu estava quando nasceu."),
    want=("The Echo stands, and the benches scrape, four hundred of them, and every one is empty. Somebody stands, it says. It puts the Tessera in your hand, and sits, and for the first time all night the horn in its fist is only a horn.",
          "O Eco se levanta, e os bancos arrastam, quatrocentos, e todos vazios. Alguém se levanta, diz. Põe a Tessera na sua mão, e senta, e pela primeira vez a noite toda o corno na mão dele é só um corno."),
    later=("Take your time. The bear is patient, and so is the beer.", "Leve o tempo que precisar. O urso é paciente, e a cerveja também."),
))

# ================================================================ the hunters (Phase 6)

verdict('dawn', 'aldric', dict(
    start=("The Hall has lit the nave of the Dawn from end to end, and the Echo of Grandmaster Aldric stands at the pulpit with a ledger shut under one hand. There is a socket left, he says. Article Six: a challenge to the Grandmaster is heard before it is answered. I am hearing it. Choose.",
           "O Salão acendeu a nave da Aurora de ponta a ponta, e o Eco do Grão-Mestre Aldric está no púlpito com um livro fechado sob a mão. Resta um encaixe, diz. Artigo Sexto: o desafio ao Grão-Mestre é ouvido antes de respondido. Estou ouvindo. Escolha."),
    q_take=("The Tessera is mine. Draw, Grandmaster.", "A Tessera é minha. Saque, Grão-Mestre."),
    c_take=("Strike down your own Grandmaster. The Tessera will be Slain. Your oath is broken for good: the Echo never speaks to you again, and the Order will hunt you.",
            "Derrubar o seu próprio Grão-Mestre. A Tessera será Tomada à Força. O juramento se rompe de vez: o Eco nunca mais lhe fala, e a Ordem vai caçar você."),
    q_secret=("You do not believe at the third hour. Hand it over, or the chapter hears it.", "Você não acredita na terceira hora. Entregue, ou o capítulo fica sabendo."),
    c_secret=("Use his doubt against him. The Tessera will be Stolen. He lives, ashamed; the Echo shuts you out of its lessons for seven days, and the Dawn Order becomes your enemy.",
              "Usar a dúvida dele contra ele. A Tessera será Roubada. Ele vive, envergonhado; o Eco o exclui das lições por sete dias, e a Ordem da Aurora vira sua inimiga."),
    q_want=("I read the warrant twice, Grandmaster. The line that was wrong was the word 'night'.", "Li o mandado duas vezes, Grão-Mestre. A linha errada era a palavra 'noite'."),
    c_want=("Say which line was wrong. The Tessera will be Given. The Echo becomes a portrait, the House has no living Elder, and you head your own blood.",
            "Dizer qual linha estava errada. A Tessera será Dada. O Eco vira um retrato, a Casa fica sem Ancião vivo, e você passa a chefiar o seu próprio sangue."),
    take=("The Echo draws, and for the first time in four hundred and thirty-nine sentences it does not read the thing twice. No, it says, to nobody. Once is enough, when it is the right once. Then the nave goes white.",
          "O Eco saca, e pela primeira vez em quatrocentas e trinta e nove sentenças não lê a coisa duas vezes. Não, diz, a ninguém. Uma vez basta, quando é a vez certa. Então a nave fica branca."),
    secret=("Ah, says the Echo. The third hour. I had thought that one was only mine. It opens the ledger at the broken spine and the glass lies in it like a pressed flower, and it lets you take it without reading what you have done.",
            "Ah, diz o Eco. A terceira hora. Eu achava que essa era só minha. Abre o livro na lombada partida e o vidro está nele como uma flor prensada, e o deixa tomá-lo sem ler o que você fez."),
    want=("The Echo reads the warrant aloud, once, and stops at the word. Night, it says. She walked at night because she baked for the watch. It puts the Tessera in your hand, and above the pulpit one candle that was never lit is burning.",
          "O Eco lê o mandado em voz alta, uma vez, e para na palavra. Noite, diz. Andava de noite porque fazia o pão da ronda. Põe a Tessera na sua mão, e sobre o púlpito arde uma vela que nunca foi acesa."),
    later=("Take your time. A sentence read twice is never wasted.", "Leve o tempo que precisar. Uma sentença lida duas vezes nunca é perdida."),
))

verdict('gunwarden', 'dorcas', dict(
    start=("The Hall has put a rail across the nave, and the Echo of Marshal Dorcas Reed sits on it with a rifle across her knees and her hat low. Got one socket left, she says, without looking up. I'd as soon do this slow, and right. Choose.",
           "O Salão pôs um parapeito atravessando a nave, e o Eco da Marechal Dorcas Reed está sentado nele com um rifle nos joelhos e o chapéu baixo. Sobrou um encaixe, diz, sem olhar para cima. Prefiro fazer isto devagar, e certo. Escolha."),
    q_take=("The Tessera is mine. Stand up, Marshal.", "A Tessera é minha. Levante-se, Marechal."),
    c_take=("Strike down your own Marshal. The Tessera will be Slain. Your oath is broken for good: the Echo never speaks to you again, and the Gunwardens will hunt you.",
            "Derrubar a sua própria Marechal. A Tessera será Tomada à Força. O juramento se rompe de vez: o Eco nunca mais lhe fala, e os Gunwardens vão caçar você."),
    q_secret=("I know who leaves the wildflowers. Hand it over, or the board hears.", "Sei quem deixa as flores silvestres. Entregue, ou o quadro fica sabendo."),
    c_secret=("Use Annie against her. The Tessera will be Stolen. She lives, ashamed; the Echo shuts you out of its lessons for seven days, and the Gunwardens become your enemy.",
              "Usar a Annie contra ela. A Tessera será Roubada. Ela vive, envergonhada; o Eco o exclui das lições por sete dias, e os Gunwardens viram seus inimigos."),
    q_want=("I will stand the watch after you, Marshal, and I will not fire until you say.", "Faço a ronda depois da senhora, Marechal, e não atiro até a senhora mandar."),
    c_want=("Say what she was owed. The Tessera will be Given. The Echo becomes a portrait, the House has no living Elder, and you head your own blood.",
            "Dizer o que lhe era devido. A Tessera será Dada. O Eco vira um retrato, a Casa fica sem Ancião vivo, e você passa a chefiar o seu próprio sangue."),
    take=("The Echo works the lever and does not raise the rifle. Well, it says. That's a clean one. Make it count, mister. Then there is a sound like a very long breath, and it is done.",
          "O Eco aciona a alavanca e não ergue o rifle. Pois, diz. Esse é limpo. Faça valer, hein. Então há um som como um fôlego muito longo, e acabou."),
    secret=("Annie, says the Echo, and for a long moment it does not breathe. All right. That is the only thing you could have done that I'd have forgiven myself for. The glass comes off the chain with a snap, and the silver ball does not swing.",
            "Annie, diz o Eco, e por um longo momento não respira. Muito bem. É a única coisa que você podia ter feito que eu me perdoaria. O vidro sai da corrente com um estalo, e a bola de prata não balança."),
    want=("The Echo takes off her hat and sets it on the rail. Not until she says, it says. It puts the Tessera in your hand, and for the first time in thirty-one years the rail is empty of anyone watching the road.",
          "O Eco tira o chapéu e o põe no parapeito. Não até ela mandar, diz. Põe a Tessera na sua mão, e pela primeira vez em trinta e um anos o parapeito está sem ninguém vigiando a estrada."),
    later=("Take your time. I've got all the dusk there is.", "Leve o tempo que precisar. Tenho todo o crepúsculo que existe."),
))

verdict('arcanum', 'quell', dict(
    start=("The Hall has turned the nave into a lecture room, and the Echo of Magister Quell stands at a blackboard on which three rings are drawn, one inside another. Ah, he says. The final examination. There is one socket, and one question, and I shall mark it fairly. Choose.",
           "O Salão transformou a nave numa sala de aula, e o Eco do Magister Quell está diante de um quadro-negro onde três anéis estão desenhados, um dentro do outro. Ah, diz. O exame final. Há um encaixe, e uma pergunta, e vou corrigi-la com justiça. Escolha."),
    q_take=("The Tessera is mine. Lecture over, Magister.", "A Tessera é minha. Fim da aula, Magister."),
    c_take=("Strike down your own Magister. The Tessera will be Slain. Your oath is broken for good: the Echo never speaks to you again, and the Arcanum will hunt you.",
            "Derrubar o seu próprio Magister. A Tessera será Tomada à Força. O juramento se rompe de vez: o Eco nunca mais lhe fala, e o Arcanum vai caçar você."),
    q_secret=("There is a name in a book in a library. Hand over the Tessera, or I read it.", "Há um nome num livro numa biblioteca. Entregue a Tessera, ou eu o leio."),
    c_secret=("Use his hidden name against him. The Tessera will be Stolen. He lives, kneeling; the Echo shuts you out of its lessons for seven days, and the Arcanum becomes your enemy.",
              "Usar o nome escondido dele contra ele. A Tessera será Roubada. Ele vive, ajoelhado; o Eco o exclui das lições por sete dias, e o Arcanum vira seu inimigo."),
    q_want=("I have a question you cannot answer, Magister. I will stay to hear it fail.", "Tenho uma pergunta sem resposta, Magister. Fico para ouvi-la falhar."),
    c_want=("Say what a teacher is owed. The Tessera will be Given. The Echo becomes a portrait, the House has no living Elder, and you head your own blood.",
            "Dizer o que se deve a um professor. A Tessera será Dada. O Eco vira um retrato, a Casa fica sem Ancião vivo, e você passa a chefiar o seu próprio sangue."),
    take=("The three rings on the board turn once, out of step, and stop. Incorrect, says the Echo, quite gently, and writes the answer under them. But the method was sound. [A footnote: it always was.] The chalk breaks.",
          "Os três anéis do quadro giram uma vez, fora de compasso, e param. Incorreto, diz o Eco, com muita delicadeza, e escreve a resposta embaixo. Mas o método estava sólido. [Nota de rodapé: sempre esteve.] O giz quebra."),
    secret=("A name, says the Echo, and the rings stop dead. In a library. Which? No. Do not tell me; I shall find it at the end of the term. It kneels, with enormous dignity, and the glass lies in the margin where it was always going to be.",
            "Um nome, diz o Eco, e os anéis param de vez. Numa biblioteca. Qual? Não. Não me diga; eu o acharei no fim do semestre. Ajoelha-se, com enorme dignidade, e o vidro está na margem onde sempre ia estar."),
    want=("The Echo looks at the question on the board for a very long time. Remarkable, it says, and then, quietly, I have no answer. It puts the Tessera in your hand, and the three rings on the board are at last in step.",
          "O Eco olha a pergunta no quadro por muito tempo. Notável, diz, e então, baixinho, não tenho resposta. Põe a Tessera na sua mão, e os três anéis do quadro estão enfim em compasso."),
    later=("Take your time. It is the one thing I can give a student without a citation.", "Leve o tempo que precisar. É a única coisa que posso dar a um aluno sem citação."),
))

verdict('nightblade', 'lamb', dict(
    start=("The Hall has put a small table in the nave with two chairs and a dish of potatoes, and the Echo of Mister Lamb sits at it in his cap, pouring tea. Do sit, he says. One socket left, and I do so hate to leave the washing-up. Choose.",
           "O Salão pôs uma mesinha na nave com duas cadeiras e uma travessa de batatas, e o Eco do Senhor Lamb está sentado a ela, de boné, servindo chá. Sente-se, diz. Resta um encaixe, e detesto deixar a louça por lavar. Escolha."),
    q_take=("The Tessera is mine. Put down the teapot, Mister Lamb.", "A Tessera é minha. Largue o bule, Senhor Lamb."),
    c_take=("Strike down your own Mister Lamb. The Tessera will be Slain. Your oath is broken for good: the Echo never speaks to you again, and the Nightblades will hunt you.",
            "Derrubar o seu próprio Senhor Lamb. A Tessera será Tomada à Força. O juramento se rompe de vez: o Eco nunca mais lhe fala, e os Nightblades vão caçá-lo."),
    q_secret=("You whistled on the way home. Hand it over, or the guild hears.", "O senhor assobiou a caminho de casa. Entregue, ou a guilda fica sabendo."),
    c_secret=("Use the whistling against him. The Tessera will be Stolen. He lives, ashamed; the Echo shuts you out of its lessons for seven days, and the Nightblades become your enemy.",
              "Usar o assobio contra ele. A Tessera será Roubada. Ele vive, envergonhado; o Eco o exclui das lições por sete dias, e os Nightblades viram seus inimigos."),
    q_want=("I will whistle back, Mister Lamb, and tell you when it stops being a tune.", "Eu assobio de volta, Senhor Lamb, e aviso quando deixar de ser uma melodia."),
    c_want=("Say what a man like him is owed. The Tessera will be Given. The Echo becomes a portrait, the House has no living Elder, and you head your own blood.",
            "Dizer o que se deve a um homem como ele. A Tessera será Dada. O Eco vira um retrato, a Casa fica sem Ancião vivo, e você passa a chefiar o seu próprio sangue."),
    take=("The Echo does not look up. Very quick, it says. You'll want to put your hand over the tea. It gets everywhere. There is the smallest sound, a single high note, like a whistle very far away, and then the table is only a table.",
          "O Eco não ergue os olhos. Muito rápido, diz. Ponha a mão sobre o chá. Espirra em tudo. Há o menor dos sons, uma única nota aguda, como um apito muito distante, e então a mesa é só uma mesa."),
    secret=("A few bars, says the Echo, and it smiles, a perfectly ordinary smile. That is the most useful thing anyone has ever held over me. Do keep it somewhere safe. The glass comes from under the whistle without a sound.",
            "Alguns compassos, diz o Eco, e sorri, um sorriso perfeitamente comum. É a coisa mais útil que alguém já usou contra mim. Guarde-a em lugar seguro. O vidro sai de sob o apito sem um som."),
    want=("The Echo takes the whistle off its cord and sets it on the table between you. Back, it says, whenever you hear it. It puts the Tessera in your hand, and passes you the potatoes without being asked.",
          "O Eco tira o apito do cordão e o pousa na mesa entre vocês. De volta, diz, sempre que o ouvir. Põe a Tessera na sua mão, e lhe passa as batatas sem ser pedido."),
    later=("Take your time. The kettle's on, and so, I think, is the whole of the afternoon.", "Leve o tempo que precisar. A chaleira está no fogo, e a tarde inteira, creio, também."),
))


# Gated choices: every scene shows at least one locked reply (docs/DIALOGUE.md). Appended, so option numbers above never move.
from dialogue_lib import N as _N, O as _O, T as _T  # noqa: E402


def _gate(sid, node, text, go, cond, why, do=(), weight='minor', reply=None, leave=None):
    nodes = next(s for s in SCENES if s['id'] == sid)['nodes']
    if leave:  # the node was an ending: it now waits for a last word
        nodes[node]['end'] = False
        nodes[node]['options'].append(_O(_T(leave), 'end'))
    if reply:
        nodes[go] = _N(_T(reply), end=True)
    nodes[node]['options'].append(_O(_T(text), go, if_=[cond], do=list(do), weight=weight, show=True, why=_T(why)))


_gate('oath_vesper_verdict', 'later', ('Before I go: would you hang it, if I chose otherwise?', 'Antes de ir: a senhora penduraria, se eu escolhesse outra coisa?'),
      'asked', 'level>=40', ('[Blood Level 40] you have not lived enough of it', '[Nível de Sangue 40] ainda falta viver mais disso'),
      reply=('I do not know. Four hundred years of hanging faces, and that is the first one I would have to look at.', 'Não sei. Quatrocentos anos pendurando rostos, e esse é o primeiro para o qual eu teria de olhar.'),
      leave=('Until then.', 'Até lá.'))
_gate('oath_strigoi_verdict', 'later', ('Before I go: who is minding the bakery tonight?', 'Antes de ir: quem está cuidando da padaria esta noite?'),
      'asked', 'level>=40', ('[Blood Level 40] you have not lived enough of it', '[Nível de Sangue 40] ainda falta viver mais disso'),
      reply=('Nobody. I am here, am I not. Do not be long about your choosing, the back door sticks.', 'Ninguém. Estou aqui, não estou. Não demora na escolha, que a porta dos fundos emperra.'),
      leave=('Until then.', 'Até lá.'))
_gate('oath_lilin_verdict', 'later', ('Before I go: are you afraid of the last word?', 'Antes de ir: a senhora tem medo da última palavra?'),
      'asked', 'level>=40', ('[Blood Level 40] you have not lived enough of it', '[Nível de Sangue 40] ainda falta viver mais disso'),
      reply=('Of course. A finished sentence can be answered, and then what would I do with the evenings?', 'Claro. Frase terminada pode receber resposta, e então o que eu faria das noites?'),
      leave=('Until then.', 'Até lá.'))
_gate('oath_draugr_verdict', 'later', ('Before I go: did the girl like the horse?', 'Antes de ir: a menina gostava do cavalo?'),
      'asked', 'level>=40', ('[Blood Level 40] you have not lived enough of it', '[Nível de Sangue 40] ainda falta viver mais disso'),
      reply=('She had no breath to say. She held its nose. Leave the bench now; that is not on the docket.', 'Não tinha fôlego para dizer. Segurou o focinho dele. Saia do banco agora; isso não está no registro.'),
      leave=('Until then.', 'Até lá.'))
_gate('oath_frost_verdict', 'later', ('Before I go: would Eyvind have waited for me?', 'Antes de ir: o Eyvind teria me esperado?'),
      'asked', 'level>=40', ('[Blood Level 40] you have not lived enough of it', '[Nível de Sangue 40] ainda falta viver mais disso'),
      reply=('He waited for everybody. It is why he was last at every table and first on the hill.', 'Esperava todo mundo. Por isso era o último em toda mesa e foi o primeiro no morro.'),
      leave=('Until then.', 'Até lá.'))
_gate('oath_moonhowl_verdict', 'later', ('Before I go: is it quieter in there tonight?', 'Antes de ir: aí dentro está mais quieto esta noite?'),
      'asked', 'level>=40', ('[Blood Level 40] you have not lived enough of it', '[Nível de Sangue 40] ainda falta viver mais disso'),
      reply=('A little. They are all leaning forward. So is someone at the back, and I cannot hear her breathe.', 'Um pouco. Estão todos inclinados para ouvir. Alguém lá no fundo também, e não a escuto respirar.'),
      leave=('Until then.', 'Até lá.'))
_gate('oath_bloodmaw_verdict', 'later', ('Before I go: will you eat, when this is over?', 'Antes de ir: o senhor vai comer quando isto acabar?'),
      'asked', 'level>=40', ('[Blood Level 40] you have not lived enough of it', '[Nível de Sangue 40] ainda falta viver mais disso'),
      reply=('When it is over the right way. I have the bowl ready. I have had it ready a long time.', 'Quando acabar do jeito certo. A tigela está pronta. Está pronta faz muito tempo.'),
      leave=('Until then.', 'Até lá.'))
_gate('oath_thornhide_verdict', 'later', ('Before I go: what would you have me plant?', 'Antes de ir: o que a senhora quer que eu plante?'),
      'asked', 'level>=40', ('[Blood Level 40] you have not lived enough of it', '[Nível de Sangue 40] ainda falta viver mais disso'),
      reply=('Whatever you can bring yourself to water afterward. After this night that may not be much.', 'O que você aguentar regar depois. Depois desta noite, talvez não seja muito.'),
      leave=('Until then.', 'Até lá.'))
_gate('oath_bjorn_verdict', 'later', ('Before I go: does Ragnvald know I am here?', 'Antes de ir: o Ragnvald sabe que estou aqui?'),
      'asked', 'level>=40', ('[Blood Level 40] you have not lived enough of it', '[Nível de Sangue 40] ainda falta viver mais disso'),
      reply=('He heard you on the stair. He has not slept, and he has not picked up the axe. Be quick for his sake.', 'Ouviu você na escada. Não dormiu e não pegou o machado. Ande logo, por ele.'),
      leave=('Until then.', 'Até lá.'))
_gate('oath_dawn_verdict', 'later', ('Before I go: did you read this sentence twice?', 'Antes de ir: o senhor leu esta sentença duas vezes?'),
      'asked', 'level>=40', ('[Blood Level 40] you have not lived enough of it', '[Nível de Sangue 40] ainda falta viver mais disso'),
      reply=('Three times. It comes out the same, and it is mine, and I will not ask you to read it for me.', 'Três vezes. Dá sempre o mesmo, é a minha, e não vou pedir que você a leia por mim.'),
      leave=('Until then.', 'Até lá.'))
_gate('oath_gunwarden_verdict', 'later', ('Before I go: would you shoot, standing where I am?', 'Antes de ir: a senhora atiraria, no meu lugar?'),
      'asked', 'level>=40', ('[Blood Level 40] you have not lived enough of it', '[Nível de Sangue 40] ainda falta viver mais disso'),
      reply=("I'd wait till I was sure what I was looking at. Then I'd find out I'd been sure for a long while.", 'Esperava até ter certeza do que estava vendo. Aí descobria que já tinha certeza fazia tempo.'),
      leave=('Until then.', 'Até lá.'))
_gate('oath_arcanum_verdict', 'later', ('Before I go: do you want the name said at all?', 'Antes de ir: o senhor quer mesmo que o nome seja dito?'),
      'asked', 'level>=40', ('[Blood Level 40] you have not lived enough of it', '[Nível de Sangue 40] ainda falta viver mais disso'),
      reply=('A superb question, and I have no footnote for it. Ask me and I say yes. Watch my hands.', 'Pergunta soberba, para a qual não tenho nota de rodapé. Se perguntar, digo que sim. Repare nas minhas mãos.'),
      leave=('Until then.', 'Até lá.'))
_gate('oath_nightblade_verdict', 'later', ('Before I go: have you had your dinner with me yet?', 'Antes de ir: o senhor já jantou comigo o bastante?'),
      'asked', 'level>=40', ('[Blood Level 40] you have not lived enough of it', '[Nível de Sangue 40] ainda falta viver mais disso'),
      reply=("Several. You passed the potatoes nicely. That's the trouble, isn't it, for both of us.", 'Várias vezes. Você passou as batatas com muita educação. Esse é o problema, não é, para os dois.'),
      leave=('Until then.', 'Até lá.'))
