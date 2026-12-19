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
