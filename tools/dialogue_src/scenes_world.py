"""Scenes of the world families: supply, defence, relic, rivalry, and asking about a Nemesis."""
from dialogue_lib import S, N, O, T

SCENES = []

# ------------------------------------------------------------------ Supply: the settlement runs short
SCENES.append(S('supply_offer', 'giver', {
    'start': N(T(('We are running short of {item}. {count} would keep {place} through the month; without it, people will start to leave, or to die. Can you bring it?',
                  'Estamos ficando sem {item}. {count} manteriam {place} durante o mês; sem isso, o povo vai começar a partir, ou a morrer. Você consegue trazer?')), [
        O(T(('I will bring {count} {item}.', 'Vou trazer {count} de {item}.')), 'accepted', do=['quest.start:supply'], weight='major'),
        O(T(('I have some with me now.', 'Tenho um pouco comigo agora.')), 'deliver', if_=['item:minecraft:iron_ingot*1'], show=True,
          why=T(('[Carrying the goods] you have none', '[Com as mercadorias] você não tem')), do=['quest.advance:supply']),
        O(T(('Why is it short?', 'Por que está faltando?')), 'why'),
        O(T(('Not now.', 'Agora não.')), 'end'),
    ]),
    'why': N(T(('The road is bad. {fact} The caravans turn back before they reach us, and no one blames them.',
                'A estrada está ruim. {fact} As caravanas voltam antes de chegar até nós, e ninguém as culpa.')), [
        O(T(('Then I will bring it myself.', 'Então eu mesmo trago.')), 'accepted', do=['quest.start:supply'], weight='major'),
        O(T(('That is a hard road. Find someone else.', 'É uma estrada difícil. Procure outra pessoa.')), 'end'),
    ]),
    'accepted': N(T(('Bless you, {player}. The infirmary, the forge, the watch, they will all know your name. Bring it to {npc}; I will see it is counted.',
                     'Que Deus lhe pague, {player}. A enfermaria, a forja, a guarda, todos vão saber o seu nome. Traga a {npc}; vou cuidar para que seja contado.')), end=True),
    'deliver': N(T(('Already? Good. Good. Set it on the table, I will count it, and we will see what is owed.',
                    'Já? Ótimo. Ótimo. Ponha na mesa, eu conto, e vemos o que é devido.')), end=True),
}, tags=['supply']))

# ------------------------------------------------------------------ Defence: riders on the road
SCENES.append(S('defence_warning', 'giver', {
    'start': N(T(('Riders on the old road. Our scouts counted twenty, and a banner I do not like. They will be at the gate by dusk, or the dusk after.',
                  'Cavaleiros na estrada velha. Nossos batedores contaram vinte, e um estandarte de que não gosto. Chegam ao portão ao anoitecer, ou no anoitecer seguinte.')), [
        O(T(('I will stand with you.', 'Fico com vocês.')), 'stand', do=['quest.start:defence'], weight='major'),
        O(T(('What do you need?', 'O que vocês precisam?')), 'needs'),
        O(T(('Who leads them?', 'Quem os lidera?')), 'leader', if_=['nemesis:exists']),
        O(T(('Not my fight. I will leave.', 'Não é a minha luta. Vou embora.')), 'leave', do=['esteem:-2'], weight='major'),
    ]),
    'needs': N(T(('Arrows, silver, bandages, and a second pair of hands on the east wall. If you can lay a trap at the ford, better still.',
                  'Flechas, prata, ataduras, e mais um par de mãos na muralha leste. Se você puder armar uma armadilha no vau, melhor ainda.')), [
        O(T(('I will stand with you.', 'Fico com vocês.')), 'stand', do=['quest.start:defence'], weight='major'),
        O(T(('That is more than I can give.', 'É mais do que posso dar.')), 'end'),
    ]),
    'leader': N(T(('{nemesis}. The kind that does not retreat and does not forget. If it falls at our gate, the others will scatter. If it does not, we will not need a gate.',
                   '{nemesis}. Do tipo que não recua e não esquece. Se cair no nosso portão, os outros se dispersam. Se não cair, não vamos precisar de portão.')), [
        O(T(('Then I will take it myself.', 'Então eu cuido dele.')), 'stand', do=['quest.start:defence', 'flag:defend_target_leader'], weight='major'),
        O(T(('I will hold the wall. Someone else can have the glory.', 'Seguro a muralha. Outro pode ficar com a glória.')), 'stand', do=['quest.start:defence'], weight='major'),
    ]),
    'stand': N(T(('Then we stand together. Take a post. When the horn sounds, no one runs.', 'Então ficamos juntos. Assuma um posto. Quando a corneta soar, ninguém corre.')), end=True),
    'leave': N(T(('Then go. I will remember it, though I will not blame you for it.', 'Então vá. Vou lembrar disso, embora não o culpe.')), end=True),
}, tags=['defence']))

