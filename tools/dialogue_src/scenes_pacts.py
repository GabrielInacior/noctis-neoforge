"""Scenes that belong to one pact: an audience with a Prince, a pack moot, a chapter oath, and a mercy at the stake."""
from dialogue_lib import S, N, O, T

SCENES = []

# ------------------------------------------------------------------ Vampires: an audience with the Prince
SCENES.append(S('audience_prince', 'giver', {
    'start': N(T(('The Prince receives you, {player}, which is a courtesy. The court is watching, which is not. Do you come to ask, to offer, or to answer?',
                  'O Príncipe o recebe, {player}, o que é uma cortesia. A corte está observando, o que não é. Você vem pedir, oferecer ou responder?')), [
        O(T(('To offer my service.', 'Para oferecer meus serviços.')), 'serve', do=['esteem:+2'], weight='major'),
        O(T(('To ask for the Prince\'s favour.', 'Para pedir o favor do Príncipe.')), 'ask', if_=['esteem>=10'], show=True,
          why=T(('[Esteem 10] the court must know you', '[Estima 10] a corte precisa conhecê-lo'))),
        O(T(('To answer for my deeds.', 'Para responder pelos meus atos.')), 'answer', if_=['rung>=2'], show=True,
          why=T(('[Grudge] there is nothing to answer for yet', '[Rancor] ainda não há o que responder'))),
        O(T(('I came to see the throne for myself.', 'Vim ver o trono com meus próprios olhos.')), 'insolent', weight='major'),
    ]),
    'serve': N(T(('Service is the oldest coin in this city. Take a task from the Seneschal, and when it is done, the Prince will remember your name, and perhaps your face.',
                  'Serviço é a moeda mais antiga desta cidade. Aceite uma tarefa do Senescal, e quando estiver cumprida, o Príncipe vai lembrar o seu nome, e talvez o seu rosto.')), [
        O(T(('I will take it.', 'Aceito.')), 'end', do=['quest.start:supply', 'flag:court_servant'], weight='major'),
        O(T(('Perhaps another day.', 'Talvez outro dia.')), 'end'),
    ]),
    'ask': N(T(('A favour. The Prince is generous with those who have been useful, and with no one else. Name it, and name what you will give in return.',
                'Um favor. O Príncipe é generoso com quem foi útil, e com mais ninguém. Diga qual, e diga o que dará em troca.')), [
        O(T(('Safe passage through the city.', 'Passagem segura pela cidade.')), 'passage', do=['flag:safe_passage', 'esteem:-2'], weight='major'),
        O(T(('A seat at the next court.', 'Um assento na próxima corte.')), 'seat', do=['flag:court_seat', 'esteem:-4'], weight='major'),
        O(T(('Nothing. I changed my mind.', 'Nada. Mudei de ideia.')), 'end'),
    ]),
    'passage': N(T(('Granted. For a season. The guards will let you pass. They will not look kindly on you, but they will not stop you either.',
                    'Concedido. Por uma estação. Os guardas o deixarão passar. Não vão olhar para você com bons olhos, mas também não o impedirão.')), end=True),
    'seat': N(T(('A seat. You aim high. Very well; there are four empty chairs and three would rather be filled by someone who owes me. Make sure you are the third.',
                 'Um assento. Você mira alto. Muito bem; há quatro cadeiras vazias e três preferem ser ocupadas por quem me deve. Garanta que você seja o terceiro.')), end=True),
    'answer': N(T(('Answer, then. The ledger lists your name twice, and not in your favour. Choose your words, and your tone.',
                   'Responda, então. O livro lista o seu nome duas vezes, e não a seu favor. Escolha as palavras, e o tom.')), [
        O(T(('I acted as I thought right.', 'Agi como achei certo.')), 'tolerated', do=['grudge:-2']),
        O(T(('I regret it. What is the penalty?', 'Eu me arrependo. Qual é a pena?')), 'penalty', do=['grudge:-5', 'esteem:+1'], weight='major'),
        O(T(('I will answer to no one.', 'Não respondo a ninguém.')), 'defiant', do=['grudge:+6', 'esteem:-6', 'conscience:+1'], weight='defining',
          confirm=T(('Defying the Prince in open court can turn the whole house against you. This cannot be undone.',
                     'Desafiar o Príncipe em plena corte pode virar a casa inteira contra você. Isso não pode ser desfeito.'))),
    ]),
    'tolerated': N(T(('Right. A fine word, for those who survive it. The court will take note, and so shall I.', 'Certo. Uma bela palavra, para quem sobrevive a ela. A corte tomará nota, e eu também.')), end=True),
    'penalty': N(T(('A fortnight of service, and a tithe of blood to the court. Pay it, and your name leaves the second column.',
                    'Quinze dias de serviço, e um dízimo de sangue à corte. Pague, e o seu nome sai da segunda coluna.')), end=True),
    'defiant': N(T(('Then the court has heard you. Let it be recorded. Guards.', 'Então a corte o ouviu. Que fique registrado. Guardas.')), end=True),
    'insolent': N(T(('The throne. Impudent. Sit in it for a moment, then, and tell me how the weight feels. Few last long enough to answer.',
                     'O trono. Atrevido. Sente-se nele por um instante, então, e diga como é o peso. Poucos duram o bastante para responder.')), [
        O(T(('I will not. It does not suit me.', 'Não vou. Não me cai bem.')), 'end', do=['esteem:+1']),
        O(T(('[Sit.]', '[Sentar.]')), 'sat', do=['esteem:-5', 'grudge:+3', 'flag:sat_throne'], weight='defining',
          confirm=T(('Sitting on the Prince\'s throne is an insult the whole court will remember. This cannot be undone.',
                     'Sentar no trono do Príncipe é um insulto que toda a corte vai lembrar. Isso não pode ser desfeito.'))),
    ]),
    'sat': N(T(('...Remarkable. Remarkable. Get up, {player}, before I forget I am amused.', '...Notável. Notável. Levante-se, {player}, antes que eu esqueça que estou me divertindo.')), end=True),
}, tags=['audience', 'vampire']))

