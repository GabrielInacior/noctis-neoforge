"""Vael of the Hollow, king of the Pale Dynasty: mirrors and a voice that has not risen in four centuries. Taunt, last words, and the glass after."""
from dialogue_lib import S, N, O, T


def t(en, pt):
    return T((en, pt))


SCENES = []
CAST = {
    'vael': ('Vael of the Hollow, King of the Pale Dynasty', 'pale', 'murmurs, never louder; speaks to reflections before faces; drained the one person he loved so that nobody could outlive his trust'),
    'vael_reflection': ('The reflection left in the glass', 'pale', 'what stays in the last mirror after Vael falls; repeats things a beat late and is afraid of the dark'),
}
FLAGS = {
    'vael_knelt': 'The player knelt to Vael before the fight and was shown a future.',
    'vael_asked_orsolya': 'The player asked Vael about the one he put to sleep.',
    'vael_deserters_sold': 'The player sold the ferry of Pale deserters to Vael.',
    'vael_deserters_kept': 'The player refused to name the ferryman of the Pale deserters.',
    'vael_message_taken': 'The player agreed to carry the last words of Vael to Orsolya.',
    'vael_message_refused': 'The player refused to carry anything for Vael; he died unheard.',
    'vael_curse_taken': 'The player took the hollow of Vael into themselves to lift the mirror curse from the living.',
    'vael_glass_covered': 'The player draped the last mirror of Vael as for a death in the house.',
    'vael_glass_broken': 'The player broke the last mirror of Vael with the reflection inside.',
}
RIPPLES = {}
RUMOURS = {
    'vael_candle': ("There is one window lit in the Ivory Keep, behind black cloth. The servants trim the wick and none of them will say for whom.", "Há uma janela acesa na Fortaleza de Marfim, atrás de um pano preto. Os criados aparam o pavio e nenhum diz para quem."),
    'vael_ferry_refused': ("A king offered a province for the name of a boatman, they say, and was told to go on counting short.", "Contam que um rei ofereceu uma província pelo nome de um barqueiro, e ouviu que continuasse contando a menos."),
    'vael_cold_bed': ("Somebody came out of the Ivory Keep with a message for the Dowager, and will not say it to anyone but her.", "Alguém saiu da Fortaleza de Marfim com um recado para a Viúva, e não o diz a ninguém além dela."),
}

