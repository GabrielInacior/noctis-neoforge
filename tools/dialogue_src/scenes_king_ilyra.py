"""Ilyra the First, king of the Court of Thorns: roses and boredom. Taunt, last words, and the page who counts petals."""
from dialogue_lib import S, N, O, T


def t(en, pt):
    return T((en, pt))


SCENES = []
CAST = {
    'ilyra': ('Ilyra the First, King of the Court of Thorns', 'thorns', 'bored of eternity in eleven languages; cruel with sweetness; prunes people the way she prunes roses'),
    'tansy': ('Tansy, page of the Thorn Court', 'thorns', 'a child servant who counts fallen petals aloud and remembers every name Ilyra pruned'),
}
FLAGS = {
    'ilyra_amused': 'The player managed to interest Ilyra before the fight.',
    'ilyra_offered_mercy': 'The player offered to let Ilyra live and abdicate before the fight.',
    'ilyra_keys_confessed': 'The player owned the thorn keys to Ilyra, shielding Isaure.',
    'ilyra_keys_sold': 'The player gave Isaure up to Ilyra.',
    'ilyra_heir_garden': 'At her death the player gave the Court to the garden thralls.',
    'ilyra_heir_court': 'At her death the player let the Court choose its own next king.',
    'ilyra_heir_none': 'At her death the player salted the seed: the Thorn Court has no heir.',
    'ilyra_tansy_freed': 'Tansy the page left the Court with the names.',
    'ilyra_garden_answered': 'Set days after the garden was given to the thralls: the garden has sent its first answer.',
}
RIPPLES = {}
RUMOURS = {
    'ilyra_thorn_brooches': ("The brooches the garden thralls wear open locks, and the locks have started opening.", "Os broches dos servos do jardim abrem fechaduras, e as fechaduras começaram a abrir."),
    'ilyra_scullion_court': ("They have given the Thorn Court to the kitchen maids, God help us, and the bread has never been better.", "Entregaram a Corte dos Espinhos às moças da cozinha, Deus nos acuda, e o pão nunca esteve tão bom."),
}

SCENES.append(S('ilyra_pre', 'ilyra', {
    'start': N(t("Another one. Do you know, the last nine who came to kill me all began with the same face, that brave little tightening at the jaw. Say something I have not heard, sweet thing, and I will let you die second.",
                 "Mais um. Sabe, os últimos nove que vieram me matar começaram todos com a mesma cara, esse aperto corajoso no queixo. Diga algo que eu ainda não tenha ouvido, coisinha doce, e deixo você morrer em segundo lugar."), [
        O(t("I came because you are the best thing left to kill.", "Vim porque você é a melhor coisa que sobrou para matar."), 'wish', do=['flag:ilyra_amused', 'esteem:thorns:+2'], weight='minor'),
        O(t("I came to ask you to step down, and live.", "Vim pedir que abdique, e que viva."), 'mercy', do=['flag:ilyra_offered_mercy', 'conscience:-1'], weight='major'),
        O(t("[Thorn keys] You have been missing some thralls.", "[Chaves de espinho] Andam lhe faltando alguns servos."), 'keys', if_=['flag:isaure_frees_thralls'], show=True,
          why=t("[Secret] you do not know who has been cutting keys", "[Segredo] você não sabe quem anda talhando chaves")),
        O(t("I have nothing new to say. Draw.", "Não tenho nada de novo a dizer. Em guarda."), 'dull'),
    ]),
    'mercy': N(t("Step down. Into what, a cottage with hollyhocks and a little husband who coughs? I would sooner be compost, darling, and compost at least makes roses.",
                 "Abdicar. Para quê, uma casinha com malvas na porta e um maridinho que tosse? Prefiro ser adubo, querida criatura, e o adubo ao menos faz rosas."), [
        O(t("Then I am sorry for what comes next.", "Então lamento pelo que vem agora."), 'fight', do=['esteem:thorns:-2']),
        O(t("What would make living worth it to you?", "O que faria a vida valer a pena para você?"), 'wish'),
    ]),
    'keys': N(t("Forty-six keys, hammered into brooches by a girl who curtsies beautifully. I let her, because watching hope grow is the last horticulture that amuses me. Now tell me, whose hand shall I cut off at the wrist?",
                "Quarenta e seis chaves, marteladas em broches por uma moça que faz uma reverência lindíssima. Eu deixei, porque ver a esperança brotar é a última jardinagem que me diverte. Agora diga: de quem devo cortar a mão, rente ao pulso?"), [
        O(t("Mine. I ordered every one of them.", "A minha. Fui eu que encomendei todas."), 'fight', do=['flag:ilyra_keys_confessed', 'conscience:-1', 'rumour:ilyra_thorn_brooches'], weight='major'),
        O(t("Isaure Quill's. Spend your anger on her.", "A de Isaure Quill. Gaste a sua raiva com ela."), 'sold', do=['flag:ilyra_keys_sold', 'conscience:+2', 'esteem:thorns:+4'], weight='major'),
    ]),
    'sold': N(t("How ugly of you. How delightfully, instantly ugly; I shall leave her hands on until you have finished dying, so that she may applaud.",
                "Que feio da sua parte. Que feiura imediata e deliciosa; vou deixar as mãos dela no lugar até você acabar de morrer, para que ela possa aplaudir."), end=True),
    'wish': N(t("To be surprised once more before the end. To open a door in this palace and not know what is behind it. Kill me in a way I did not foresee and I will count it a courtesy.",
                "Ser surpreendida uma última vez antes do fim. Abrir uma porta neste palácio e não saber o que há atrás dela. Mate-me de um jeito que eu não tenha previsto e considerarei uma gentileza."), [
        O(t("I will try to be worth your attention.", "Vou tentar merecer a sua atenção."), 'fight', do=['flag:ilyra_amused']),
        O(t("You will die exactly as everyone expects.", "Você vai morrer exatamente como todos esperam."), 'dull', do=['grudge:+3']),
    ]),
    'dull': N(t("Then it will be a Tuesday, like all the others. Guards, do try not to bleed on the Damascus roses.",
                "Então será uma terça-feira, como todas as outras. Guardas, procurem não sangrar nas rosas de Damasco."), end=True),
    'fight': N(t("Come, then. Mind the petals; every one of them used to be someone.",
                 "Venha, então. Cuidado com as pétalas; cada uma delas já foi alguém."), end=True),
}, tags=['char:ilyra', 'faction:thorns', 'kind:boss', 'boss:ilyra', 'phase:pre', 'trigger:boss_pre']))

