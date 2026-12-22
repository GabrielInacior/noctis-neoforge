"""The Hollow Seraph, the final trial: liturgy and void. It reads the player's life back as an office for the dead."""
from dialogue_lib import S, N, O, T


def t(en, pt):
    return T((en, pt))


SCENES = []
CAST = {
    'seraph': ('The Hollow Seraph', 'none', 'speaks in versicle and response to a choir loft nobody is standing in; the last servant of an office whose master left'),
    'seraph_echo': ('The response', 'none', 'the answering half of the liturgy, still in the stones after the Seraph falls; has waited an age to say one line of its own'),
}
FLAGS = {
    'seraph_confessed': 'The player owned the murdered witness before the Seraph.',
    'seraph_claimed_mercy': 'The player pleaded their mercies before the Seraph.',
    'seraph_claimed_crown': 'The player pleaded their victory and their oath, without apology, before the Seraph.',
    'seraph_offered_service': 'The player offered to take over the office of the Seraph in exchange for peace.',
    'seraph_throne_lit': 'At the end of the mod the player lit the empty throne and took the office of judgement.',
    'seraph_throne_empty': 'At the end of the mod the player left the empty throne empty and the living unjudged.',
    'seraph_throne_shut': 'At the end of the mod the player shut heaven like a house after a death.',
    'seraph_amen': 'The player gave the last Amen for the Seraph on the way out.',
}
RIPPLES = {}
RUMOURS = {
    'seraph_new_office': ("Men who have done wicked things say they have begun to feel watched by somebody in particular.", "Homens que fizeram maldades dizem que começaram a se sentir vigiados por alguém em particular."),
    'seraph_unjudged': ("The priest went up to say the office for the dead and came down saying there is nobody to say it to. He did not seem unhappy.", "O padre subiu para rezar o ofício dos mortos e desceu dizendo que não há a quem rezar. Não parecia infeliz."),
    'seraph_shut': ("Church bells from here to the sea rang once in the night with nobody at the ropes, and have not sounded right since.", "Os sinos daqui até o mar tocaram uma vez de noite, sem ninguém nas cordas, e desde então soam errado."),
}