SCENES.append(S('vael_pre', 'vael', {
    'start': N(t("Do not raise your voice in this room. It has not been done here in four hundred and six years, and the glass is no longer used to it. Now, child. Tell my reflection what you want; I will overhear.",
                 "Não levante a voz nesta sala. Isso não se faz aqui há quatrocentos e seis anos, e os espelhos perderam o costume. Agora, criança. Diga ao meu reflexo o que deseja; eu escutarei por acaso."), [
        O(t("I want your crown, and I am good enough to take it.", "Quero a sua coroa, e sou capaz de tomá-la."), 'pride', do=['esteem:pale:+2'], weight='minor'),
        O(t("I want to understand you before one of us ends. I will kneel to listen.", "Quero entender você antes que um de nós acabe. Ajoelho para ouvir."), 'humble', do=['flag:vael_knelt', 'conscience:-1'], weight='minor'),
        O(t("[The ferry] I know how your people have been leaving you.", "[A balsa] Sei por onde a sua gente anda deixando você."), 'ferry', if_=['flag:thaddeus_ferries_pale'], show=True,
          why=t("[Secret] you know nothing of any deserters", "[Segredo] você não sabe de desertor nenhum")),
        O(t("Who was she, the one you put to sleep?", "Quem era ela, a que você pôs para dormir?"), 'orsolya', do=['flag:vael_asked_orsolya']),
    ]),
    'pride': N(t("I said the same, on that step, to the king before me. You will find his face in the third mirror on the left. It has not finished being surprised.",
                 "Eu disse o mesmo, nesse degrau, ao rei que veio antes de mim. O rosto dele está no terceiro espelho à esquerda. Ainda não terminou de se surpreender."), [
        O(t("Then clear a space beside him.", "Então abra espaço ao lado dele."), 'fight'),
    ]),
    'humble': N(t("Kneel, then, and look. In that glass you are old, you are crowned, and there is nobody alive who calls you by your name. That is all there is to understand about me.",
                  "Ajoelhe, então, e olhe. Naquele espelho você envelheceu, traz uma coroa, e não resta ninguém vivo que o chame pelo nome. É tudo o que há para entender a meu respeito."), [
        O(t("Then I am sorry. I will make it brief.", "Então eu lamento. Serei breve."), 'fight', do=['conscience:-1']),
        O(t("I would wear it better than you did.", "Eu a usaria melhor do que você usou."), 'pride', do=['conscience:+1']),
    ]),
    'orsolya': N(t("She was going to outlive me. I loved her, and I could not bear to be a thing that someone eventually remembers fondly.",
                   "Ela ia viver mais do que eu. Eu a amava, e não suportei a ideia de ser algo de que alguém, um dia, se lembra com carinho."), [
        O(t("That is the smallest reason I have ever heard.", "É o motivo mais pequeno que já ouvi."), 'fight', do=['grudge:+2']),
        O(t("Then she should hear you say so.", "Então ela devia ouvir você dizer isso."), 'fight', do=['conscience:-1']),
    ]),
    'ferry': N(t("A quiet man with a flat boat. I count my court every decade and it comes up short, like a purse with a split seam. Give me his name and walk out of this room with a province.",
                 "Um homem calado e uma barcaça. Conto a minha corte a cada década e ela vem curta, como bolsa de costura aberta. Dê-me o nome dele e saia desta sala com uma província."), [
        O(t("Thaddeus Mourne. Get it over with.", "Thaddeus Mourne. Acabe logo com isso."), 'sold', do=['flag:vael_deserters_sold', 'conscience:+2', 'esteem:pale:+8', 'give:noctis:veil_silver*4'], weight='major'),
        O(t("You will have to count them short.", "Vai ter de continuar contando a menos."), 'fight', do=['flag:vael_deserters_kept', 'conscience:-1', 'rumour:vael_ferry_refused'], weight='major'),
    ]),
    'sold': N(t("Thank you, child. The province is real, and the deed is valid until I have killed you, which I propose to do now.",
                "Obrigado, criança. A província existe, e a escritura vale até eu matar você, coisa que proponho fazer agora."), end=True),
    'fight': N(t("Come closer. I do not raise my voice, and I should hate for you to miss your own ending.",
                 "Chegue mais perto. Eu não levanto a voz, e detestaria que você perdesse o próprio fim."), end=True),
}, tags=['char:vael', 'faction:pale', 'kind:boss', 'boss:vael', 'phase:pre', 'trigger:boss_pre']))