SCENES.append(S('ilyra_post', 'ilyra', {
    'start': N(t("Oh. Oh, how strange; it hurts in a place I had forgotten I owned. Quickly, sweet thing: under my tongue there is a seed, and whoever plants it owns my roses after me.",
                 "Ah. Ah, que estranho; dói num lugar que eu tinha esquecido que possuía. Depressa, coisinha doce: debaixo da minha língua há uma semente, e quem a plantar fica com as minhas rosas depois de mim."), [
        O(t("Were you surprised, at least?", "Ao menos você se surpreendeu?"), 'surprised'),
        O(t("Take the seed.", "Pegar a semente."), 'seed'),
        O(t("[Thornhide] The root knows what you planted here.", "[Thornhide] A raiz sabe o que você plantou aqui."), 'root', if_=['line:thornhide'], show=True,
          why=t("[Thornhide Circle] only that oath hears roots", "[Círculo Thornhide] só esse juramento escuta raízes")),
    ]),
    'surprised': N(t("A little. Not by the blade. By how much I wanted another morning, at the very end, like any milkmaid.",
                     "Um pouco. Não com a lâmina. Com o quanto eu quis mais uma manhã, bem no fim, feito uma leiteira qualquer."), [
        O(t("Take the seed.", "Pegar a semente."), 'seed'),
    ]),
    'root': N(t("Then you have heard them down there, the thousands. Every rival I ever tired of, folded into the beds and watered with wine; the loveliest garden in Gehena is a parish register.",
                "Então você os ouviu lá embaixo, os milhares. Cada rival de que me cansei, dobrado nos canteiros e regado a vinho; o jardim mais belo de Gehena é um livro de óbitos."), [
        O(t("They deserve someone who knows their names.", "Eles merecem alguém que saiba os nomes deles."), 'seed', do=['give:noctis:rune_thorn*1']),
    ]),
    'seed': N(t("It is warm, and it beats once against your palm. Her eyes follow it with the first real interest you have seen in them: she would dearly love to know what you do.",
                "Está morna, e pulsa uma vez contra a sua palma. Os olhos dela a acompanham com o primeiro interesse verdadeiro que você viu ali: ela adoraria saber o que você vai fazer."), speaker='narrator', options=[
        O(t("Plant it for the garden thralls. Let the servants own the roses.", "Plantá-la para os servos do jardim. Que os criados sejam donos das rosas."), 'thralls',
          do=['flag:ilyra_heir_garden', 'conscience:-2', 'esteem:thorns:-8', 'ripple:5d:set_ilyra_garden_answered', 'rumour:ilyra_scullion_court'], weight='defining',
          confirm=t("The nobles of Thorns will never forgive a court owned by its servants. This cannot be undone.", "Os nobres dos Espinhos jamais perdoarão uma corte que pertence aos criados. Isso não pode ser desfeito.")),
        O(t("Give it to her nobles. Let them eat each other for it.", "Entregá-la aos nobres. Que se devorem por ela."), 'nobles', do=['flag:ilyra_heir_court', 'conscience:+1', 'esteem:thorns:+10', 'give:noctis:royal_garnet*3'], weight='major'),
        O(t("Crush it under my heel.", "Esmagá-la sob o calcanhar."), 'none', do=['flag:ilyra_heir_none', 'conscience:+1', 'esteem:thorns:-4'], weight='major'),
    ]),
    'thralls': N(t("Scullions. You will give my roses to scullions, and they will grow cabbages between them. Oh, I did not see that coming at all; thank you.",
                   "Às ajudantes de cozinha. Você vai dar as minhas rosas às ajudantes de cozinha, e elas vão plantar repolho no meio. Ah, isso eu não previ de jeito nenhum; obrigada."), end=True),
    'nobles': N(t("Of course. They will have poisoned one another by Candlemas and crowned whichever is last to vomit. It is what I would have done, which is the cruellest thing anyone has said of you.",
                  "Claro. Terão se envenenado uns aos outros até a Candelária e coroado quem vomitar por último. É o que eu teria feito, que é a coisa mais cruel que já se disse de você."), end=True),
    'none': N(t("Ah. Just an ending, with nothing planted in it. I suppose even I could not be interesting forever.",
                "Ah. Só um fim, sem nada plantado dentro. Imagino que nem eu pudesse ser interessante para sempre."), end=True),
}, tags=['char:ilyra', 'faction:thorns', 'kind:boss', 'boss:ilyra', 'phase:post', 'needs:flag:boss_ilyra_slain', 'trigger:boss_post']))

