"""Nyx, Shepherd of the Void: she loves her Hollow Choir. Taunt, last words, and the singer who lost the tune."""
from dialogue_lib import S, N, O, T


def t(en, pt):
    return T((en, pt))


SCENES = []
CAST = {
    'nyx': ('Nyx, Shepherd of the Void', 'none', 'speaks like a night nurse on a full ward; gathered everyone who ever fell out of the world and sings them to sleep'),
    'nyx_alto': ('The second alto of the Hollow Choir', 'none', 'a soul left without a part to sing; polite, lost, was a schoolmistress before the fall'),
}
FLAGS = {
    'nyx_heard_choir': 'The player stood still and heard the Hollow Choir sing before fighting Nyx.',
    'nyx_offered_self': 'The player offered themselves to the fold of Nyx in exchange for the Void Eye.',
    'nyx_promised_flock': 'The player promised Nyx that the Choir would not be left alone in the dark.',
    'nyx_flock_released': 'At the death of Nyx the player let the Choir fall silent and go.',
    'nyx_flock_kept': 'At the death of Nyx the player took up her crook and keeps the Choir.',
    'nyx_flock_sold': 'At the death of Nyx the player broke the Choir up for what its souls were worth.',
    'nyx_alto_walked': 'The player walked the second alto of the Choir to the edge of the island.',
}
RIPPLES = {}
RUMOURS = {
    'nyx_choir_sold': ("There are pearls on the market that hum if you hold them to your ear. Do not ask where the dealer got them.", "Há pérolas à venda que cantarolam se você as encosta no ouvido. Não pergunte onde o vendedor as arranjou."),
}

SCENES.append(S('nyx_pre', 'nyx', {
    'start': N(t("Softly, softly, they have only just gone down. Every one of them fell out of the world alone, love, do you know how long it took me to find them all? Now. What is it you need that is worth waking them?",
                 "Devagar, devagar, acabaram de pegar no sono. Cada um deles caiu do mundo sozinho, meu bem, sabe quanto tempo levei para achar todos? Agora. Do que você precisa que valha acordá-los?"), [
        O(t("Your eye, for my key. I am strong enough to take it.", "O seu olho, para a minha chave. Tenho força para tomá-lo."), 'pride', weight='minor'),
        O(t("Let me hear them first.", "Deixe-me ouvi-los primeiro."), 'choir', do=['flag:nyx_heard_choir', 'conscience:-1'], weight='minor'),
        O(t("A trade: the eye now, and me in your flock when I die.", "Uma troca: o olho agora, e eu no seu rebanho quando eu morrer."), 'bargain', do=['flag:nyx_offered_self'], weight='major'),
        O(t("[Merciful] I have walked with the dead before.", "[Misericórdia] Já andei com os mortos antes."), 'mercy', if_=['conscience<=-10'], show=True,
          why=t("[Conscience] the dead do not trust your hands yet", "[Consciência] os mortos ainda não confiam nas suas mãos")),
    ]),
    'pride': N(t("Strong. They always lead with strong, like boys showing me a scraped knee. Very well, I shall try not to drop you anywhere cold.",
                 "Força. Sempre começam pela força, feito menino me mostrando o joelho ralado. Está bem, vou tentar não derrubar você em lugar frio."), [
        O(t("Come down and try.", "Desça e tente."), 'fight'),
    ]),
    'choir': N(t("It is a counting song. Each of them sings the name of the one on their left, so that nobody can go missing again without somebody noticing.",
                 "É uma cantiga de contar. Cada um canta o nome de quem está à sua esquerda, para que ninguém torne a se perder sem que alguém dê por falta."), [
        O(t("If I win, they will not be left in the dark. You have my word.", "Se eu vencer, eles não ficam no escuro. Tem a minha palavra."), 'promise', do=['flag:nyx_promised_flock', 'conscience:-2'], weight='major'),
        O(t("A pretty way to keep prisoners.", "Um jeito bonito de manter prisioneiros."), 'fight', do=['conscience:+1', 'grudge:+2']),
    ]),
    'bargain': N(t("Oh, love, you were always going to be in my flock. You cannot sell a lamb to its shepherd. But come, let me see whether you fight as sweetly as you haggle.",
                   "Ah, meu bem, você já ia acabar no meu rebanho de qualquer jeito. Não se vende o cordeiro para o pastor. Mas venha, deixe-me ver se você luta tão bonito quanto pechincha."), end=True),
    'mercy': N(t("Yes. They know your step; some of them were turning over in their sleep before you landed. Then I will ask you only this: whichever of us is standing afterwards sings them back down.",
                 "Sim. Eles conhecem o seu passo; alguns se viraram no sono antes mesmo de você pousar. Então só lhe peço uma coisa: quem de nós ficar de pé canta para eles dormirem de novo."), [
        O(t("Whichever of us is standing.", "Quem de nós ficar de pé."), 'fight', do=['flag:nyx_promised_flock', 'give:noctis:spirit_pearl*2']),
        O(t("I do not know the tune.", "Não conheço a melodia."), 'fight', do=['conscience:+1']),
    ]),
    'promise': N(t("Then I can afford to lose, which I have never once been able to do. Come here.",
                   "Então posso me dar ao luxo de perder, coisa que nunca pude. Venha cá."), end=True),
    'fight': N(t("Up, my darlings. Stand in front of mother.",
                 "Levantem, meus amores. Fiquem na frente da mãe."), end=True),
}, tags=['char:nyx', 'kind:boss', 'boss:nyx', 'phase:pre', 'trigger:boss_pre']))