# ------------------------------------------------------------------ Relic: the seal lies in the ruins
SCENES.append(S('relic_offer', 'giver', {
    'start': N(T(('Our chapel lost its seal in the fall of {place}. It lies in the vault below. We cannot reach it, and I will not send the young to die for stone and wax.',
                  'Nossa capela perdeu o selo na queda de {place}. Está no cofre lá embaixo. Não conseguimos chegar, e não vou mandar os jovens morrer por pedra e cera.')), [
        O(T(('I will fetch it.', 'Eu o busco.')), 'accepted', do=['quest.start:relic'], weight='major'),
        O(T(('What is it worth to you?', 'Quanto vale para vocês?')), 'worth'),
        O(T(('Is it guarded?', 'É vigiado?')), 'guard'),
        O(T(('Leave it to the dead.', 'Deixe-o para os mortos.')), 'end'),
    ]),
    'worth': N(T(('More than I can say. {reward}. And the seal itself, once it has been blessed, will belong to the one who brought it home.',
                  'Mais do que consigo dizer. {reward}. E o próprio selo, depois de abençoado, pertencerá a quem o trouxe de volta.')), [
        O(T(('Then I will fetch it.', 'Então eu o busco.')), 'accepted', do=['quest.start:relic'], weight='major'),
        O(T(('Not for that.', 'Não por isso.')), 'end'),
    ]),
    'guard': N(T(('Whatever lives there now. {fact} Take light, take silver, and take care.',
                  'O que quer que viva lá agora. {fact} Leve luz, leve prata, e leve cuidado.')), [
        O(T(('I will fetch it.', 'Eu o busco.')), 'accepted', do=['quest.start:relic'], weight='major'),
        O(T(('That is too much risk.', 'É risco demais.')), 'end'),
    ]),
    'accepted': N(T(('Go, then. And if the dead ask you to stay, do not answer.', 'Vá, então. E se os mortos lhe pedirem para ficar, não responda.')), end=True),
}, tags=['relic']))

# ------------------------------------------------------------------ Rivalry: two want one seat
SCENES.append(S('rivalry_offer', 'npc', {
    'start': N(T(('You have the look of someone who knows how things are done. Elda wants the seat that {nemesis} holds. I want Elda not to have it. You see where this is going.',
                  'Você tem cara de quem sabe como as coisas são feitas. Elda quer o assento que {nemesis} ocupa. Eu quero que Elda não o tenha. Você vê onde isso vai dar.')), [
        O(T(('I will see that Elda is delayed.', 'Cuido para que Elda se atrase.')), 'delay', do=['quest.start:rivalry', 'flag:sabotaged_elda', 'conscience:+1'], weight='major'),
        O(T(('I will see that she is made stronger.', 'Cuido para que ela fique mais forte.')), 'back', do=['quest.start:rivalry', 'flag:backed_elda_rival'], weight='major'),
        O(T(('I will tell Elda what you asked.', 'Vou contar a Elda o que você pediu.')), 'betray', do=['flag:betrayed_plotter', 'esteem:-3', 'conscience:-1'], weight='defining',
          confirm=T(('You will earn Elda\'s trust and lose this one\'s for good. This cannot be undone.',
                     'Você vai ganhar a confiança de Elda e perder a deste para sempre. Isso não pode ser desfeito.'))),
        O(T(('I want no part of this.', 'Não quero participar disso.')), 'end'),
    ]),
    'delay': N(T(('A poisoned cup, a missing mount, a rumour in the wrong ear. I leave the means to you. Mind that nothing leads back to me.',
                  'Um cálice envenenado, uma montaria que some, um boato no ouvido errado. Deixo os meios com você. Cuide para que nada leve de volta a mim.')), end=True),
    'back': N(T(('An odd choice, and a brave one. If you help her win, she will owe you. If you help her fail, we will both be rid of her.',
                 'Uma escolha estranha, e corajosa. Se você a ajudar a vencer, ela lhe deverá. Se a ajudar a fracassar, nos livramos dela.')), end=True),
    'betray': N(T(('You would. Of course you would. Go on, then. I will remember how you do business.', 'Claro que faria. Claro. Vá, então. Vou lembrar de como você faz negócios.')), end=True),
}, tags=['rivalry']))

# ------------------------------------------------------------------ Ask about a Nemesis (the gossip that teaches a trait)
SCENES.append(S('topic_nemesis', 'npc', {
    'start': N(T(('{nemesis}? Do not say that name so loudly. {fact}', '{nemesis}? Não diga esse nome tão alto. {fact}')), [
        O(T(('Where was it last seen?', 'Onde foi visto pela última vez?')), 'where'),
        O(T(('What is its weakness?', 'Qual é o ponto fraco?')), 'weak', if_=['knowledge:nemesis>=2'], show=True,
          why=T(('[Know it better] fight it, or ask an informant', '[Conhecer melhor] lute contra ele, ou pergunte a um informante'))),
        O(T(('Why does everyone fear it?', 'Por que todos o temem?')), 'fear'),
        O(T(('Thank you.', 'Obrigado.')), 'end', do=['flag:asked_nemesis']),
    ]),
    'where': N(T(('Near {place}, they say. Not this week, maybe. I would not go looking, and I would not go unarmed.', 'Perto de {place}, dizem. Esta semana, talvez não. Eu não iria procurar, e não iria desarmado.')), [
        O(T(('Anything else?', 'Mais alguma coisa?')), 'start'),
        O(T(('Thank you.', 'Obrigado.')), 'end', do=['flag:asked_nemesis']),
    ]),
    'weak': N(T(('You have a sharp eye. I will tell you one thing, because you have earned it: {fact}', 'Você tem olho aguçado. Vou lhe contar uma coisa, porque você mereceu: {fact}')), [
        O(T(('That helps. Thank you.', 'Isso ajuda. Obrigado.')), 'end', do=['flag:asked_nemesis']),
    ]),
    'fear': N(T(('Because it does not tire, it does not forgive, and it does not forget a face. Mine is not so interesting, but yours might be.',
                 'Porque não se cansa, não perdoa, e não esquece um rosto. O meu não é tão interessante, mas o seu pode ser.')), [
        O(T(('Anything else?', 'Mais alguma coisa?')), 'start'),
        O(T(('Thank you.', 'Obrigado.')), 'end', do=['flag:asked_nemesis']),
    ]),
}, tags=['topic']))
