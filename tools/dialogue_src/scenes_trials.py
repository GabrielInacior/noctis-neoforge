"""The three trials: the last words of appetite, loneliness and zeal before the fight."""
from dialogue_lib import S, N, O, T


def t(en, pt):
    return T((en, pt))


SCENES = []
CAST = {
    'gorged_one': ('The Gorged One', 'vesper', 'a vampire who fed until nothing was left but the feeding; speaks as a list of meals'),
    'fenrath': ('Fenrath the Feral', 'frostfang', 'a wolf too long alone to remember how to come in from the cold'),
    'kael': ('Witchfinder Kael', 'dawn', 'the best student the Order ever had; burns the innocent with perfect procedure'),
}
FLAGS = {
    'gorged_name_returned': 'before the Trial of Hunger the player gave the Gorged One back the name it had eaten',
    'gorged_fed': 'before the Trial of Hunger the player fed the Gorged One',
    'fenrath_answered': 'before the fight the player answered Fenrath as one of a pack',
    'fenrath_baited': 'before the fight the player mocked Fenrath for being alone',
    'kael_questioned': 'before the fight the player made Kael doubt the paper in his hand',
    'kael_endorsed': 'before the fight the player told Kael that his burnings were just',
}
RIPPLES = {}
RUMOURS = {}

SCENES.append(S('gorged_pre', 'gorged_one', {
    'start': N(t("A butcher, a butcher's wife, a lamplighter, two nuns and the dog of the two nuns, a tenor who tasted of pears. I am sorry, I was counting. Are you somebody, or are you next?",
                 "Um açougueiro, a mulher do açougueiro, um acendedor de lampiões, duas freiras e o cachorro das duas freiras, um tenor com gosto de pera. Perdão, eu estava contando. Você é alguém, ou é o próximo?"), [
        O(t("Who was the first on your list?", "Quem foi o primeiro da sua lista?"), 'first'),
        O(t("[Hold out a blood vial.]", "[Estender um frasco de sangue.]"), 'fed', if_=['item:noctis:blood_vial*1'], show=True,
          why=t("[Blood vial] you have nothing to feed it", "[Frasco de sangue] você não tem com que dar de comer a isso"), do=['take:noctis:blood_vial*1', 'flag:gorged_fed']),
        O(t("I am the end of the list.", "Eu sou o fim da lista."), 'end_of', do=['conscience:+1']),
    ]),
    'first': N(t("The first. The first had... a blue door, and called up the stairs that supper was getting cold, and called me by a word. I ate the voice and then there was nobody who knew the word.",
                 "O primeiro. O primeiro tinha... uma porta azul, e gritava escada acima que o jantar estava esfriando, e me chamava por uma palavra. Comi a voz, e aí não sobrou ninguém que soubesse a palavra."), [
        O(t("Then it was your mother, and the word was son.", "Então era a sua mãe, e a palavra era filho."), 'named', do=['flag:gorged_name_returned', 'conscience:-2'], weight='major'),
        O(t("[Blood Puppet] Remember it for me. All of it.", "[Marionete de Sangue] Lembre para mim. Tudo."), 'all', if_=['art:blood_puppet'], show=True,
          why=t("[Blood Puppet] you need the art", "[Marionete de Sangue] você precisa da arte"), do=['conscience:+2']),
        O(t("Then die without it.", "Então morra sem ela."), 'end_of', do=['conscience:+1']),
    ]),
    'named': N(t("Son. It goes very still, all of it, down to the tendrils. Then it says, in almost a person's voice: kill me before I am hungry again, that gives you about a minute.",
                 "Filho. Aquilo fica imóvel, inteiro, até os tentáculos. Depois diz, com uma voz quase de gente: me mate antes que eu tenha fome de novo, isso lhe dá mais ou menos um minuto."), end=True, speaker='narrator'),
    'fed': N(t("The vial goes, glass and all. Another? There is another, there is always another on a person, I can hear it going round inside you.",
               "O frasco some, com vidro e tudo. Outro? Tem outro, gente sempre tem outro, eu escuto dando voltas aí dentro de você."), [
        O(t("There is no more.", "Não tem mais."), 'no_more'),
        O(t("Is this what waits for me?", "É isso que me espera?"), 'mirror', if_=['pact:vampire'], show=True,
          why=t("[Vampire] it is not your kind of ending", "[Vampiro] não é o seu tipo de fim")),
    ]),
    'no_more': N(t("There is no such thing as no more, little cousin. There is only more, and not yet.",
                   "Não existe não tem mais, priminho. Existe mais, e existe ainda não."), end=True),
    'mirror': N(t("I said some. I used to say only some, only the wicked, only on Sundays. Look at me very carefully, it is the one kindness I still have to give.",
                  "Eu dizia um pouco. Dizia só um pouco, só os maus, só aos domingos. Olhe bem para mim, é a única gentileza que ainda tenho para dar."), end=True),
    'all': N(t("Under your will it recites every meal in order, four thousand names and trades, and somewhere past the second hundred you understand that it is screaming. When you let go it is very grateful, and very angry.",
               "Sob a sua vontade ele recita cada refeição em ordem, quatro mil nomes e ofícios, e em algum ponto depois do segundo cento você entende que ele está gritando. Quando você solta, ele fica muito grato, e com muito ódio."), end=True, speaker='narrator'),
    'end_of': N(t("Nobody is the end of the list. I thought I would stop at the tenor.",
                  "Ninguém é o fim da lista. Eu achava que ia parar no tenor."), end=True),
}, tags=['faction:vesper', 'boss:gorged_one', 'phase:pre', 'kind:boss', 'trigger:boss_pre']))