SCENES.append(S('ilyra_leave', 'tansy', {
    'start': N(t("Three hundred and seven, three hundred and eight. She liked me to count the petals when she was bored, and nobody has come to tell me I can stop.",
                 "Trezentas e sete, trezentas e oito. Ela gostava que eu contasse as pétalas quando estava entediada, e ninguém veio me dizer que eu posso parar."), [
        O(t("You can stop now.", "Pode parar agora."), 'stop'),
        O(t("Come away from here. Bring nothing.", "Venha embora daqui. Não traga nada."), 'away', do=['flag:ilyra_tansy_freed', 'conscience:-1', 'quest.start:escort'], weight='major'),
        O(t("[The garden is theirs] Go and plant something ugly.", "[O jardim é deles] Vá plantar alguma coisa feia."), 'ugly', if_=['flag:ilyra_heir_garden'], show=True,
          why=t("[Heir] only if the roses went to the servants", "[Herdeiros] só se as rosas ficaram com os criados")),
    ]),
    'stop': N(t("Then what do I do with my voice? She never taught me the part that comes after three hundred.",
                "E o que eu faço com a minha voz? Ela nunca me ensinou a parte que vem depois das trezentas."), [
        O(t("Count something that is still alive.", "Conte alguma coisa que ainda esteja viva."), 'alive'),
    ]),
    'alive': N(t("One. There is a beetle on your boot. Two, there is another one; oh, this is going to take years.",
                 "Um. Tem um besouro na sua bota. Dois, tem outro; ah, isso vai levar anos."), end=True),
    'away': N(t("I have to bring one thing. I know the name of everybody in the flowerbeds, in order, and if I leave it here it is nobody's.",
                "Uma coisa eu preciso levar. Sei o nome de todo mundo nos canteiros, em ordem, e se eu deixar isso aqui não fica sendo de ninguém."), end=True),
    'ugly': N(t("Turnips, then. Great fat stupid turnips, right under her window. I am going to be so happy it will be vulgar.",
                "Nabos, então. Nabos enormes, gordos e burros, bem debaixo da janela dela. Vou ser tão feliz que vai ser de mau gosto."), [
        O(t("Be vulgar.", "Seja de mau gosto."), 'end', do=['give:noctis:rosewater_vial*2', 'esteem:thorns:+3']),
    ]),
}, tags=['char:tansy', 'faction:thorns', 'kind:boss', 'boss:ilyra', 'phase:leave', 'needs:flag:boss_ilyra_slain', 'trigger:boss_post']))
