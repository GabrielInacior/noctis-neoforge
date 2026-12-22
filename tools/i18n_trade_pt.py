"""Brazilian Portuguese for commerce (docs/TRADE.md): English text -> pt_br, merged into pt_br.json. Run `python tools/i18n.py` first so
that the English keys exist, then `python tools/i18n_trade_pt.py`. The English strings are the source of truth (Market, Coins, ShopScreen).
"""
import json
from pathlib import Path

root = Path(__file__).resolve().parents[1]

PT = {
    'Cross to the Limiar first': 'Atravesse o Limiar primeiro',
    "Outsider's price": 'Preço de forasteiro',
    'Silver is silver. You will pay what strangers pay.': 'Prata é prata. Você paga o que os forasteiros pagam.',
    '%s only sells to you, at a stranger\'s price.': '%s só vende para você, e a preço de forasteiro.',
    'Walk the Nether first': 'Pise no Nether primeiro',
    'furniture': 'móveis',
    'furs and the hunt': 'peles e caça',
    'arms and armor': 'armas e armaduras',
    'brews and herbs': 'poções e ervas',
    'relics and curios': 'relíquias e curiosidades',
    'ores and metals': 'minérios e metais',
    'provisions': 'provisões',
    'seeds and gardens': 'sementes e jardins',
    'building stone and timber': 'pedra e madeira',
    'Their own trade': 'O ofício da casa',
    '%s • known for %s': '%s • conhecida por %s',
    'Known for %s': 'Conhecida por %s',
    'Building blocks': 'Blocos de construção',
    'Furniture': 'Móveis',
    'Seeds and gardens': 'Sementes e jardins',
    'Ores and metals': 'Minérios e metais',
    'Brews': 'Poções',
    'Wallet': 'Carteira',
    '%s pennies in all': '%s vinténs no total',
    'You cannot pay that.': 'Você não pode pagar isso.',
    'You pay %s to %s • wallet: %s': 'Você paga %s a %s • carteira: %s',
    '%s pays you %s • wallet: %s': '%s paga %s a você • carteira: %s',
    'Goes into your wallet as soon as you carry it.': 'Vai para a carteira assim que você a carrega.',
    'Its hoard has not had time to fill again: no silver this time.': 'O tesouro dele ainda não se refez: sem prata desta vez.',
    'A chapter seen through': 'Capítulo concluído',
    'A favour repaid': 'Um favor retribuído',
    "An Elder's purse": 'A bolsa de um Ancião',
    'Buy them off: %s': 'Pagar para irem embora: %s',
    'Capstone Trial': 'Provação Suprema',
    'Holds %s to %s. Use to empty it into your wallet.': 'Guarda de %s a %s. Use para esvaziar na carteira.',
    'It pays %s.': 'Paga %s.',
    'Paid: %s': 'Pago: %s',
    'Pays %s': 'Paga %s',
    '%s and %s Blood XP': '%s e %s de XP de Sangue',
    '%s is dead': '%s morreu',
    '+%s §7• %s': '+%s §7• %s',
    'Seeing this through pays %s.': 'Levar isto até o fim paga %s.',
    'The first night': 'A primeira noite',
    'The raid was turned away': 'A incursão foi repelida',
    'The whole thread pays %s more': 'A trama inteira paga mais %s',
    'This trial pays %s.': 'Esta provação paga %s.',
    'Trial won': 'Provação vencida',
    'You need %s in your wallet.': 'Você precisa de %s na carteira.',
    'Your share: %s.': 'Sua parte: %s.',
    '1 crown': '1 coroa',
    '1 penny': '1 vintém',
    '1 regal': '1 régio',
    'A duel needs a wager of %s in your wallet.': 'Um duelo exige uma aposta de %s na carteira.',
    'A fence pays little and asks nothing': 'Um receptador paga pouco e não pergunta nada',
    'A smith mends what you carry and wear': 'O ferreiro conserta o que você carrega e veste',
    'After': 'Depois',
    'Also takes %s %s': 'Também leva %s %s',
    'Arcana and curios': 'Arcanos e curiosidades',
    'Armor %s (worn %s)': 'Armadura %s (vestida %s)',
    'Arms and armor': 'Armas e armaduras',
    'Ask a more senior member of the house': 'Procure alguém mais antigo da casa',
    'At the price you were paid, for one day': 'Pelo preço que lhe pagaram, por um dia',
    'Back room': 'Fundos',
    'Bare shelves: the town was sacked': 'Prateleiras vazias: a cidade foi saqueada',
    'Basket': 'Cesta',
    'Better than the counter price, once a day, and it does not flood the market': 'Melhor que o balcão, uma vez ao dia, e não satura o mercado',
    'Bought back %s x %s for %s.': 'Recomprado: %s x %s por %s.',
    'Bought %s x %s for %s.': 'Comprado: %s x %s por %s.',
    'Bring %s undamaged %s.': 'Traga %s %s sem desgaste.',
    'Buy': 'Comprar',
    'Buy back': 'Recompra',
    'Can be bought: hold three Silver Crowns and use them on it, and it stands aside for a day.': 'Pode ser comprado: segure três Coroas de Prata, use nele, e ele se afasta por um dia.',
    'Champion duel: wager %s': 'Duelo de campeões: aposta de %s',
    'Click a ware to add it. Shift takes all you can, Ctrl five. Right click takes one out.': 'Clique numa mercadoria para pôr na cesta. Shift leva o máximo, Ctrl cinco. Botão direito tira uma.',
    'Click to take back what you sold, at the price you got.': 'Clique para reaver o que vendeu, pelo preço que recebeu.',
    'Coin first. I have not forgotten what you did.': 'A prata primeiro. Não esqueci o que você fez.',
    'Come in. Mind the stock; it was not cheap to bottle.': 'Entre. Cuidado com o estoque; engarrafar não saiu barato.',
    'Confirm?': 'Confirmar?',
    'Contract paid • +3 Blood XP, 40 Focus, %s and Ichor': 'Contrato pago • +3 de XP de Sangue, 40 de Foco, %s e Ícor',
    'Counter': 'Balcão',
    'Damage %s (in hand %s)': 'Dano %s (na mão %s)',
    'Deliver': 'Entregar',
    'Deliver %s': 'Entregar %s',
    'Delivered. A new order tomorrow': 'Entregue. Novo pedido amanhã',
    'Demand: the fewer are left, the dearer': 'Procura: quanto menos sobra, mais caro',
    'Durability %s': 'Durabilidade %s',
    'Everything': 'Tudo',
    'Fence': 'Receptador',
    'Food %s': 'Comida %s',
    'For you, the good shelf. Always.': 'Para você, a prateleira boa. Sempre.',
    'Last days': 'Últimos dias',
    'Look all you like. Pay for what you take.': 'Olhe à vontade. Pague o que levar.',
    'Market flooded %s%%': 'Mercado saturado %s%%',
    'Materials': 'Materiais',
    'Mended for %s.': 'Consertado por %s.',
    'Needs standing %s with %s': 'Exige reputação %s com %s',
    'No orders today.': 'Nenhum pedido hoje.',
    'Not bought here.': 'Aqui não se compra isso.',
    'Nothing by that name.': 'Nada com esse nome.',
    'Nothing needs mending.': 'Nada precisa de conserto.',
    'Nothing of that kind here.': 'Nada desse tipo aqui.',
    'Nothing tonight.': 'Nada esta noite.',
    'Nothing you carry has a price.': 'Nada do que você traz tem preço.',
    'Nothing you carry is bought here.': 'Nada do que você traz é comprado aqui.',
    'Order filled: %s paid.': 'Pedido entregue: %s pagos.',
    'Orders': 'Pedidos',
    'Paid %s.': 'Pago: %s.',
    'Plentiful here': 'Farto aqui',
    'Price': 'Preço',
    'Price of the lot': 'Preço do lote',
    'Provisions': 'Provisões',
    'Quiet hours. Some things are only sold now.': 'Hora quieta. Há coisas que só se vendem agora.',
    'Received %s.': 'Recebido: %s.',
    'Repair': 'Reparar',
    '%s': '%s',
    '%s §7• Contract fulfilled. Standing +%s, %s and Blood XP.': '%s §7• Contrato cumprido. Reputação +%s, %s e XP de Sangue.',
    '%s crowns': '%s coroas',
    '%s of %s wear left': 'Restam %s de %s de uso',
    '%s pennies': '%s vinténs',
    '%s regals': '%s régios',
    '%s %s%%': '%s %s%%',
    '+%s • wallet: %s': '+%s • carteira: %s',
    'Scarce here': 'Escasso aqui',
    'Sealed: %s': 'Selado: %s',
    'Sell': 'Vender',
    'Smuggled': 'Contrabando',
    'Empty': 'Vazio',
    'Sold out.': 'Esgotado.',
    'Sold out. More in %s days': 'Esgotado. Chega mais em %s dias',
    'Sold %s x %s for %s.': 'Vendido: %s x %s por %s.',
    'For all %s': 'Por todos os %s',
    'For one': 'Por um',
    'Space to confirm': 'Espaço confirma',
    'State your business. Silver is counted twice here.': 'Diga a que veio. Aqui a prata é contada duas vezes.',
    'Stock %s of %s': 'Estoque %s de %s',
    'Take a contract, slay the marked monsters and return. Each pays 3 Blood XP, 40 Focus, silver and Ichor. Every third contract adds a Blank Rune.': 'Aceite um contrato, mate os monstros marcados e volte. Cada um paga 3 de XP de Sangue, 40 de Foco, prata e Ícor. A cada três contratos vem uma Runa em Branco.',
    'That is not for you.': 'Isso não é para você.',
    'That is not worth a penny today.': 'Hoje isso não vale um vintém.',
    'That order is filled.': 'Esse pedido já foi entregue.',
    'The lesson is yours for %s.': 'A lição é sua por %s.',
    'The shelves are empty.': 'As prateleiras estão vazias.',
    'The shelves have changed. Look again.': 'As prateleiras mudaram. Olhe de novo.',
    'The town was attacked': 'A cidade foi atacada',
    'There is a war on. Everything costs more than it did.': 'Há guerra. Tudo custa mais do que custava.',
    'They pay': 'Eles pagam',
    'They want this': 'Eles querem isso',
    'To sell': 'A vender',
    'Too little coin': 'Falta prata',
    'Wallet': 'Carteira',
    'Wallet: %s': 'Carteira: %s',
    'War, tolls and shortages': 'Guerra, pedágios e escassez',
    'We are still counting our dead. Buy what is left.': 'Ainda contamos os mortos. Leve o que sobrou.',
    'Welcome back. The house remembers its friends.': 'Bem-vindo de volta. A casa lembra dos amigos.',
    'Worn %s%%': 'Desgaste %s%%',
    'You already carry that scroll.': 'Você já carrega esse pergaminho.',
    'You cannot pay %s.': 'Você não pode pagar %s.',
    'You carry %s': 'Você tem %s',
    'You carry %s of %s': 'Você tem %s de %s',
    'You get': 'Recebe',
    'You have sold nothing lately.': 'Você não vendeu nada há pouco.',
    'You pay': 'Você paga',
    'Your past choices': 'Suas escolhas',
    'Your standing': 'Sua reputação',
}