SCENES.append(S('fenrath_pre', 'fenrath', {
    'start': N(t("How many. How many winters. I had a number and I kept it by scratching the rock and then the rock was full.",
                 "Quantos. Quantos invernos. Eu tinha um número e guardava riscando a pedra, e aí a pedra ficou cheia."), [
        O(t("Too many to have spent them alone.", "Muitos demais para passar sem companhia."), 'alone'),
        O(t("[Howl back to it, pack to stray.]", "[Uivar de volta, da matilha para o desgarrado.]"), 'howl', if_=['pact:werewolf'], show=True,
          why=t("[Werewolf] you have no throat for that", "[Lobisomem] você não tem garganta para isso"), do=['flag:fenrath_answered', 'conscience:-1'], weight='major'),
        O(t("No pack would have you. I can see why.", "Matilha nenhuma quis você. Dá para ver por quê."), 'bait', do=['flag:fenrath_baited', 'conscience:+2', 'grudge:+4']),
    ]),
    'alone': N(t("You speak. Speak more. No, more, anything, say the days of the week, it has been so long since a sound was aimed at me.",
                 "Você fala. Fale mais. Não, mais, qualquer coisa, diga os dias da semana, faz tanto tempo que um som não vem na minha direção."), [
        O(t("[Say the days of the week.]", "[Dizer os dias da semana.]"), 'days', do=['conscience:-1', 'flag:fenrath_answered']),
        O(t("I did not come to talk.", "Não vim conversar."), 'bait'),
    ]),
    'days': N(t("It listens with its eyes shut all the way to Sunday. Then it stands up, shaking: now fight me slowly, please, when it is over there will be nobody again.",
                "Ele escuta de olhos fechados até o domingo. Depois se levanta, tremendo: agora lute comigo devagar, por favor, quando acabar não vai ter ninguém de novo."), end=True, speaker='narrator'),
    'howl': N(t("It stops with one paw lifted. The answer it gives is a cub's, high and cracked, the call that means I am here, I am here, come and find me. Then it charges, because it does not know what comes after being found.",
                "Ele para com uma pata no ar. A resposta que dá é de filhote, aguda e rachada, o chamado que quer dizer estou aqui, estou aqui, venham me achar. Depois avança, porque não sabe o que vem depois de ser achado."), end=True, speaker='narrator'),
    'bait': N(t("They had a reason. There was a reason they shut the gate, it was a good one, ask me what it was.",
                "Eles tinham um porquê. Teve um porquê para fecharem o portão, era dos bons, me pergunte qual era."), [
        O(t("What was it?", "Qual era?"), 'reason'),
        O(t("I do not care.", "Não me interessa."), 'nobody', do=['grudge:+3']),
    ]),
    'reason': N(t("I do not remember. That is the worst, I kept the punishment all this time and I lost the crime.",
                  "Não lembro. Isso é o pior, guardei o castigo esse tempo todo e perdi o crime."), end=True),
    'nobody': N(t("No. Nobody. It is a very restful opinion, everybody has it.",
                  "Não. A ninguém. É uma opinião muito descansada, todo mundo tem."), end=True),
}, tags=['faction:frostfang', 'boss:fenrath', 'phase:pre', 'kind:boss', 'trigger:boss_pre']))

