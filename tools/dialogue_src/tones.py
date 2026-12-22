"""Tone tables for rule-built lines: tone x topic -> variants. Slots: {player} {npc} {place} {fact}.
The house speaks with a gloved courtesy that is a weapon; the pack speaks plainly, by smell and weather; the order
speaks in creed and suspicion. Every topic has at least four variants so two neighbours do not sound the same."""

TONES = {
    'house': {
        'greet': [
            ('Good evening, {player}. Do mind the carpets; they were dear.', 'Boa noite, {player}. Cuidado com os tapetes; custaram caro.'),
            ('Ah. You have a visitor\'s face, {player}. State your business and keep it brief.', 'Ah. Tem cara de visita, {player}. Diga o que quer e seja breve.'),
            ('The house receives you, {player}. The house is not obliged to enjoy it.', 'A casa o recebe, {player}. Não é obrigada a apreciar.'),
            ('{player}. We were just discussing you. Sit. Or do not; it changes nothing.', '{player}. Falávamos justamente de você. Sente-se. Ou não; nada muda.'),
        ],
        'town': [
            ('{place} keeps its hours and its secrets. Most of the secrets are mine.', '{place} tem seus horários e seus segredos. A maioria dos segredos é minha.'),
            ('Mind {place} after midnight. {fact}', 'Cuidado com {place} depois da meia-noite. {fact}'),
            ('{fact} One learns not to be surprised in {place}. Only inconvenienced.', '{fact} Em {place} aprende-se a não se surpreender. Apenas a se incomodar.'),
            ('Ask the stones of {place} what they have seen. They talk more than I do. {fact}', 'Pergunte às pedras de {place} o que já viram. Falam mais do que eu. {fact}'),
        ],
        'farewell': [
            ('Do go. The candles are expensive.', 'Pode ir. As velas são caras.'),
            ('Until we are bored of each other again, {player}.', 'Até nos entediarmos um do outro de novo, {player}.'),
            ('Mind the dawn on your way out. It is rude, and it is punctual.', 'Cuidado com a aurora na saída. É indelicada e pontual.'),
            ('Your absence is noted, {player}. As is your presence.', 'Sua ausência será notada, {player}. Como a sua presença.'),
        ],
        'warn': [
            ('Walk softly, {player}. The house has long ears and short patience.', 'Ande com cuidado, {player}. A casa tem ouvidos longos e paciência curta.'),
            ('There is talk. There is always talk. Yours is the kind that ends with a knife.', 'Há rumores. Sempre há. O seu é do tipo que termina em faca.'),
            ('I would not stand there, {player}. Not for any reason of mine.', 'Eu não ficaria aí, {player}. E não por motivo meu.'),
            ('You are tolerated, {player}. Let us not confuse that with welcome.', 'Toleramos você, {player}. Não confunda isso com boas-vindas.'),
        ],
        'hostile': [
            ('You have the nerve to knock. How quaint.', 'Tem a audácia de bater à porta. Que pitoresco.'),
            ('Leave, {player}, before I remember my manners and forget my restraint.', 'Saia, {player}, antes que eu lembre das minhas boas maneiras e esqueça a minha contenção.'),
            ('The house has no business with the likes of you. The house has plenty of teeth.', 'A casa não tem assunto com gente como você. A casa tem dentes de sobra.'),
            ('Another word and the doors will be the least of your troubles.', 'Mais uma palavra e as portas serão o menor dos seus problemas.'),
        ],
        'grateful': [
            ('You have done the house a service, {player}. The house remembers, and that is rarer than it sounds.', 'Você prestou um serviço à casa, {player}. A casa lembra, e isso é mais raro do que parece.'),
            ('I confess I did not expect it of you. I am glad to be wrong, once.', 'Confesso que não esperava isso de você. Alegra-me estar errado, uma vez.'),
            ('A debt is a lovely thing between two people who intend to meet again.', 'Uma dívida é algo belo entre duas pessoas que pretendem se reencontrar.'),
            ('Take this, {player}, and do not call it charity. Call it an investment.', 'Aceite isso, {player}, e não chame de caridade. Chame de investimento.'),
        ],
        'refuse': [
            ('No. And do not ask me twice; I dislike repeating myself.', 'Não. E não me peça duas vezes; detesto me repetir.'),
            ('That is not for sale, {player}, at any price you could pay.', 'Isso não está à venda, {player}, por preço algum que você possa pagar.'),
            ('Out of the question. Out of the room, if you persist.', 'Fora de questão. Fora da sala, se insistir.'),
            ('I would rather lose a limb. Possibly yours.', 'Preferiria perder um membro. Possivelmente o seu.'),
        ],
        'gossip': [
            ('{fact} I tell you only because you will hear it worse elsewhere.', '{fact} Conto apenas porque você ouviria pior em outro lugar.'),
            ('They say, {player}: {fact} I say nothing. I merely repeat.', 'Dizem, {player}: {fact} Eu não digo nada. Apenas repito.'),
            ('A little bird, a very old one, told me: {fact}', 'Um passarinho, muito velho, me contou: {fact}'),
            ('{fact} Do not look at me. I only keep the candles lit.', '{fact} Não me olhe assim. Eu apenas mantenho as velas acesas.'),
        ],
    },
    'pack': {
        'greet': [
            ('You smell of the road, {player}. Come in. Eat.', 'Você cheira a estrada, {player}. Entre. Coma.'),
            ('Ho, {player}. The fire is warm and the stew is not poisoned. Mostly.', 'Ei, {player}. O fogo está quente e o ensopado não é envenenado. Quase.'),
            ('Sit by the hearth, {player}. The pack counts you among the guests tonight.', 'Sente junto à lareira, {player}. A matilha o conta entre os convidados esta noite.'),
            ('{player}. Moon is high, belly is full, and I am in a mood to listen.', '{player}. A lua está alta, a barriga cheia e eu estou com vontade de ouvir.'),
        ],
        'town': [
            ('{place} is ours by right of the hunt. {fact}', '{place} é nossa por direito de caça. {fact}'),
            ('The wind in {place} carries more than rain. {fact}', 'O vento em {place} traz mais do que chuva. {fact}'),
            ('{fact} That is how it is in {place}. Say what you will, but say it to my face.', '{fact} Assim é em {place}. Diga o que quiser, mas diga na minha cara.'),
            ('Walk {place} with your ears open. The forest keeps no secrets from those who listen. {fact}', 'Ande por {place} de ouvidos abertos. A floresta não guarda segredos de quem escuta. {fact}'),
        ],
        'farewell': [
            ('Run well, {player}. Come back with all your fingers.', 'Corra bem, {player}. Volte com todos os dedos.'),
            ('The door is open. It is always open. Do not make me regret that.', 'A porta está aberta. Está sempre aberta. Não me faça me arrepender.'),
            ('Go with the wind at your back, {player}.', 'Vá com o vento a favor, {player}.'),
            ('Howl if you need us. We will hear.', 'Uive se precisar de nós. Nós ouviremos.'),
        ],
        'warn': [
            ('I smell trouble on you, {player}. Wash it off before you reach my door.', 'Sinto cheiro de problema em você, {player}. Lave isso antes de chegar à minha porta.'),
            ('The pack watches, {player}. The pack is patient, until it is not.', 'A matilha observa, {player}. A matilha é paciente, até deixar de ser.'),
            ('You walk loud for a guest. Quieter, or you will walk short.', 'Você anda alto para um convidado. Mais quieto, ou vai andar menos.'),
            ('One more bad turn, {player}, and the young ones learn what you taste like.', 'Mais um passo errado, {player}, e os jovens aprendem o seu gosto.'),
        ],
        'hostile': [
            ('Down wind, outsider. Now.', 'Fique a favor do vento, forasteiro. Agora.'),
            ('You are not wanted here, {player}. Take your stink elsewhere.', 'Não há boas-vindas para você aqui, {player}. Leve o seu fedor para outro lugar.'),
            ('Show your throat or show your back. I am tired of your face.', 'Mostre a garganta ou mostre as costas. Estou cansado da sua cara.'),
            ('I do not talk to your kind. I bite them.', 'Eu não converso com a sua laia. Eu mordo.'),
        ],
        'grateful': [
            ('You stood with the pack, {player}. The pack stands with you.', 'Você ficou ao lado da matilha, {player}. A matilha fica ao seu lado.'),
            ('Good hunt. Good blood. Take your share, you earned it.', 'Boa caçada. Bom sangue. Pegue a sua parte, você mereceu.'),
            ('I do not say thanks twice. Hear it once: thanks.', 'Eu não agradeço duas vezes. Ouça uma: obrigado.'),
            ('Sit. Drink. You are kin tonight, {player}.', 'Sente. Beba. Esta noite você é da família, {player}.'),
        ],
        'refuse': [
            ('No. The pack does not trade that.', 'Não. A matilha não negocia isso.'),
            ('Ask again and I will take it as an insult, {player}.', 'Pergunte de novo e eu levo como insulto, {player}.'),
            ('That is not mine to give. It is the forest\'s.', 'Isso não é meu para dar. É da floresta.'),
            ('I would sooner chew my own paw.', 'Prefiro roer a minha própria pata.'),
        ],
        'gossip': [
            ('{fact} The young ones howled about it all night.', '{fact} Os jovens uivaram por isso a noite toda.'),
            ('Listen, {player}. {fact} Do with that what you will.', 'Escute, {player}. {fact} Faça com isso o que quiser.'),
            ('Wind carried this to me: {fact}', 'O vento me trouxe isto: {fact}'),
            ('{fact} I did not say it. The trees did.', '{fact} Eu não disse. As árvores disseram.'),
        ],
    },
    'order': {
        'greet': [
            ('Peace to you, {player}. State your name and your purpose.', 'Paz a você, {player}. Diga seu nome e seu propósito.'),
            ('The Order sees you, {player}. Keep your hands where we can see them.', 'A Ordem o vê, {player}. Mantenha as mãos onde possamos vê-las.'),
            ('Light keep you, {player}. And keep an eye on you.', 'A luz o guarde, {player}. E fique de olho em você.'),
            ('Welcome, brother. Or something near enough. Speak.', 'Bem-vindo, irmão. Ou algo parecido. Fale.'),
        ],
        'town': [
            ('{place} is under watch. {fact}', '{place} está sob vigilância. {fact}'),
            ('We hold {place} by the creed and by the sword. {fact}', 'Guardamos {place} pelo credo e pela espada. {fact}'),
            ('{fact} It is the work of the Order to keep {place} awake while others sleep.', '{fact} É trabalho da Ordem manter {place} desperta enquanto os outros dormem.'),
            ('The ledger of {place} is long and mostly red. {fact}', 'O livro de {place} é longo e quase todo vermelho. {fact}'),
        ],
        'farewell': [
            ('Go in the light, {player}.', 'Vá na luz, {player}.'),
            ('The watch continues. So should you.', 'A vigília continua. Você também deve continuar.'),
            ('May your blade stay clean and your conscience cleaner.', 'Que sua lâmina se mantenha limpa e sua consciência mais ainda.'),
            ('Dismissed. And {player}: sleep with the door barred.', 'Dispensado. E {player}: durma com a porta trancada.'),
        ],
        'warn': [
            ('We keep a list, {player}. Your name is not at the top. Not yet.', 'Mantemos uma lista, {player}. O seu nome não está no topo. Ainda não.'),
            ('The creed is clear about what happens to those who walk with monsters.', 'O credo é claro sobre o que acontece com quem anda com monstros.'),
            ('Silver is cheap, {player}. Remember that when you are tempted.', 'A prata é barata, {player}. Lembre-se disso quando for tentado.'),
            ('I am told to be fair. I am not told to be fond of you.', 'Mandaram-me ser justo. Não me mandaram gostar de você.'),
        ],
        'hostile': [
            ('Beast. State your last prayer.', 'Fera. Diga sua última prece.'),
            ('Away from the gate, {player}. The Order does not parley with the damned.', 'Afaste-se do portão, {player}. A Ordem não parlamenta com os condenados.'),
            ('One step and the bells ring. Two steps and the crossbows speak.', 'Um passo e os sinos tocam. Dois passos e as bestas falam.'),
            ('I would rather burn a bridge than let you cross it.', 'Prefiro queimar uma ponte a deixá-lo atravessá-la.'),
        ],
        'grateful': [
            ('The Order thanks you, {player}. It does not do so lightly.', 'A Ordem lhe agradece, {player}. Não o faz de ânimo leve.'),
            ('You have earned a name in our book, in ink and not in red.', 'Você ganhou um nome no nosso livro, em tinta e não em vermelho.'),
            ('Faith is proven in the deed. You have proven it.', 'A fé se prova nos atos. Você a provou.'),
            ('Take this, with the Order\'s gratitude and a blessing besides.', 'Aceite isto, com a gratidão da Ordem e uma bênção de quebra.'),
        ],
        'refuse': [
            ('The creed forbids it, {player}.', 'O credo proíbe, {player}.'),
            ('Denied. Do not make it a matter for the Inquisitor.', 'Negado. Não faça disso assunto para o Inquisidor.'),
            ('That is not for outsiders. Not for outsiders who smell as you do.', 'Isso não é para forasteiros. Muito menos para quem cheira como você.'),
            ('I cannot. I would not, if I could.', 'Não posso. E não o faria, se pudesse.'),
        ],
        'gossip': [
            ('{fact} The brothers speak of little else.', '{fact} Os irmãos falam de pouco mais.'),
            ('A confessor told me, under the seal: {fact}', 'Um confessor me contou, sob o selo: {fact}'),
            ('{fact} Take it as a warning, {player}, or as a lead. I offer both.', '{fact} Tome como aviso, {player}, ou como pista. Ofereço as duas.'),
            ('Our scouts report: {fact}', 'Nossos batedores relatam: {fact}'),
        ],
    },
}
