"""Core scenes: the generated quest families' offers and turn-ins, written by hand where the choice matters."""
from dialogue_lib import S, N, O, T

SCENES = []

# ------------------------------------------------------------------ Hunt: a Nemesis is bleeding a faction
SCENES.append(S('hunt_offer', 'giver', {
    'start': N(T(('{nemesis}, {rank} of our enemies, has taken our people one by one. We buried the last of them yesterday. Will you end it?',
                  '{nemesis}, {rank} dos nossos inimigos, tem levado o nosso povo, um a um. Enterramos o último ontem. Você vai acabar com isso?')), [
        O(T(('I will hunt {nemesis}.', 'Vou caçar {nemesis}.')), 'accepted', do=['quest.start:hunt'], weight='major'),
        O(T(('Tell me what you know about {nemesis}.', 'Conte o que sabe sobre {nemesis}.')), 'intel', if_=['nemesis:exists']),
        O(T(('What is the reward?', 'Qual é a recompensa?')), 'reward'),
        O(T(('That is not my fight.', 'Essa luta não é minha.')), 'declined', do=['esteem:-1']),
    ]),
    'intel': N(T(('We know the habits, not the heart. {fact} Whatever else you hear is rumour, and rumour is what got us here.',
                  'Conhecemos os hábitos, não o coração. {fact} O resto que você ouvir é boato, e foi o boato que nos trouxe até aqui.')), [
        O(T(('Then I will find out the rest myself.', 'Então descubro o resto sozinho.')), 'accepted', do=['quest.start:hunt'], weight='major'),
        O(T(('What is the reward?', 'Qual é a recompensa?')), 'reward'),
        O(T(('I need more than this.', 'Preciso de mais do que isso.')), 'declined'),
    ]),
    'reward': N(T(('{reward}. And the gratitude of {faction}, which is worth more than the coin, though it will not buy bread.',
                   '{reward}. E a gratidão de {faction}, que vale mais do que o dinheiro, embora não compre pão.')), [
        O(T(('Agreed. I will hunt {nemesis}.', 'Fechado. Vou caçar {nemesis}.')), 'accepted', do=['quest.start:hunt'], weight='major'),
        O(T(('Not for that price.', 'Não por esse preço.')), 'haggle', if_=['esteem>=10'], show=True,
          why=T(('[Esteem 10] they must trust you', '[Estima 10] eles precisam confiar em você'))),
        O(T(('I will think about it.', 'Vou pensar.')), 'end'),
    ]),
    'haggle': N(T(('You drive a hard bargain, {player}. Very well, a share more, and you will not ask again.',
                   'Você barganha duro, {player}. Está bem, um pouco mais, e não vai pedir de novo.')), [
        O(T(('That will do. I will hunt {nemesis}.', 'Serve. Vou caçar {nemesis}.')), 'accepted', do=['quest.start:hunt', 'flag:hunt_haggled'], weight='major'),
        O(T(('Forget it.', 'Esqueça.')), 'end'),
    ]),
    'accepted': N(T(('Go carefully. {nemesis} does not fight fair, and the dead cannot collect. Come back to {npc} when it is done.',
                     'Vá com cuidado. {nemesis} não luta limpo, e os mortos não cobram recompensa. Volte a {npc} quando terminar.')), end=True),
    'declined': N(T(('Then someone else will pay for it. I hope you can live with that.',
                     'Então outro pagará por isso. Espero que você consiga viver com isso.')), end=True),
}, tags=['hunt']))

