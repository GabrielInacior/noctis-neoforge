"""Vharn the Cinder Tyrant, lord of the Nether citadel: fire and spite. Taunt, last words, and the stoker he chained to his bellows."""
from dialogue_lib import S, N, O, T


def t(en, pt):
    return T((en, pt))


SCENES = []
CAST = {
    'vharn': ('Vharn, the Cinder Tyrant', 'none', 'loud, funny in the way of a man kicking a dog; holds every slight ever done him like banked coals'),
    'vharn_stoker': ('Mab, stoker of the citadel', 'none', 'shade of a woman chained to his bellows for two centuries; practical, profane, wants her name said once'),
}
FLAGS = {
    'vharn_heard_grievance': 'The player let Vharn tell what was done to him before the fight.',
    'vharn_offered_quarter': 'The player offered Vharn quarter before the fight and was despised for it.',
    'vharn_deal_struck': 'The player promised Vharn to set fire to the house of Aldric in exchange for his gift.',
    'vharn_heart_oath': 'At his death the player accepted the spite of Vharn along with his heart.',
    'vharn_heart_refused': 'At his death the player took the heart of Vharn and refused his spite.',
    'vharn_stoker_named': 'The player learned the name of the stoker Mab and said it aloud.',
    'vharn_bellows_cut': 'The player cut the bellows chains in the citadel of Vharn.',
}
RIPPLES = {}
RUMOURS = {
    'vharn_cold_citadel': ("The citadel in the Nether has gone quiet. Men who were there say the worst part is hearing no bellows.", "A cidadela do Nether emudeceu. Quem esteve lá diz que o pior é não ouvir mais o fole."),
}

SCENES.append(S('vharn_pre', 'vharn', {
    'start': N(t("Look what has crawled in out of the cold, dripping. Before I render you for lamp oil, tell me who sent you; I like to know whose afternoon I am ruining.",
                 "Olha o que entrou aqui fugindo do frio, pingando. Antes que eu derreta você para fazer óleo de lamparina, diga quem mandou: gosto de saber de quem é a tarde que estou estragando."), [
        O(t("Nobody sends me. I go where the largest thing is.", "Ninguém me manda. Vou aonde estiver a maior coisa."), 'pride', weight='minor'),
        O(t("Who made you this angry?", "Quem deixou você com tanta raiva?"), 'grievance', do=['flag:vharn_heard_grievance', 'conscience:-1'], weight='minor'),
        O(t("Give me the heart and keep your life.", "Entregue o coração e fique com a vida."), 'quarter', do=['flag:vharn_offered_quarter', 'conscience:-1'], weight='major'),
        O(t("[Witchfire] You are not the only one here who burns things.", "[Fogo-bruxo] Você não é a única coisa aqui que queima."), 'fire', if_=['art:witchfire'], show=True,
          why=t("[Witchfire] you have no fire worth showing him", "[Fogo-bruxo] você não tem fogo que valha mostrar a ele")),
    ]),
    'pride': N(t("The largest thing. I will have that carved on the pan I fry you in.",
                 "A maior coisa. Vou mandar gravar isso na frigideira em que fritar você."), [
        O(t("Spell it correctly.", "Sem erro de ortografia."), 'fight'),
    ]),
    'grievance': N(t("Bakers. A town of bakers, who shut me in my own kiln because a child died of a fever and they wanted a reason. I have been paying them back for six hundred years and I am not yet at the interest.",
                     "Padeiros. Uma vila de padeiros, que me trancou no meu próprio forno porque uma criança morreu de febre e eles queriam um motivo. Faz seiscentos anos que estou pagando a eles, e ainda não cheguei aos juros."), [
        O(t("They wronged you. Everyone since has not.", "Eles foram injustos. Todos os que vieram depois, não."), 'fight', do=['conscience:-1', 'grudge:+1']),
        O(t("Six hundred years, and you are still in the kiln.", "Seiscentos anos, e você continua dentro do forno."), 'fight', do=['grudge:+3']),
    ]),
    'quarter': N(t("Mercy. You come into my house, on my floor, and you have the filthy insolence to feel sorry for me. I would have only killed you before.",
                   "Misericórdia. Você entra na minha casa, pisa no meu chão, e tem a imunda insolência de sentir pena de mim. Antes eu só ia matar você."), end=True),
    'fire': N(t("Oh, I like that. A little church candle with opinions. When I am done with you, promise me something: find a Grandmaster called Aldric and burn down anything he loves.",
                "Ah, disso eu gostei. Uma velinha de igreja com opiniões. Quando eu terminar com você, me prometa uma coisa: procure um Grão-Mestre chamado Aldric e ponha fogo em tudo o que ele ama."), [
        O(t("If I walk out of here, he burns.", "Se eu sair daqui, ele queima."), 'deal', do=['flag:vharn_deal_struck', 'conscience:+2', 'give:noctis:ember_core*2'], weight='major'),
        O(t("I do not run errands for the dead.", "Não faço mandado para defunto."), 'fight', do=['conscience:-1']),
    ]),
    'deal': N(t("Take those for kindling. It is so rare to meet someone with no character at all.",
                "Leve isso para acender. É tão raro conhecer alguém sem caráter nenhum."), end=True),
    'fight': N(t("Up, then, all of it! Let us see what colour you go.",
                 "Então sobe tudo! Vamos ver de que cor você fica."), end=True),
}, tags=['char:vharn', 'kind:boss', 'boss:vharn', 'phase:pre', 'trigger:boss_pre']))