# keys that are not hashed from the text
KEYS = {'noctis.ui.trade_decimal': ','}


def main():
    lang = root / 'src/main/resources/assets/noctis/lang'
    en = json.loads((lang / 'en_us.json').read_text(encoding='utf-8'))
    path = lang / 'pt_br.json'
    raw = path.read_bytes().decode('utf-8')
    nl = '\r\n' if '\r\n' in raw else '\n'
    data = json.loads(raw)
    keys = {}
    for k, v in en.items():
        if k.startswith('noctis.t.'):
            # a colour code in front of a text is part of the value but not of the words
            keys.setdefault(v, []).append(k)
    missing = []
    for text, pt in PT.items():
        found = [k for v, ks in keys.items() for k in ks if v == text or v[:1] == '§' and v[2:] == text]
        if not found:
            missing.append(text)
        for k in found:
            if k not in data:
                code = en[k][:2] if en[k][:1] == '§' and en[k][2:] == text else ''
                data[k] = code + pt
    data.update(KEYS)
    out = json.dumps(data, ensure_ascii=False, indent=2, sort_keys=list(data) == sorted(data)) + '\n'
    path.write_bytes(out.replace('\n', nl).encode('utf-8'))
    for m in missing:
        print('not in en_us:', m)


if __name__ == '__main__':
    main()