SCENES.append(S('seraph_pre', 'seraph', {
    'start': N(t("Versicle: who is this that comes up to the gate, with three kings on their hands? Response: there is no response; the choir has been empty for an age. So thou must say it thyself.",
                 "Versículo: quem é esse que sobe até o portão, com três reis nas mãos? Responsório: não há responsório; o coro está vazio há uma era. Terás, pois, de dizê-lo tu."), [
        O(t("I am the one who will still be standing at the end of your psalm.", "Sou quem ainda estará de pé quando o teu salmo acabar."), 'crowned', do=['flag:seraph_claimed_crown', 'conscience:+1'], weight='major'),
        O(t("I am only what I did. Read it.", "Sou só aquilo que fiz. Pode ler."), 'office'),
        O(t("[The witness] Begin with the one I killed for seeing me.", "[A testemunha] Comece por quem eu matei por ter me visto."), 'witness', if_=['flag:murdered_witness'], show=True,
          why=t("[Witness] that blood is not on your hands", "[Testemunha] esse sangue não está nas suas mãos")),
        O(t("I will take your office, if you will lay down your lances.", "Fico com o teu ofício, se depuseres as lanças."), 'bargain', do=['flag:seraph_offered_service'], weight='major'),
    ]),
    'office': N(t("First lesson, from the book of thy days. Here are the doors thou didst break and the doors thou didst hold open, and they are written in the same hand. What wilt thou plead?",
                  "Primeira lição, do livro dos teus dias. Aqui estão as portas que arrombaste e as portas que seguraste abertas, e estão escritas com a mesma letra. Que alegas?"), [
        O(t("[Your enemy lives] I had my enemy under the knife, and I let them rise.", "[Seu inimigo vive] Tive meu inimigo sob a faca, e deixei que se levantasse."), 'mercy', if_=['flag:spared_nemesis'], show=True,
          why=t("[Mercy] you never spared the one who hunted you", "[Misericórdia] você nunca poupou quem o caçava")),
        O(t("[Law of mercy] I gave the wolves a law that lets the weak live.", "[Lei da clemência] Dei aos lobos uma lei que deixa o fraco viver."), 'mercy', if_=['flag:wolf_ending_mercy'], show=True,
          why=t("[Pack] that is not how you left the wolves", "[Matilha] não foi assim que você deixou os lobos")),
        O(t("[Throne] I took a throne from a monster and sat in it.", "[Trono] Tomei o trono de um monstro e me sentei nele."), 'crowned', if_=['flag:vamp_ending_throne'], show=True,
          why=t("[House] you never took the Prince's chair", "[Casa] você nunca tomou a cadeira do Príncipe")),
        O(t("I plead nothing.", "Não alego nada."), 'fight', do=['conscience:-1']),
    ]),
    'witness': N(t("Second nocturn. They had bread in the oven and a cough they meant to see about, and the bread burned for an hour before anyone came. Thou art the only one living who is obliged to know that.",
                   "Segundo noturno. Havia pão no forno e uma tosse de que pretendia cuidar, e o pão queimou por uma hora antes que alguém chegasse. Você é a única pessoa viva que tem a obrigação de saber disso."), [
        O(t("Then I know it. I will go on knowing it.", "Então sei. E vou continuar sabendo."), 'fight', do=['flag:seraph_confessed', 'conscience:-3'], weight='major'),
        O(t("I would do it again.", "Eu faria de novo."), 'fight', do=['conscience:+3', 'grudge:+5'], weight='major'),
    ]),
    'mercy': N(t("It is written. I have searched the whole page for what it profited thee, and I find nothing; that is how the recording angels know a mercy from a purchase.",
                 "Está escrito. Procurei na página inteira o que ganhaste com isso, e não encontro nada; é assim que os anjos escrivães distinguem a misericórdia da compra."), [
        O(t("Then count it, and let us begin.", "Então ponha na conta, e vamos começar."), 'fight', do=['flag:seraph_claimed_mercy', 'give:noctis:spirit_pearl*3']),
    ]),
    'crowned': N(t("So said the morning star, on the stair, with his boots already on the second step. It is a very old antiphon, and everyone sings it beautifully once.",
                   "Assim disse a estrela da manhã, na escada, com as botas já no segundo degrau. É uma antífona muito antiga, e todos a cantam lindamente uma vez."), [
        O(t("Then listen. I sing it well.", "Então escuta. Eu canto bem."), 'fight', do=['conscience:+1']),
    ]),
    'bargain': N(t("It cannot be handed down. It can only be picked up off the floor beside the last one who held it. Come, then, and see that there is a floor.",
                   "Não se passa de mão em mão. Só se apanha do chão, ao lado do último que o segurou. Vem, então, e providencia que haja um chão."), end=True),
    'fight': N(t("Let us pray.",
                 "Oremos."), end=True),
}, tags=['char:seraph', 'kind:boss', 'boss:seraph', 'phase:pre', 'trigger:boss_pre']))

