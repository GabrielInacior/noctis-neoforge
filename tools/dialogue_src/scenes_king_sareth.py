"""Sareth the Unburnt, king of the Cinder Pact: ash and exhaustion. Taunt, last words, and the man who held his cup."""
from dialogue_lib import S, N, O, T


def t(en, pt):
    return T((en, pt))


SCENES = []
CAST = {
    'sareth': ('Sareth the Unburnt, King of the Cinder Pact', 'cinder', 'hoarse, short, too tired to threaten well; kept upright by rites long after he wanted to lie down'),
    'sareth_cupbearer': ('Oren, cupbearer of Sareth', 'cinder', 'old servant with burnt fingertips who held the king his water for ninety years and does not know what to do with his hands'),
}
FLAGS = {
    'sareth_read_names': 'The player read names from the ashbook to Sareth before the fight.',
    'sareth_offered_rest': 'The player told Sareth that they had come to let him rest.',
    'sareth_took_wages': 'The player accepted payment from Sareth to kill him.',
    'sareth_ashes_named': 'At his death the player had Sareth buried under the names of those he burned.',
    'sareth_ashes_forged': 'At his death the player sent the ashes of Sareth to the forge, to be made into something useful.',
    'sareth_ashes_scattered': 'At his death the player scattered Sareth unmarked in the Ember Fen.',
    'sareth_kethra_spared': 'The player chose to tell no one that Kethra held a dead man upright.',
    'sareth_kethra_named': 'The player chose to make it known that Kethra ruled through a propped corpse.',
    'sareth_cupbearer_kept': 'The player sent the old cupbearer to tend the grave or the fire.',
}
RIPPLES = {}
RUMOURS = {
    'sareth_names_read': ("They say someone stood in the Cinder Palace and read the burned their own names, and the king sat still until it was done.", "Dizem que alguém se pôs de pé no Palácio de Cinzas e leu aos queimados os próprios nomes, e o rei ficou quieto até o fim."),
    'sareth_propped_king': ("For years the orders came down from a king who could not lift his own head. Ask who was moving his mouth.", "Por anos as ordens desceram de um rei que não erguia a própria cabeça. Pergunte quem lhe mexia a boca."),
}

SCENES.append(S('sareth_pre', 'sareth', {
    'start': N(t("Sit, if you like. It takes me some time to stand, and it would shame us both to fight before I have finished doing it.",
                 "Sente, se quiser. Levo um tempo para ficar de pé, e seria uma vergonha para nós dois lutar antes de eu terminar."), [
        O(t("Stand, then. I want to kill a king, not a chair.", "Então levante. Vim matar um rei, não uma cadeira."), 'fight', do=['grudge:+1'], weight='minor'),
        O(t("You look as if you have wanted this for a long time.", "Você tem cara de quem espera por isto há muito tempo."), 'rest', do=['flag:sareth_offered_rest', 'conscience:-1'], weight='minor'),
        O(t("[Ashbook] Anna Tell. Piers Rowan. The twins from Fen Gate.", "[Livro de cinzas] Anna Tell. Piers Rowan. Os gêmeos da Porta do Brejo."), 'names', if_=['flag:cormac_ashbook_known'], show=True,
          why=t("[Secret] you do not know who he burned", "[Segredo] você não sabe quem ele mandou queimar")),
        O(t("What would you pay to lose?", "Quanto você pagaria para perder?"), 'bargain', do=['conscience:+1']),
    ]),
    'rest': N(t("Ninety years. I lie down and they chant, and I am upright again before the dream starts. Do you know what I would give for one dream.",
                "Noventa anos. Eu me deito e eles entoam, e estou de pé de novo antes que o sonho comece. Você sabe o que eu daria por um sonho."), [
        O(t("Then I will be thorough.", "Então vou fazer bem feito."), 'fight', do=['conscience:-1', 'esteem:cinder:+3']),
        O(t("You have not earned one.", "Você não mereceu nenhum."), 'fight', do=['conscience:+1', 'grudge:+2']),
    ]),
    'names': N(t("Piers Rowan had a stammer. He tried to ask me why, and I had the wood lit before he got past the first letter. I have been waiting for him to finish the word ever since.",
                 "Piers Rowan gaguejava. Tentou me perguntar por quê, e mandei acender a lenha antes que ele passasse da primeira letra. Desde então espero que ele termine a palavra."), [
        O(t("Listen to the rest of them, then.", "Então escute o resto deles."), 'read', do=['flag:sareth_read_names', 'conscience:-1', 'esteem:cinder:-4', 'rumour:sareth_names_read'], weight='major'),
        O(t("Ask him yourself. I am sending you.", "Pergunte a ele. Estou mandando você para lá."), 'fight', do=['conscience:+1']),
    ]),
    'read': N(t("Do not hurry them. I burned them in a hurry. Read them all, and then I will get up, and you will do the thing you came for.",
                "Não os apresse. Eu os queimei às pressas. Leia todos, e depois eu me levanto, e você faz o que veio fazer."), end=True),
    'bargain': N(t("Everything in the east room. Opals, deeds, a very ugly clock. Take it now; if I pay you afterwards somebody will contest the will.",
                   "Tudo o que há na sala leste. Opalas, escrituras, um relógio muito feio. Leve agora; se eu pagar depois, alguém contesta o testamento."), [
        O(t("Done. I always finish paid work.", "Feito. Trabalho pago eu sempre termino."), 'wages', do=['flag:sareth_took_wages', 'conscience:+1', 'give:noctis:cinder_opal*3'], weight='major'),
        O(t("Keep it. This one I will do for nothing.", "Fique com tudo. Este eu faço de graça."), 'fight', do=['conscience:-1']),
    ]),
    'wages': N(t("First honest contract signed in this palace since it was built. Come on, then. Earn it.",
                 "O primeiro contrato honesto assinado neste palácio desde a fundação. Venha, então. Faça por merecer."), end=True),
    'fight': N(t("What burns, remains. Let us find out what is left when even that is tired.",
                 "O que queima, permanece. Vejamos o que sobra quando até isso se cansa."), end=True),
}, tags=['char:sareth', 'faction:cinder', 'kind:boss', 'boss:sareth', 'phase:pre', 'trigger:boss_pre']))