SCENES.append(S('hunt_report', 'giver', {
    'start': N(T(('You have it? Then it is true. {nemesis} is dead. The whole place sighed when the news came in.',
                  'Você tem? Então é verdade. {nemesis} morreu. O lugar inteiro suspirou quando a notícia chegou.')), [
        O(T(('Here is the trophy. Take it.', 'Aqui está o troféu. Pegue.')), 'handed', do=['take:noctis:nemesis_trophy*1', 'quest.complete:hunt', 'esteem:+6'], weight='major'),
        O(T(('I keep the trophy. The reward, please.', 'Fico com o troféu. A recompensa, por favor.')), 'kept', do=['quest.complete:hunt', 'esteem:+2', 'flag:kept_trophy'], weight='minor'),
        O(T(('It is not as simple as that.', 'Não é tão simples assim.')), 'complicated', if_=['flag:spared_nemesis'], show=True,
          why=T(('[Spared] you let it live', '[Poupado] você o deixou viver'))),
    ]),
    'handed': N(T(('Then it goes on the wall where all of us can see it. {reward}. And one thing more: the door is open to you here, now.',
                   'Então ele vai para a parede, onde todos podem ver. {reward}. E mais uma coisa: a porta daqui está aberta para você, agora.')), end=True),
    'kept': N(T(('As you like. A hunter has a right to what he takes. {reward}. But do not ask me to look at it.',
                 'Como quiser. Um caçador tem direito ao que toma. {reward}. Mas não me peça para olhar para ele.')), end=True),
    'complicated': N(T(('You let it go? After what it did? Tell me why, {player}, and tell it well.',
                        'Você o deixou ir? Depois do que ele fez? Diga por quê, {player}, e diga bem.')), [
        O(T(('It begged. I believed it.', 'Ele implorou. Eu acreditei.')), 'mercy', do=['conscience:-1', 'flag:vouched_mercy', 'ripple:6d:nemesis_returns'], weight='major'),
        O(T(('It will serve us better alive.', 'Vai nos servir melhor vivo.')), 'cold', do=['conscience:+1', 'flag:vouched_cold', 'ripple:4d:nemesis_returns'], weight='major'),
        O(T(('I changed my mind. Forget it.', 'Mudei de ideia. Esqueça.')), 'end'),
    ]),
    'mercy': N(T(('Mercy. It is a rare coin. Be sure the one who receives it does not spend it on a knife.',
                  'Misericórdia. É uma moeda rara. Cuide para que quem a recebe não a gaste numa faca.')), end=True),
    'cold': N(T(('Cold sums. They are the only ones that never lie. You will answer for it if you are wrong.',
                 'Contas frias. São as únicas que nunca mentem. Você responderá por isso, se estiver errado.')), end=True),
}, tags=['hunt']))

# ------------------------------------------------------------------ Succession: a seat is empty
SCENES.append(S('succession', 'giver', {
    'start': N(T(('The seat stands empty, and the {faction} cannot sit still for long. Two will claim it. Elda, who is merciless and wins. Marta, who is kind and endures. Whom do you back?',
                  'O assento está vazio, e {faction} não aguenta ficar parada por muito tempo. Dois vão reivindicá-lo. Elda, que é implacável e vence. Marta, que é gentil e resiste. Quem você apoia?')), [
        O(T(('Elda. Strength decides.', 'Elda. A força decide.')), 'elda', do=['flag:backed_elda', 'conscience:+1', 'esteem:+4', 'ripple:7d:succession_resolves'], weight='major'),
        O(T(('Marta. Mercy has its own strength.', 'Marta. A misericórdia tem a sua própria força.')), 'marta', do=['flag:backed_marta', 'conscience:-1', 'esteem:+4', 'ripple:7d:succession_resolves'], weight='major'),
        O(T(('I back neither.', 'Não apoio nenhuma das duas.')), 'neither', do=['flag:backed_none']),
        O(T(('[Dominate] Make them settle it quietly.', '[Dominar] Fazer com que resolvam isso em silêncio.')), 'dominated', if_=['art:dominate'], show=True,
          why=T(('[Dominate] you need the art', '[Dominar] você precisa da arte')), do=['flag:backed_none', 'ripple:3d:succession_resolves'], weight='major'),
    ]),
    'elda': N(T(('Elda. Yes, I thought you would. She will remember who stood by her when it was not yet safe, and she remembers, believe me, the other kind of thing as well.',
                 'Elda. Sim, eu imaginei. Ela vai lembrar de quem ficou ao seu lado quando ainda não era seguro, e também lembra, acredite, do outro tipo de coisa.')), end=True),
    'marta': N(T(('Marta. A gentler seat, and a slower one. Some will call it weakness; give them time, and they will call it wisdom.',
                  'Marta. Um assento mais gentil, e mais lento. Alguns vão chamar de fraqueza; dê tempo, e vão chamar de sabedoria.')), end=True),
    'neither': N(T(('Neutral hands. A rare luxury, and a lonely one. Do not be surprised when neither of them thanks you.',
                    'Mãos neutras. Um luxo raro, e solitário. Não se surpreenda se nenhuma delas lhe agradecer.')), end=True),
    'dominated': N(T(('They bowed their heads and agreed to settle it over wine. I did not see how. I did not ask. That is the best kind of favour.',
                      'Baixaram a cabeça e concordaram em resolver isso com vinho. Não vi como. Não perguntei. Esse é o melhor tipo de favor.')), end=True),
}, tags=['succession']))