# ------------------------------------------------------------------ Werewolves: the moot
SCENES.append(S('pack_moot', 'giver', {
    'start': N(T(('The pack gathers at the stone circle. There is a stranger among the young, and the old ones are not agreed on whether to bite him or feed him. Speak, {player}.',
                  'A matilha se reúne no círculo de pedras. Há um forasteiro entre os jovens, e os velhos não concordam se devem mordê-lo ou alimentá-lo. Fale, {player}.')), [
        O(T(('He is a guest. I vouch for him.', 'Ele é um hóspede. Eu garanto por ele.')), 'vouch', do=['flag:vouched_stranger', 'esteem:+2'], weight='major'),
        O(T(('Send him away, quietly.', 'Mande-o embora, sem alarde.')), 'away', do=['conscience:+1']),
        O(T(('Let the young decide.', 'Deixe os jovens decidirem.')), 'young', do=['ripple:5d:young_remember'], weight='major'),
        O(T(('He is a spy. Break him.', 'Ele é um espião. Quebrem-no.')), 'break', if_=['pact:werewolf'], show=True,
          why=T(('[Werewolf] the pack answers only to its own', '[Lobisomem] a matilha só responde aos seus')), weight='defining',
          confirm=T(('A pack that sheds a guest\'s blood is not forgiven by the other packs. This cannot be undone.',
                     'Uma matilha que derrama o sangue de um hóspede não é perdoada pelas outras. Isso não pode ser desfeito.')),
          do=['conscience:+2', 'flag:broke_guest', 'esteem:-8']),
    ]),
    'vouch': N(T(('Your word, then. If he bites, you answer for the bite. We have no tradition of forgiveness, only of debt.',
                  'Sua palavra, então. Se ele morder, você responde pela mordida. Não temos tradição de perdão, só de dívida.')), end=True),
    'away': N(T(('Quietly. Yes. The forest keeps its own counsel. He will be at the edge of our land by dawn, and he will keep walking.',
                 'Sem alarde. Sim. A floresta guarda os próprios segredos. Ele estará na beira das nossas terras ao amanhecer, e vai continuar andando.')), end=True),
    'young': N(T(('The young. They will bite him, laugh, and then argue about it for a season. It is as good a way as any to find out what a stranger is.',
                  'Os jovens. Vão mordê-lo, rir, e depois discutir por uma estação. É uma forma tão boa quanto qualquer de descobrir o que um forasteiro é.')), end=True),
    'break': N(T(('Then the circle is closed. We will not speak of it, and we will not forget it.', 'Então o círculo se fecha. Não falaremos disso, e não esqueceremos.')), end=True),
}, tags=['moot', 'werewolf']))