SCENES.append(S('sareth_post', 'sareth', {
    'start': N(t("Is that. Is it dark. Do not light anything, please, whoever you are.",
                 "Isso é. Está escuro. Não acenda nada, por favor, seja você quem for."), [
        O(t("It is dark. You can sleep.", "Está escuro. Pode dormir."), 'ashes', do=['conscience:-1']),
        O(t("Not yet. Who inherits your crimes?", "Ainda não. Quem herda os seus crimes?"), 'heir'),
        O(t("[Kethra] You died years ago. Somebody would not let you finish.", "[Kethra] Você morreu há anos. Alguém não deixou você terminar."), 'kethra', if_=['flag:kethra_sareth_burnt'], show=True,
          why=t("[Secret] you do not know what held him upright", "[Segredo] você não sabe o que o mantinha de pé")),
    ]),
    'heir': N(t("Nobody. That is my gift to them. The curse is that they will go looking for someone, and they will find somebody worse rested than I was.",
                "Ninguém. É o meu presente para eles. A maldição é que vão procurar alguém, e vão achar alguém que dormiu ainda menos do que eu."), [
        O(t("Then decide nothing more. I will see to your ashes.", "Então não decida mais nada. Eu cuido das suas cinzas."), 'ashes'),
    ]),
    'kethra': N(t("She spat in the coals and dragged me back, every night, because a Pact with a king is not for sale. Do not hate her. She was so frightened of the morning after this one.",
                  "Ela cuspia nas brasas e me arrastava de volta, toda noite, porque um Pacto com rei não se vende. Não a odeie. Ela tinha tanto medo da manhã depois desta."), [
        O(t("Then it dies with you. Nobody will hear it from me.", "Então isso morre com você. De mim ninguém vai saber."), 'ashes', do=['flag:sareth_kethra_spared', 'conscience:-1', 'esteem:cinder:+8'], weight='major'),
        O(t("Everyone will hear it. She does not get to keep the throne warm.", "Todos vão saber. Ela não vai ficar guardando o trono quente."), 'ashes', do=['flag:sareth_kethra_named', 'conscience:+2', 'esteem:cinder:-10', 'rumour:sareth_propped_king', 'quest.start:succession'], weight='major'),
    ]),
    'ashes': N(t("He says there is a field and that it is raining on it, and then he weighs no more than a winter coat. The Cinder Pact will ask you what is to be done with him, and will obey, because nobody else in the hall can bear to choose.",
                 "Ele diz que há um campo e que está chovendo nele, e então não pesa mais que um casaco de inverno. O Pacto das Cinzas vai perguntar o que fazer com ele, e vai obedecer, porque mais ninguém no salão suporta escolher."), speaker='narrator', options=[
        O(t("Bury him under the names of everyone he burned.", "Enterrem-no debaixo dos nomes de todos os que ele queimou."), 'named', do=['flag:sareth_ashes_named', 'conscience:-2', 'give:noctis:spirit_pearl*2'], weight='major'),
        O(t("Take him to the forge. Make nails for poor houses.", "Levem-no à forja. Façam pregos para casa de pobre."), 'forged', do=['flag:sareth_ashes_forged', 'conscience:+1', 'esteem:cinder:+10', 'give:noctis:cinder_opal*4'], weight='major'),
        O(t("Scatter him in the Fen. No stone.", "Espalhem-no no brejo. Sem lápide."), 'fen', do=['flag:sareth_ashes_scattered', 'esteem:cinder:-3']),
    ]),
    'named': N(t("It takes the masons until spring to cut all of them. His own name goes last, at the bottom, where the grass will cover it first.",
                 "Os canteiros levam até a primavera para talhar todos. O nome dele vai por último, embaixo, onde o mato há de cobrir primeiro."), speaker='narrator', end=True),
    'forged': N(t("Four thousand nails. For years afterwards there are roofs in Forge City that hold in any gale, and nobody under them knows whom to thank.",
                  "Quatro mil pregos. Por anos haverá telhados na Cidade-Forja que resistem a qualquer vendaval, e ninguém debaixo deles sabe a quem agradecer."), speaker='narrator', end=True),
    'fen': N(t("The wind takes him without ceremony. It is the first thing in ninety years to move him without asking him to get up.",
               "O vento o leva sem cerimônia. É a primeira coisa em noventa anos que o move sem lhe pedir que se levante."), speaker='narrator', end=True),
}, tags=['char:sareth', 'faction:cinder', 'kind:boss', 'boss:sareth', 'phase:post', 'needs:flag:boss_sareth_slain', 'trigger:boss_post']))

