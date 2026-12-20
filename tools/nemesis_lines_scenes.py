"""Lines for the encounter scenes (deal, duel terms, payment, release). {bloc: {category: [(English, Portuguese)]}}"""
LINES = {
    'house': {
        'deal': [
            ("A word, %1$s, somewhere the portraits cannot hear. I have a superior who has outstayed its welcome.", "Uma palavra, %1$s, num lugar onde os retratos não escutem. Tenho um superior que abusou da hospitalidade."),
            ("There is a chair at the head of my table that I should like to sit in. You would be remembered kindly.", "Há uma cadeira à cabeceira da minha mesa em que eu gostaria de me sentar. Você seria lembrado com carinho."),
            ("Every House needs a change of hand now and then. Be on my side of it.", "Toda Casa precisa de uma troca de mãos de vez em quando. Fique do meu lado."),
            ("I will not ask you to do anything. I will ask you to not be there.", "Não vou lhe pedir para fazer nada. Vou lhe pedir para não estar lá."),
            ("Call it an investment in a quieter century.", "Chame de investimento num século mais tranquilo."),
        ],
        'duel.accept': [("Then we are agreed. Show me what you have.", "Então estamos de acordo. Mostre-me o que tem."), ("Good. Do try to bleed on the stone, not the carpet.", "Bom. Tente sangrar na pedra, não no tapete."), ("A gentleman. How rare.", "Um cavalheiro. Que raro.")],
        'duel.decline': [("A pity. I had so hoped you would be interesting.", "Uma pena. Eu tinha tanta esperança de que fosse interessante."), ("Declined. It will be noted at supper.", "Recusado. Constará na ceia."), ("Another time, then. Another, less polite time.", "Outra hora, então. Outra, menos polida.")],
        'paid': [("Your coin is accepted. Our business is concluded.", "Sua moeda foi aceita. Nosso negócio está concluído."), ("Delightful. You were never here.", "Encantador. Você nunca esteve aqui."), ("A fair price. I almost like you.", "Um preço justo. Quase gosto de você.")],
        'freed': [("You have my thanks. It is not a thing I give.", "Tem meus agradecimentos. Não é coisa que eu dê."), ("I shall remember this, %1$s. Both of us will.", "Vou me lembrar disto, %1$s. Nós dois vamos."), ("Unexpected. Unwelcome. Appreciated.", "Inesperado. Indesejado. Apreciado.")],
    },
    'pack': {
        'deal': [
            ("Listen, %1$s. The old wolf at the head of my pack is slow. I am not. Stay out of my way when I move.", "Escute, %1$s. O lobo velho à frente da minha alcateia está lento. Eu não. Saia do meu caminho quando eu me mexer."),
            ("I want the howl-stone. You want a friend in the pack. Same road.", "Eu quero a pedra do uivo. Você quer um amigo na alcateia. Mesmo caminho."),
            ("A pup that bites its leader is a leader. Remember I said it.", "Um filhote que morde o líder é líder. Lembre que eu disse."),
            ("Do not warn him. Do not help him. That is all.", "Não o avise. Não o ajude. É só isso."),
            ("When the snow comes I will move. Be somewhere else.", "Quando a neve vier eu me movo. Esteja em outro lugar."),
        ],
        'duel.accept': [("Teeth and nothing else. Come.", "Dentes e mais nada. Venha."), ("Good. I was tired of talking.", "Bom. Eu estava cansado de falar."), ("Aye. That is how it is done.", "Isso. É assim que se faz.")],
        'duel.decline': [("Then you are a rabbit. Run.", "Então você é um coelho. Corra."), ("The pack will hear that you said no.", "A alcateia vai saber que você disse não."), ("Coward's breath. I can smell it.", "Hálito de covarde. Sinto o cheiro.")],
        'paid': [("Meat for the pups. We are even.", "Carne para os filhotes. Estamos quites."), ("Hah. You pay well. Go.", "Hah. Você paga bem. Vá."), ("Good. I did not want to bite you anyway.", "Bom. Eu não queria morder você mesmo.")],
        'freed': [("A wolf pays its debts. This is one.", "Um lobo paga suas dívidas. Esta é uma."), ("The pack will hear of this. In a good way.", "A alcateia vai saber disto. De um jeito bom."), ("I owe you. I hate that.", "Eu devo a você. Detesto isso.")],
    },
    'order': {
        'deal': [
            ("A confidential matter, %1$s. A superior of mine has been found wanting. I would prefer to be the one who finds it.", "Um assunto confidencial, %1$s. Um superior meu foi julgado insuficiente. Prefiro ser eu quem o julgue."),
            ("The Order requires a change of leadership. I require a witness who will not testify.", "A Ordem exige uma troca de liderança. Eu exijo uma testemunha que não deponha."),
            ("I submit this proposal in the strictest confidence. Do not write it down.", "Submeto esta proposta com o máximo sigilo. Não anote."),
            ("My conscience is clear. My superior's is not. Stay out of the proceedings.", "Minha consciência está limpa. A do meu superior não. Fique fora do processo."),
            ("It is all in order. You need only look away.", "Está tudo em ordem. Basta você olhar para o outro lado."),
        ],
        'duel.accept': [("The terms are recorded. Begin.", "Os termos estão registrados. Comecem."), ("An honourable course. I will enter it as such.", "Um caminho honroso. Registrarei como tal."), ("So be it. Draw.", "Assim seja. Saque.")],
        'duel.decline': [("Declined. I will note the reason as fear.", "Recusado. Anotarei o motivo como medo."), ("The Order does not forget a refusal.", "A Ordem não esquece uma recusa."), ("Then the matter is open, and so are you.", "Então o assunto está aberto, e você também.")],
        'paid': [("A donation is received. The matter is closed. Receipt enclosed.", "Uma doação foi recebida. O assunto está encerrado. Recibo em anexo."), ("Payment accepted. Go in peace.", "Pagamento aceito. Vá em paz."), ("Your offering is entered in the ledger.", "Sua oferta está lançada no livro.")],
        'freed': [("The Order is in your debt. It does not like that.", "A Ordem está em dívida com você. Não gosta disso."), ("Clemency recorded, %1$s. I will remember it.", "Clemência registrada, %1$s. Vou lembrar."), ("It is irregular. It is also correct. Thank you.", "É irregular. Também é correto. Obrigado.")],
    },
}