# ------------------------------------------------------------------ Hunters: the chapter oath
SCENES.append(S('chapter_oath', 'giver', {
    'start': N(T(('The chapter requires a vow, {player}. Not of loyalty, since loyalty is for the living. A vow of method. Tell me what you hold to when you hold a stake and a trembling hand.',
                  'O capítulo exige um voto, {player}. Não de lealdade, porque lealdade é para os vivos. Um voto de método. Diga a que você se agarra quando segura uma estaca e a mão está tremendo.')), [
        O(T(('The creed. Everything by the creed.', 'O credo. Tudo pelo credo.')), 'creed', do=['flag:oath_creed', 'conscience:+1'], weight='major'),
        O(T(('Mercy where it is deserved.', 'Misericórdia onde for merecida.')), 'mercy', do=['flag:oath_mercy', 'conscience:-1'], weight='major'),
        O(T(('Results. Whatever works.', 'Resultados. O que funcionar.')), 'results', do=['flag:oath_results'], weight='major'),
        O(T(('I swear nothing.', 'Não juro nada.')), 'none', do=['esteem:-3'], weight='defining',
          confirm=T(('The chapter will not trust a hunter who swears nothing. This cannot be undone.',
                     'O capítulo não confia em um caçador que não jura nada. Isso não pode ser desfeito.'))),
    ]),
    'creed': N(T(('The creed. A hard road, and a clean one. It will cost you friends and it will never cost you your name. Rise, brother.',
                  'O credo. Um caminho duro, e limpo. Vai custar amigos e nunca vai custar o seu nome. Levante-se, irmão.')), end=True),
    'mercy': N(T(('Mercy, and the wisdom to tell when it is earned. A rare pair. The stake will sit heavier in your hand than in most, and that is as it should be.',
                  'Misericórdia, e a sabedoria de saber quando é merecida. Um par raro. A estaca vai pesar mais na sua mão do que na maioria, e é assim que deve ser.')), end=True),
    'results': N(T(('Results. I will not say it is wrong. I will say that I have buried more men who preferred results than men who preferred the creed.',
                    'Resultados. Não vou dizer que está errado. Vou dizer que enterrei mais homens que preferiam resultados do que homens que preferiam o credo.')), end=True),
    'none': N(T(('Then you are a hunter in name and a mercenary in practice. We will pay you, and we will watch you.',
                 'Então você é caçador no nome e mercenário na prática. Vamos pagar você, e vamos vigiá-lo.')), end=True),
}, tags=['oath', 'hunter']))

# ------------------------------------------------------------------ The stake: a mercy at the end of a hunt
SCENES.append(S('mercy_at_the_stake', 'npc', {
    'start': N(T(('{nemesis} is on its knees, bleeding, and it looks at you the way they all do. It says nothing. Behind you, the {faction} waits for the stroke. What do you do?',
                  '{nemesis} está de joelhos, sangrando, e olha para você como todos olham. Não diz nada. Atrás de você, {faction} aguarda o golpe. O que você faz?')), [
        O(T(('End it.', 'Acabar com isso.')), 'end_it', do=['conscience:+1'], weight='major'),
        O(T(('Spare it.', 'Poupar.')), 'spare', do=['conscience:-1', 'flag:spared_nemesis', 'ripple:6d:nemesis_returns'], weight='defining',
          confirm=T(('A spared enemy remembers. It may repay the mercy, or the humiliation. This cannot be undone.',
                     'Um inimigo poupado lembra. Pode retribuir a misericórdia, ou a humilhação. Isso não pode ser desfeito.'))),
        O(T(('Bind it. We will take it alive.', 'Amarrar. Vamos levá-lo vivo.')), 'bind', if_=['knowledge:nemesis>=1'], show=True,
          why=T(('[Know it] you need to know it before you can hold it', '[Conhecer] você precisa conhecê-lo antes de prendê-lo')), do=['flag:captured_nemesis', 'ripple:3d:nemesis_returns'], weight='major'),
        O(T(('[Interrogate] Make it talk.', '[Interrogar] Fazer falar.')), 'talk', if_=['art:dominate'], show=True,
          why=T(('[Dominate] you need the art', '[Dominar] você precisa da arte')), do=['conscience:+1', 'flag:interrogated_nemesis', 'rumour:nemesis_secrets'], weight='major'),
    ]),
    'end_it': N(T(('A clean stroke. It does not struggle. The {faction} lowers its head, and the field is quiet.', 'Um golpe limpo. Não resiste. {faction} abaixa a cabeça, e o campo fica em silêncio.')), end=True),
    'spare': N(T(('It looks up, surprised, then ashamed, then something that is neither. You will not know what it does with the mercy. Not today.',
                  'Ergue os olhos, surpreso, depois envergonhado, depois algo que não é nenhum dos dois. Você não vai saber o que ele faz com a misericórdia. Hoje não.')), end=True),
    'bind': N(T(('Alive. Then it will talk, or it will rot. The {faction} will want to question it, and so will others.',
                 'Vivo. Então vai falar, ou apodrecer. {faction} vai querer interrogá-lo, e outros também.')), end=True),
    'talk': N(T(('It tells you what it did not tell its own. Not out of love. Out of fear of what you are. You walk away knowing a secret that will cost someone dearly.',
                 'Conta o que não contou aos seus. Não por amor. Por medo do que você é. Você vai embora sabendo um segredo que custará caro a alguém.')), end=True),
}, tags=['nemesis', 'mercy']))