SCENES.append(S('sareth_leave', 'sareth_cupbearer', {
    'start': N(t("I brought his water. It is this hour, I always bring his water at this hour. Would you tell me where I am meant to put it down?",
                 "Trouxe a água dele. Deu a hora, e eu sempre trago a água dele a esta hora. Por caridade, onde é que eu ponho isto agora?"), [
        O(t("Drink it yourself. You have been standing a long time too.", "Beba você. Faz muito tempo que também está de pé."), 'drink', do=['conscience:-1', 'esteem:cinder:+3']),
        O(t("Pour it on the coals.", "Derrame nas brasas."), 'coals', do=['conscience:+1', 'give:noctis:grave_dust*3']),
        O(t("[The names] Take it to his grave, and read them while it soaks in.", "[Os nomes] Leve ao túmulo dele, e leia os nomes enquanto a terra bebe."), 'grave', if_=['flag:sareth_ashes_named'], show=True,
          why=t("[Burial] only if he lies under their names", "[Enterro] só se ele jaz debaixo dos nomes deles")),
    ]),
    'drink': N(t("Ninety years I carried it and I never knew. It is terrible water.",
                 "Noventa anos carregando e eu nunca soube. É uma água péssima."), [
        O(t("Then go and find out what you like.", "Então vá descobrir do que você gosta."), 'likes'),
    ]),
    'likes': N(t("Beer, possibly. I have suspected beer since I was a young man.",
                 "Cerveja, talvez. Desconfio da cerveja desde que eu era moço."), end=True),
    'coals': N(t("It hisses like he used to when his knees hurt. I think I will stay until it stops.",
                 "Chia feito ele quando doíam os joelhos. Acho que vou ficar até parar."), end=True),
    'grave': N(t("Every day, at this hour. Good. A man should not be left without something tedious to do.",
                 "Todo dia, a esta hora. Bom. Não se deve deixar um homem sem alguma coisa tediosa para fazer."), [
        O(t("Then go. You will be late.", "Então vá. Vai se atrasar."), 'end', do=['flag:sareth_cupbearer_kept']),
    ]),
}, tags=['char:sareth_cupbearer', 'faction:cinder', 'kind:boss', 'boss:sareth', 'phase:leave', 'needs:flag:boss_sareth_slain', 'trigger:boss_post']))