SCENES.append(S('kael_pre', 'kael', {
    'start': N(t("Good, a witness. I have here a warrant in proper form, three depositions and a sufficiency of kindling, and regulations prefer that somebody watch. Do you know of any reason this sentence should not be carried out?",
                 "Ótimo, uma testemunha. Tenho aqui um mandado em forma, três depoimentos e lenha em quantidade suficiente, e o regulamento prefere que alguém assista. Sabe de algum motivo para que esta sentença não seja cumprida?"), [
        O(t("Read me the depositions.", "Leia os depoimentos."), 'paper'),
        O(t("Aldric burned Alys Marrable on paper as good as yours.", "Aldric queimou Alys Marrable com papel tão bom quanto o seu."), 'alys', if_=['flag:aldric_read_name'], show=True,
          why=t("[Aldric's ledger] you know of no case to cite", "[Livro de Aldric] você não conhece caso nenhum para citar"), do=['flag:kael_questioned', 'conscience:-1'], weight='major'),
        O(t("None. Light it.", "Nenhum. Acenda."), 'endorse', do=['flag:kael_endorsed', 'conscience:+3', 'esteem:dawn:+6'], weight='major'),
        O(t("One. I am standing here.", "Um. Eu estou aqui."), 'obstruct'),
    ]),
    'paper': N(t("One: that the accused's bread rose on Good Friday; two: that a cow looked at her; three: that she denied the first two with suspicious composure. You smile, but each is signed, and I did not make the world in which people will sign.",
                 "Um: que o pão da acusada cresceu na Sexta-feira Santa; dois: que uma vaca olhou para ela; três: que ela negou os dois primeiros com uma calma suspeita. Você ri, mas cada um está assinado, e não fui eu que fiz o mundo em que as pessoas assinam."), [
        O(t("And how many has this paper acquitted?", "E quantos esse papel já absolveu?"), 'alys', do=['flag:kael_questioned', 'conscience:-1']),
        O(t("[Holy Water] Pour it on her. See that she does not burn.", "[Água Benta] Jogue nela. Veja que ela não queima."), 'water', if_=['art:holy_water'], show=True,
          why=t("[Holy Water] you need the art", "[Água Benta] você precisa da arte"), do=['flag:kael_questioned']),
        O(t("I have heard enough.", "Já ouvi o bastante."), 'obstruct'),
    ]),
    'alys': N(t("He turns the warrant over, as if the answer might be written on the back. When he looks up his face is perfectly calm, which is the worst thing it could be: if one of them was innocent then all of them might have been, and therefore none of them was.",
                "Ele vira o mandado, como se a resposta pudesse estar escrita no verso. Quando levanta os olhos o rosto está perfeitamente calmo, que é o pior que podia estar: se uma era inocente, todas poderiam ser, e portanto nenhuma era."), end=True, speaker='narrator'),
    'water': N(t("Water proves water; a clever devil would have prepared for water. Do you see how restful it is, to have a method that cannot be wrong?",
                 "A água prova a água; um diabo esperto teria se preparado para a água. Percebe como é repousante ter um método que não pode errar?"), [
        O(t("I see a man who is afraid to stop.", "Vejo um homem com medo de parar."), 'alys'),
        O(t("Then let us test the method on you.", "Então vamos testar o método em você."), 'obstruct', do=['conscience:+1']),
    ]),
    'endorse': N(t("Thank you. You cannot know how seldom anyone says so. I shall burn her first and then, as a courtesy and for thoroughness, I shall have to examine why you wished it.",
                   "Obrigado. Você não imagina como é raro alguém dizer isso. Vou queimá-la primeiro e depois, por cortesia e por rigor, terei de investigar por que você o desejava."), end=True),
    'obstruct': N(t("Obstruction. There is a form for that as well; hold still while I fill in your height.",
                    "Obstrução. Também há formulário para isso; não se mexa enquanto preencho a sua altura."), end=True),
}, tags=['faction:dawn', 'boss:kael', 'phase:pre', 'kind:boss', 'trigger:boss_pre']))