SCENES.append(S('seraph_post', 'seraph', {
    'start': N(t("Versicle: it is finished. I have waited to say that since He rose from that chair to see about a noise, and did not come back.",
                 "Versículo: está consumado. Espero para dizer isso desde que Ele se levantou daquela cadeira para ver que barulho era, e não voltou."), [
        O(t("Then who have you been judging for?", "Então em nome de quem você julgava?"), 'void'),
        O(t("Response: rest.", "Responsório: descansa."), 'throne', do=['conscience:-1']),
        O(t("[You told the truth] You read my book. Was there one good line in it?", "[Você disse a verdade] Você leu o meu livro. Havia uma linha boa nele?"), 'line', if_=['flag:told_truth'], show=True,
          why=t("[Truth] you lied when it would have cost you not to", "[Verdade] você mentiu quando dizer a verdade ia custar")),
    ]),
    'void': N(t("For nobody. I said the office to an empty chair every night for longer than there have been nights, because if I stopped then it would be true that He was gone.",
                "De ninguém. Rezei o ofício para uma cadeira vazia todas as noites, por mais tempo do que existem noites, porque se eu parasse passaria a ser verdade que Ele tinha ido embora."), [
        O(t("Show me the chair.", "Mostre-me a cadeira."), 'throne'),
    ]),
    'line': N(t("One. Somebody asked thee a question whose true answer would ruin thee, and thou didst give it, on an ordinary day, with no angel watching. I read that page more often than I ought.",
                "Uma. Alguém te fez uma pergunta cuja resposta verdadeira te arruinaria, e tu a deste, num dia qualquer, sem anjo nenhum olhando. Eu relia essa página mais do que devia."), [
        O(t("Show me the chair.", "Mostre-me a cadeira."), 'throne', do=['conscience:-1', 'give:noctis:seraph_feather*2']),
    ]),
    'throne': N(t("It is behind me, and it is only a chair; the left arm is worn where a hand used to rest. My legacy is that it is thine to dispose of, and my curse is exactly the same.",
                  "Está atrás de mim, e é só uma cadeira; o braço esquerdo está gasto onde uma mão costumava descansar. O meu legado é que cabe a ti decidir o que se faz dela, e a minha maldição é exatamente a mesma."), [
        O(t("Sit. Somebody has to weigh what is done in the dark.", "Sentar. Alguém precisa pesar o que se faz no escuro."), 'lit', do=['flag:seraph_throne_lit', 'conscience:+2', 'give:noctis:primordial_core*1', 'rumour:seraph_new_office'], weight='defining',
          confirm=t("You will become the judge of every soul you once stood beside, friend and enemy alike. This cannot be undone.", "Você vai se tornar juiz de cada alma ao lado da qual um dia esteve, amiga ou inimiga. Isso não pode ser desfeito.")),
        O(t("Leave it empty. They can be good with nobody watching.", "Deixá-la vazia. Eles que sejam bons sem ninguém olhando."), 'empty', do=['flag:seraph_throne_empty', 'conscience:-3', 'give:noctis:seraph_feather*3', 'rumour:seraph_unjudged'], weight='major'),
        O(t("Cover it with a sheet and bar the gate behind me.", "Cobri-la com um lençol e trancar o portão ao sair."), 'shut', do=['flag:seraph_throne_shut', 'give:noctis:eclipse_shard*4', 'rumour:seraph_shut'], weight='major'),
    ]),
    'lit': N(t("Then learn the first thing about the office, which nobody told me. Thou wilt want very badly for one of them to be innocent.",
               "Aprende, pois, a primeira coisa do ofício, a que ninguém me ensinou. Hás de querer muitíssimo que um deles seja inocente."), end=True),
    'empty': N(t("With nobody watching. All these ages, and it never once occurred to me to find out whether they would.",
                 "Sem ninguém olhando. Tantas eras, e nunca me ocorreu descobrir se seriam."), end=True),
    'shut': N(t("Gently with the sheet. It is what one does for a father.",
                "Com cuidado, o lençol. É o que se faz por um pai."), end=True),
}, tags=['char:seraph', 'kind:boss', 'boss:seraph', 'phase:post', 'needs:flag:boss_seraph_slain', 'trigger:boss_post']))

SCENES.append(S('seraph_leave', 'seraph_echo', {
    'start': N(t("I was the other half. Every verse it ever sang, I answered from the stones, and tonight it sang one and no answer was written. Wilt thou stay a moment, while I think of something?",
                 "Eu era a outra metade. A cada verso que ele cantou, eu respondia das pedras, e esta noite ele cantou um para o qual não havia resposta escrita. Ficas um instante, enquanto penso em alguma coisa?"), [
        O(t("Say Amen. It is enough.", "Diga amém. Basta."), 'amen', do=['flag:seraph_amen', 'conscience:-1']),
        O(t("Say nothing. It is over.", "Não diga nada. Acabou."), 'silence', do=['conscience:+1']),
        O(t("[You left the chair empty] Say whatever you like. Nobody is checking.", "[A cadeira ficou vazia] Diga o que quiser. Ninguém está conferindo."), 'free', if_=['flag:seraph_throne_empty'], show=True,
          why=t("[The chair] somebody or something still has charge of the words", "[A cadeira] alguém, ou alguma coisa, ainda manda nas palavras")),
    ]),
    'amen': N(t("Amen. Oh, it is shorter than I remembered; I had thought it would take longer to end the world's oldest sentence.",
                "Amém. Ah, é mais curto do que eu lembrava; achei que levaria mais tempo para terminar a frase mais velha do mundo."), end=True),
    'silence': N(t("Then I will keep the rest. Thou wilt hear it in churches, in that moment after the last word, before anybody coughs.",
                   "Então fico com a pausa. Hás de me ouvir nas igrejas, naquele instante depois da última palavra, antes que alguém tussa."), end=True),
    'free': N(t("Whatever I like. Then the response is this: it was a lovely morning, the first one, and somebody should have said so at the time.",
                "O que eu quiser. Então o responsório é este: estava uma manhã linda, a primeira de todas, e alguém devia ter dito isso na hora."), [
        O(t("It is said now.", "Agora está dito."), 'end', do=['give:noctis:seraph_feather*1']),
    ]),
}, tags=['char:seraph_echo', 'kind:boss', 'boss:seraph', 'phase:leave', 'needs:flag:boss_seraph_slain', 'trigger:boss_post']))