SCENES.append(S('nyx_post', 'nyx', {
    'start': N(t("Is anybody crying? I can hear one of them crying. Come closer, I cannot get up to see which.",
                 "Tem alguém chorando? Ouço um deles chorando. Chegue perto, não consigo levantar para ver qual é."), [
        O(t("They are all right. I am with them.", "Eles estão bem. Estou aqui com eles."), 'eye', do=['conscience:-1']),
        O(t("They are yours. They can cry until it stops.", "São seus. Que chorem até passar."), 'eye', do=['conscience:+1', 'grudge:+2']),
        O(t("[You gave your word] I promised they would not be left in the dark.", "[Você deu a palavra] Prometi que eles não ficariam no escuro."), 'word', if_=['flag:nyx_promised_flock'], show=True,
          why=t("[Promise] you made her no promise about them", "[Promessa] você não lhe prometeu nada a respeito deles")),
    ]),
    'word': N(t("You remembered. Do you know how rare that is, after the fighting? Take the eye, then, and take the crook with it, or lay the crook down; a promise like yours can be kept either way.",
                "Você se lembrou. Sabe como isso é raro, depois da luta? Leve o olho, então, e leve o cajado junto, ou pouse o cajado; uma promessa como a sua se cumpre dos dois jeitos."), [
        O(t("Give me the crook. I will keep them.", "Dê-me o cajado. Eu fico com eles."), 'kept', do=['flag:nyx_flock_kept', 'conscience:-2', 'give:noctis:nyx_tear*2'], weight='defining',
          confirm=t("You will carry every soul of the Choir as your own dead for as long as you last. This cannot be undone.", "Você levará cada alma do Coro como se fossem os seus mortos, enquanto durar. Isso não pode ser desfeito.")),
        O(t("I will lay it down, and sit with them until the last one sleeps.", "Vou pousá-lo, e ficar com eles até o último dormir."), 'released', do=['flag:nyx_flock_released', 'conscience:-2', 'give:noctis:nyx_tear*1'], weight='major'),
    ]),
    'eye': N(t("The eye is for your key; take it, it will not hurt me more. The other thing I leave is them. Somebody has to decide what happens to them, love, and there is only you in the room.",
               "O olho é para a sua chave; pode levar, não vai doer mais. A outra coisa que deixo são eles. Alguém precisa decidir o que vai ser deles, meu bem, e só tem você na sala."), [
        O(t("Let them go. They have been held long enough.", "Que vão embora. Já foram segurados por tempo demais."), 'released', do=['flag:nyx_flock_released', 'conscience:-1'], weight='major'),
        O(t("Souls sell. I know a man who buys pearls.", "Alma tem preço. Conheço um homem que compra pérolas."), 'sold', do=['flag:nyx_flock_sold', 'conscience:+3', 'give:noctis:spirit_pearl*8', 'rumour:nyx_choir_sold'], weight='major'),
    ]),
    'kept': N(t("Then learn the second verse, it is the one that settles them. And love, when it is your turn to fall, you will not fall alone.",
                "Então aprenda a segunda estrofe, é ela que acalma. E, meu bem, quando for a sua vez de cair, você não vai cair só."), end=True),
    'released': N(t("They will go out like lamps along a ward, one bed and then the next. I always hated that part. I am so glad I will not have to see it.",
                    "Vão se apagar feito lamparinas numa enfermaria, um leito e depois o outro. Sempre detestei essa parte. Fico tão feliz por não ter de ver."), end=True),
    'sold': N(t("Count them, at least. Whatever they pay you, count them as you hand them over, so that somebody will have noticed.",
                "Conte, ao menos. Seja quanto for que lhe paguem, conte um por um ao entregar, para que alguém tenha dado por falta."), end=True),
}, tags=['char:nyx', 'kind:boss', 'boss:nyx', 'phase:post', 'needs:flag:boss_nyx_slain', 'trigger:boss_post']))