# ------------------------------------------------------------------ Amends: you are hated, you want to be forgiven
SCENES.append(S('amends', 'giver', {
    'start': N(T(('You have a nerve, coming here. Every one of us knows what you did. Why should I hear a word?',
                  'Você tem coragem de vir aqui. Todos nós sabemos o que fez. Por que eu ouviria uma palavra?')), [
        O(T(('Because I am here to answer for it.', 'Porque vim aqui para responder por isso.')), 'confess', weight='major'),
        O(T(('I brought tribute.', 'Trouxe um tributo.')), 'tribute', if_=['item:minecraft:emerald*8'], show=True,
          why=T(('[8 emeralds] you have too little', '[8 esmeraldas] você tem pouco')), weight='major'),
        O(T(('It was not me. It was the other clan.', 'Não fui eu. Foi o outro clã.')), 'blame', weight='defining',
          confirm=T(('Lying to them may buy time, and it will cost you if the truth surfaces. This cannot be undone.',
                     'Mentir para eles pode comprar tempo, e vai lhe custar se a verdade vier à tona. Isso não pode ser desfeito.'))),
        O(T(('I owe you nothing.', 'Não lhe devo nada.')), 'end'),
    ]),
    'confess': N(T(('Hm. A guilty man who says so. We have a place for those, if he works for it. There are three tasks. Do them, and we will see what the elder says.',
                    'Hm. Um culpado que admite. Temos um lugar para esses, se ele trabalhar. São três tarefas. Faça-as, e veremos o que o ancião diz.')), [
        O(T(('Tell me the tasks.', 'Diga as tarefas.')), 'tasks', do=['quest.start:amends', 'grudge:-6', 'esteem:+3'], weight='major'),
        O(T(('Not today.', 'Hoje não.')), 'end'),
    ]),
    'tasks': N(T(('First, make good what was lost. Second, speak the name of the one you wronged, and mean it. Third, show us your back to the enemy. The elder will know if you lie.',
                  'Primeiro, repare o que foi perdido. Segundo, diga o nome de quem você prejudicou, e fale a sério. Terceiro, mostre-nos as costas para o inimigo. O ancião saberá se você mentir.')), end=True),
    'tribute': N(T(('Coin. Hm. It will do for the clerk; it will not do for the dead. Leave it on the table, and say nothing more.',
                    'Moedas. Hm. Servem para o escrivão; não servem para os mortos. Deixe na mesa e não diga mais nada.')), [
        O(T(('Take it.', 'Tome.')), 'taken', do=['take:minecraft:emerald*8', 'grudge:-4', 'esteem:+1'], weight='major'),
        O(T(('On second thought, I will keep it.', 'Pensando bem, fico com ele.')), 'end'),
    ]),
    'taken': N(T(('Good. It does not mean forgiveness. It means we have stopped keeping score for a while.',
                  'Bom. Isso não significa perdão. Significa que paramos de contar os pontos por um tempo.')), end=True),
    'blame': N(T(('The other clan? Interesting. Interesting. We will look into it, and it will go badly for you if we find nothing.',
                  'O outro clã? Interessante. Interessante. Vamos investigar, e vai ficar feio para você se não acharmos nada.')), end=True,
       ),
}, tags=['amends']))