SCENES.append(S('vael_post', 'vael', {
    'start': N(t("Every mirror in the room has cracked except the one you stand in. He is on the floor, and he is trying very hard to die at a proper volume.",
                 "Todos os espelhos da sala racharam, menos aquele em que você aparece. Ele está no chão, e se esforça muito para morrer no volume adequado."), speaker='narrator', options=[
        O(t("Bend down and listen.", "Abaixar-me e escutar."), 'last'),
        O(t("Say it louder.", "Fale mais alto."), 'loud', do=['conscience:+1']),
        O(t("[Gaze of Command] No riddles. What becomes of your curses?", "[Olhar de Comando] Sem charadas. O que será das suas maldições?"), 'curse', if_=['art:gaze_of_command'], show=True,
          why=t("[Gaze of Command] a king does not answer to less", "[Olhar de Comando] um rei não responde a menos que isso")),
    ]),
    'loud': N(t("He draws breath for it. You watch four centuries decide, in the space of that breath, that it would rather be dead than common. The answer comes out as a murmur.",
                "Ele toma fôlego para isso. Você vê quatro séculos decidirem, no tempo desse fôlego, que antes a morte do que a vulgaridade. A resposta sai num murmúrio.", ), speaker='narrator', options=[
        O(t("Bend down, then.", "Abaixar-me, então."), 'last'),
    ]),
    'curse': N(t("They want a house. Every hand my glass has withered, every face it has stolen: they will go on until someone living agrees to be the hollow in my place.",
                 "Elas querem uma casa. Cada mão que o meu espelho secou, cada rosto que ele roubou: vão continuar até que alguém vivo aceite ser o vazio em meu lugar."), [
        O(t("Then they can live in me.", "Então que morem em mim."), 'taken', do=['flag:vael_curse_taken', 'conscience:-3', 'esteem:pale:+6', 'give:noctis:rune_umbra*2'], weight='defining',
          confirm=t("You will carry what a king could not put down, so that strangers get their hands and faces back. This cannot be undone.", "Você vai carregar o que um rei não conseguiu largar, para que estranhos recuperem as mãos e os rostos. Isso não pode ser desfeito.")),
        O(t("Then they can starve. Say your last words.", "Então que morram de fome. Diga as suas últimas palavras."), 'last'),
    ]),
    'taken': N(t("Child. In nine hundred years of courtiers, not one of them ever offered to hold anything heavier than my cloak.",
                 "Criança. Em novecentos anos de cortesãos, nenhum jamais se ofereceu para segurar coisa mais pesada que a minha capa."), end=True),
    'last': N(t("There is a woman who is awake and should not be. Tell Orsolya that I kept her side of the bed cold. Tell her exactly that; she will know it for an apology.",
                "Há uma mulher que está acordada e não deveria. Diga a Orsolya que mantive frio o lado dela da cama. Diga exatamente assim; ela vai reconhecer um pedido de perdão."), [
        O(t("I will tell her.", "Eu digo a ela."), 'yes', do=['flag:vael_message_taken', 'conscience:-1', 'rumour:vael_cold_bed', 'give:noctis:veil_silver*2'], weight='major'),
        O(t("No. You do not get to be forgiven by post.", "Não. Você não vai ser perdoado por carta."), 'no', do=['flag:vael_message_refused', 'conscience:+1', 'esteem:pale:-4'], weight='major'),
    ]),
    'yes': N(t("In a century she may answer. I find that I can wait.",
               "Daqui a um século, talvez ela responda. Descubro que posso esperar."), end=True),
    'no': N(t("No. I suppose not. How quiet it is.",
              "Não. Suponho que não. Que silêncio."), end=True),
}, tags=['char:vael', 'faction:pale', 'kind:boss', 'boss:vael', 'phase:post', 'needs:flag:boss_vael_slain', 'trigger:boss_post']))

SCENES.append(S('vael_leave', 'vael_reflection', {
    'start': N(t("Is it over? He left and I am still in here, and nobody is moving for me to copy. Please, it gets so dark when nobody is vain.",
                 "Acabou? Ele foi embora e eu continuo aqui dentro, e não há ninguém se mexendo para eu imitar. Por favor, fica tão escuro quando ninguém é vaidoso."), [
        O(t("Drape the glass, as for a death in the house.", "Cobrir o espelho, como se faz quando morre alguém em casa."), 'cover', do=['flag:vael_glass_covered', 'conscience:-1', 'esteem:pale:+3']),
        O(t("Break it.", "Quebrá-lo."), 'break', do=['flag:vael_glass_broken', 'conscience:+1', 'give:noctis:spirit_quartz*2']),
        O(t("[He sent a message] She will hear it from me.", "[Ele mandou um recado] Ela vai ouvir de mim."), 'message', if_=['flag:vael_message_taken'], show=True,
          why=t("[Message] you agreed to carry nothing for him", "[Recado] você não aceitou levar nada por ele")),
    ]),
    'cover': N(t("Oh, that is better. It was so bright, being him.",
                 "Ah, assim está melhor. Era tão claro, ser ele."), [
        O(t("Leave a candle burning under the cloth.", "Deixar uma vela acesa debaixo do pano."), 'candle', do=['rumour:vael_candle']),
    ]),
    'candle': N(t("You would leave a light on, for the part of him that was afraid. Four hundred years, and nobody in this house ever guessed there was one.",
                  "Você deixaria uma luz acesa, para a parte dele que tinha medo. Quatrocentos anos, e ninguém nesta casa jamais adivinhou que essa parte existia."), end=True),
    'break': N(t("Wait, I am only the part that copied. I was never the part that",
                 "Espere, eu sou só a parte que imitava. Eu nunca fui a parte que"), end=True),
    'message': N(t("Then when you say it to her, say it softly. He practised it on me every night for four hundred years, and he never once got to the end.",
                   "Então, quando disser a ela, diga baixinho. Ele ensaiou comigo todas as noites por quatrocentos anos, e nunca chegou até o fim."), end=True),
}, tags=['char:vael_reflection', 'faction:pale', 'kind:boss', 'boss:vael', 'phase:leave', 'needs:flag:boss_vael_slain', 'trigger:boss_post']))