SCENES.append(S('nyx_leave', 'nyx_alto', {
    'start': N(t("Forgive me, I seem to have lost my place. The person on my left sang my name and now there is nobody on my left. Would you happen to know what comes next?",
                 "Me perdoe, acho que perdi a entrada. A pessoa à minha esquerda cantava o meu nome, e agora não há ninguém à minha esquerda. Por acaso saberia o que vem agora?"), [
        O(t("Walk with me to the edge. I will be on your left.", "Venha comigo até a beira. Eu vou à sua esquerda."), 'walk', do=['flag:nyx_alto_walked', 'conscience:-1']),
        O(t("Nothing comes next.", "Não vem nada agora."), 'nothing', do=['conscience:+1', 'give:noctis:ectoplasm*3']),
        O(t("[You keep the Choir] Second verse, from the top. I will give you the note.", "[O Coro é seu] Segunda estrofe, do começo. Eu dou o tom."), 'sing', if_=['flag:nyx_flock_kept'], show=True,
          why=t("[The crook] only their shepherd can give the note", "[O cajado] só quem os pastoreia pode dar o tom")),
    ]),
    'walk': N(t("How kind. I taught school, you know, before I fell; I used to walk the little ones to the gate, and it never once occurred to me that somebody would return the favour.",
                "Que gentileza. Fui professora, sabe, antes de cair; eu levava os pequenos até o portão, e nunca me passou pela cabeça que alguém fosse retribuir."), [
        O(t("What did the little ones call you?", "Como é que os pequenos chamavam você?"), 'called'),
    ]),
    'called': N(t("Miss. Good night, miss, all the way down the lane, one after another. I suppose I did have a choir.",
                  "Fessora. Boa noite, fessora, pela rua abaixo, um depois do outro. Pensando bem, eu já tinha um coro."), end=True),
    'nothing': N(t("I see. Then I shall hold the rest until it does; a rest is also part of the music.",
                   "Entendo. Então sustento a pausa até que venha; a pausa também faz parte da música."), end=True),
    'sing': N(t("Oh, you are dreadfully flat. She was too. That is such a comfort.",
                "Ah, mas como desafina. Ela também desafinava. Que consolo."), [
        O(t("Then sing over me.", "Então cante por cima de mim."), 'end', do=['give:noctis:spirit_quartz*3']),
    ]),
}, tags=['char:nyx_alto', 'kind:boss', 'boss:nyx', 'phase:leave', 'needs:flag:boss_nyx_slain', 'trigger:boss_post']))