# ------------------------------------------------------------------ Masquerade: someone saw
SCENES.append(S('masquerade_witness', 'npc', {
    'start': N(T(('You. You were at the well last night. I saw what you did. I saw your face change. What are you?',
                  'Você. Estava no poço ontem à noite. Eu vi o que fez. Vi o seu rosto mudar. O que você é?')), [
        O(T(('Deny it. Call it a trick of the light.', 'Negar. Dizer que foi um truque da luz.')), 'deny'),
        O(T(('Tell anyone, and I will know.', 'Se contar a alguém, eu saberei.')), 'threat', do=['conscience:+1', 'ripple:3d:witness_talks'], weight='major'),
        O(T(('Silence. Silence for good.', 'Silêncio. Silêncio para sempre.')), 'kill', weight='defining',
          confirm=T(('This is murder, and the Masquerade will not forgive the next one. This cannot be undone.',
                     'Isto é assassinato, e a Máscara não perdoará o próximo. Isso não pode ser desfeito.')),
          do=['conscience:+2', 'flag:murdered_witness']),
        O(T(('Come with me. I will explain.', 'Venha comigo. Eu explico.')), 'explain', do=['conscience:-1', 'flag:told_truth'], weight='major'),
    ]),
    'deny': N(T(('A trick of the light. Then say it plainly: what did I see?', 'Um truque da luz. Então diga com todas as letras: o que eu vi?')), [
        O(T(('You were mistaken. It was the lantern.', 'Você se enganou. Era o lampião.')), 'lie', do=['flag:lied_witness']),
        O(T(('[Dominate] You saw nothing.', '[Dominar] Você não viu nada.')), 'dominate', if_=['art:dominate'], show=True,
          why=T(('[Dominate] you need the art', '[Dominar] você precisa da arte')), do=['flag:dominated_witness', 'conscience:+1'], weight='major'),
        O(T(('Never mind. Forget I spoke.', 'Deixa para lá. Esqueça que falei.')), 'start'),
    ]),
    'lie': N(T(('The lantern. Yes. Yes, of course. The lantern. I will not say anything. Please do not look at me like that.',
                'O lampião. Sim. Sim, claro. O lampião. Não vou dizer nada. Por favor, não me olhe assim.')), end=True),
    'dominate': N(T(('I... saw nothing. The well. The well was dry. Nothing happened. Excuse me, I forgot what I came for.',
                     'Eu... não vi nada. O poço. O poço estava seco. Nada aconteceu. Com licença, esqueci o que vim fazer.')), end=True),
    'threat': N(T(('I understand. I understand. Please. I have children.',
                   'Entendo. Entendo. Por favor. Tenho filhos.')), end=True),
    'kill': N(T(('No, wait, you do not have to, I will not-', 'Não, espere, você não precisa, eu não vou-')), end=True),
    'explain': N(T(('So it is true. The old stories. Then you are not what I feared, only what I was warned of. Tell me, and I will keep it, if you swear I can trust you.',
                    'Então é verdade. As histórias antigas. Então você não é o que eu temia, apenas o que me avisaram. Conte, e eu guardo, se você jurar que posso confiar.')), end=True),
}, tags=['masquerade']))

# ------------------------------------------------------------------ Funeral: a quiet rite
SCENES.append(S('funeral', 'giver', {
    'start': N(T(('{nemesis} is dead. The ashes are in this urn. Carry it to {place} and say the words, so that the dead do not wander. It is a small errand, and a heavy one.',
                  '{nemesis} morreu. As cinzas estão nesta urna. Leve até {place} e diga as palavras, para que os mortos não vaguem. É uma tarefa pequena, e pesada.')), [
        O(T(('I will carry it.', 'Eu levo.')), 'accepted', do=['quest.start:funeral', 'give:noctis:funeral_urn*1'], weight='major'),
        O(T(('Why me?', 'Por que eu?')), 'why'),
        O(T(('Find someone else.', 'Procure outra pessoa.')), 'end'),
    ]),
    'why': N(T(('Because you knew them, and because we would rather it was no one of ours. Grief is a poor courier.',
               'Porque você os conheceu, e porque preferimos que não seja alguém dos nossos. O luto é um péssimo mensageiro.')), [
        O(T(('I will carry it.', 'Eu levo.')), 'accepted', do=['quest.start:funeral', 'give:noctis:funeral_urn*1'], weight='major'),
        O(T(('No.', 'Não.')), 'end'),
    ]),
    'accepted': N(T(('Do not open it. Do not drop it. And when you reach {place}, do not let anyone rush you.',
                     'Não abra. Não derrube. E quando chegar a {place}, não deixe ninguém apressá-lo.')), end=True),
}, tags=['funeral']))