SCENES.append(S('vharn_post', 'vharn', {
    'start': N(t("No. No, I am not finished, there are people I have not. There is a list, you stupid thing, there is still a list.",
                 "Não. Não, eu não terminei, tem gente que eu ainda não. Tem uma lista, sua coisa burra, ainda tem uma lista."), [
        O(t("Everyone on it has been dead for centuries.", "Todos os nomes dela estão mortos há séculos."), 'dead', do=['conscience:-1']),
        O(t("Read it to me.", "Leia para mim."), 'list'),
        O(t("[He told you why] The bakers are dust, Vharn. You won.", "[Ele contou por quê] Os padeiros viraram pó, Vharn. Você venceu."), 'won', if_=['flag:vharn_heard_grievance'], show=True,
          why=t("[History] you never asked what was done to him", "[Passado] você nunca perguntou o que fizeram a ele")),
    ]),
    'dead': N(t("Then who have I been doing it to?",
                "Então em quem é que eu andei fazendo isso?"), [
        O(t("Reach into the coals for the heart.", "Enfiar a mão nas brasas atrás do coração."), 'heart'),
    ]),
    'list': N(t("Osbert. Osbert's wife. The one with the squint, the one who laughed, the one who... the one with the. I cannot remember their faces, I kept it so carefully and I cannot remember their faces.",
                "Osbert. A mulher do Osbert. O vesgo, o que riu, o que... o de. Não me lembro da cara deles, guardei isso com tanto cuidado e não me lembro da cara deles."), [
        O(t("Reach into the coals for the heart.", "Enfiar a mão nas brasas atrás do coração."), 'heart'),
    ]),
    'won': N(t("I won. Why does nobody come and tell you? You sit in a hot room for six hundred years and nobody comes and tells you that you won.",
               "Venci. Por que ninguém vem avisar? A gente fica seiscentos anos numa sala quente e ninguém aparece para avisar que venceu."), [
        O(t("I am telling you. Lie down.", "Estou avisando. Pode deitar."), 'heart', do=['conscience:-1', 'give:noctis:elder_heart*1']),
    ]),
    'heart': N(t("It will open your key, everybody knows that. But there are two ways to carry it: with what I felt still in it, or scraped clean. Keep the hate, and you will never once be too tired to hit back.",
                 "Ele vai abrir a sua chave, isso todo mundo sabe. Mas há dois jeitos de carregar: com o que eu sentia ainda dentro, ou raspado até o osso. Fique com o ódio, e você nunca vai estar cansado demais para revidar."), [
        O(t("I will keep it, hate and all.", "Fico com ele, ódio e tudo."), 'oath', do=['flag:vharn_heart_oath', 'conscience:+2', 'grudge:+5', 'give:noctis:ember_core*4'], weight='major'),
        O(t("Scrape it clean. I will find my own reasons.", "Raspe. Eu arranjo os meus próprios motivos."), 'clean', do=['flag:vharn_heart_refused', 'conscience:-2', 'rumour:vharn_cold_citadel'], weight='major'),
    ]),
    'oath': N(t("Good. Then I am not dead, I have only moved house.",
                "Ótimo. Então eu não morri, só mudei de endereço."), end=True),
    'clean': N(t("Then there will be nothing of me anywhere. You cruel little saint.",
                 "Então não vai sobrar nada de mim em lugar nenhum. Que santinho cruel você é."), end=True),
}, tags=['char:vharn', 'kind:boss', 'boss:vharn', 'phase:post', 'needs:flag:boss_vharn_slain', 'trigger:boss_post']))

SCENES.append(S('vharn_leave', 'vharn_stoker', {
    'start': N(t("Oi. Before you go swanning off with his heart. Two hundred and three years I have pumped that bastard's bellows, and I am dead, and my arms are still going.",
                 "Ô. Antes de você sair se pavoneando com o coração dele. Duzentos e três anos bombeando o fole desse desgraçado, eu estou morta, e os meus braços continuam indo."), [
        O(t("Cut the chains.", "Cortar as correntes."), 'cut', do=['flag:vharn_bellows_cut', 'conscience:-1']),
        O(t("Not my business.", "Não é assunto meu."), 'leave', do=['conscience:+1']),
        O(t("[Nothing of him left] He is gone clean through. You can stop.", "[Nada dele ficou] Ele se foi por inteiro. Pode parar."), 'name', if_=['flag:vharn_heart_refused'], show=True,
          why=t("[Heart] not while his hate still walks out in your pocket", "[Coração] não enquanto o ódio dele sai daqui no seu bolso")),
    ]),
    'cut': N(t("Listen to that. Listen to how bloody quiet. I am going to sit down and be extremely dead for a while.",
               "Escuta só. Escuta que porcaria de silêncio. Vou me sentar e ficar bem morta por um tempo."), [
        O(t("Is there anyone waiting for you?", "Tem alguém esperando você?"), 'waiting'),
    ]),
    'waiting': N(t("A husband, useless man, could not light a pipe. Two centuries he will have been sat there with it cold, waiting for me to come and do it.",
                   "Um marido, um inútil, não sabia acender um cachimbo. Faz dois séculos que deve estar lá sentado com ele apagado, esperando eu chegar para acender."), end=True),
    'leave': N(t("No, it never is, is it. Mind the step on your way out, it is made of the last one who said that.",
                 "Não, nunca é, não é mesmo. Cuidado com o degrau na saída, foi feito do último que disse isso."), end=True),
    'name': N(t("Then say my name, once, so that I know it came out of here with somebody. Mab. It is not a lot to carry.",
                "Então diz o meu nome, uma vez, para eu saber que ele saiu daqui com alguém. Mab. Não pesa quase nada."), [
        O(t("Mab.", "Mab."), 'end', do=['flag:vharn_stoker_named', 'conscience:-1', 'give:noctis:spirit_pearl*1']),
    ]),
}, tags=['char:vharn_stoker', 'kind:boss', 'boss:vharn', 'phase:leave', 'needs:flag:boss_vharn_slain', 'trigger:boss_post']))
