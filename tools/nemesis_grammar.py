"""The recall grammar of the Nemesis (docs/NEMESIS.md, "Depth round").

A Nemesis that remembers a player does not say one line from a book: it builds a few sentences from slots, each filled from what it knows
(NemesisRecall.java): an opener of its pact, a clause about the thing that happened (17 kinds of memory, 3 variants each) with WHEN and
WHERE filled in, up to two riders (its temperament, a counter it has learned, a bond it has, a mark it wears) and a close that depends on
the tone of the memory and on its pact. Every fragment is a translation key; the client puts them together in its own language, so
English and Portuguese never mix in one message.

Placeholders (the same order as NemesisLines.Ctx.args, plus the place of the memory):
  %1$s the player   %2$s when (a phrase: 'three days ago, at dusk')   %3$s what the player held (only in 'evn' fragments)
  %4$s its home place   %5$s a person it knows (only in 'bond' fragments)   %6$s its weapon   %7$s where (a phrase: 'a short walk from here')

Portuguese rules enforced by this tool: no adjective of the speaker's gender (the speaker may be a woman or a man), no article in front
of a placeholder that can be a noun of either gender, no English words.

  python tools/nemesis_grammar.py          writes data/noctis/nemesis/grammar.json and the noctis.nemg.* keys of en_us and pt_br
  python tools/nemesis_grammar.py --check  validates only
"""
import json
import re
import sys
from pathlib import Path

root = Path(__file__).resolve().parents[1]
LANG = root / 'src/main/resources/assets/noctis/lang'
OUT = root / 'src/main/resources/data/noctis/nemesis/grammar.json'
PH = re.compile(r'%(\d)\$s')

OPEN = {
    'house': [
        ('Ah. %1$s.', 'Ora, ora. %1$s.'),
        ('So it is you again.', 'Então é você outra vez.'),
        ('Come in, %1$s. I have been meaning to have this conversation.', 'Entre, %1$s. Eu estava para ter esta conversa.'),
        ('Do not speak yet. Let me look at you.', 'Não fale ainda. Deixe-me olhar para você.'),
        ('How good of you to call.', 'Que gentileza a sua aparecer.'),
    ],
    'pack': [
        ('I know that smell. %1$s.', 'Conheço esse cheiro. %1$s.'),
        ('You again. The wind told me.', 'Você de novo. O vento me avisou.'),
        ('Stand where I can see you, %1$s.', 'Fique onde eu possa ver você, %1$s.'),
        ('Hah. Look what the night dragged in.', 'Ha. Olhe o que a noite arrastou até aqui.'),
        ('On four legs or two, you leave a trail.', 'Com quatro patas ou duas, você deixa rastro.'),
    ],
    'order': [
        ('%1$s. Your file is open on my desk.', '%1$s. Seu processo está aberto na minha mesa.'),
        ('Identify yourself. No: I know who you are.', 'Identifique-se. Não: sei quem você é.'),
        ('We have met, %1$s. The record is clear.', 'Já nos encontramos, %1$s. O registro é claro.'),
        ('Halt. I have a few questions, and a few answers.', 'Alto. Tenho algumas perguntas e algumas respostas.'),
        ('Good. You came on your own. It saves the paperwork.', 'Bom. Você veio por conta própria. Poupa a papelada.'),
    ],
}

# how long ago, and at what hour; where
WHEN = {
    'today': ('earlier today', 'hoje mais cedo'),
    'yesterday': ('yesterday', 'ontem'),
    'days': ('%1$s days ago', 'há %1$s dias'),
    'week': ('a week ago', 'há uma semana'),
    'weeks': ('%1$s weeks ago', 'há %1$s semanas'),
    'months': ('%1$s months ago', 'há %1$s meses'),
    'long': ('a long, long time ago', 'há muito, muito tempo'),
    'both': ('%1$s, %2$s', '%1$s, %2$s'),
    'dawn': ('at dawn', 'ao amanhecer'),
    'morning': ('in the morning', 'de manhã'),
    'midday': ('at midday', 'ao meio-dia'),
    'afternoon': ('in the afternoon', 'à tarde'),
    'dusk': ('at dusk', 'ao anoitecer'),
    'night': ('in the dead of night', 'na calada da noite'),
}
WHERE = {
    'here': ('on this very ground', 'neste mesmo chão'),
    'near': ('a short walk from here', 'a uma curta caminhada daqui'),
    'far': ('far from here', 'longe daqui'),
    'other': ('in another world', 'em outro mundo'),
}

# what happened: the variants with %3$s (what the player held) are used only when the memory has that note
EV = {
    'KILLED_YOU': [
        ('I put you on the ground %7$s, %2$s. I remember how quiet it got.', 'Derrubei você %7$s, %2$s. Lembro como tudo ficou quieto.'),
        ('%2$s you died at my feet, %7$s. You have come back; I have noted it.', '%2$s você morreu aos meus pés, %7$s. Voltou; anotei isso.'),
        ('You fell %2$s with %3$s still in your hand. I kept the sight.', 'Você caiu %2$s com %3$s ainda na mão. Guardei a imagem.'),
        ('I was the last thing you saw, %2$s. I would like to be that again.', 'Fui a última coisa que você viu, %2$s. Gostaria de ser de novo.'),
    ],
    'YOU_FLED': [
        ('You ran from me %7$s, %2$s. I did not chase you. I did not need to.', 'Você fugiu de mim %7$s, %2$s. Não persegui. Não precisei.'),
        ('Do you remember running, %2$s? I do. Every step of it.', 'Lembra de ter corrido, %2$s? Eu lembro. Cada passo.'),
        ('You dropped everything but %3$s when you fled %7$s, %2$s.', 'Você largou tudo, menos %3$s, ao fugir %7$s, %2$s.'),
    ],
    'SPARED': [
        ('You let me live %7$s, %2$s. I have not forgotten what it cost you.', 'Você me deixou viver %7$s, %2$s. Não esqueci o que isso custou a você.'),
        ('%2$s you stayed your hand. Nobody had done that for me before.', '%2$s você poupou minha vida. Ninguém havia feito isso por mim.'),
        ('You lowered %3$s %2$s, and I am still here to say so.', 'Você baixou %3$s %2$s, e ainda estou aqui para contar.'),
    ],
    'HUMILIATED': [
        ('You shamed me %7$s, %2$s, in front of people who matter.', 'Você me humilhou %7$s, %2$s, diante de gente que importa.'),
        ('%2$s you made me kneel. My clan has told the story since.', '%2$s você me fez ajoelhar. Meu clã conta a história desde então.'),
        ('The mark %3$s left on me %2$s has not healed.', 'A marca que %3$s deixou em mim %2$s não cicatrizou.'),
    ],
    'YOU_KILLED_KIN': [
        ('You killed one of mine %7$s, %2$s. I carry the name.', 'Você matou alguém do meu sangue %7$s, %2$s. Carrego o nome.'),
        ('%2$s you took someone I loved. We are even only in the arithmetic.', '%2$s você tirou alguém que eu amava. Estamos quites só na aritmética.'),
        ('There is a grave %7$s because of you, dug %2$s. I visit it.', 'Há uma sepultura %7$s por sua causa, aberta %2$s. Eu a visito.'),
    ],
    'BETRAYED': [
        ('You sold me %2$s. I do not forget a sale.', 'Você me vendeu %2$s. Não esqueço uma venda.'),
        ('I trusted you %7$s, %2$s. That was the mistake.', 'Confiei em você %7$s, %2$s. Esse foi o erro.'),
        ('A knife in the back, %2$s, and a smile in front. I admired it.', 'Uma faca nas costas, %2$s, e um sorriso na frente. Admirei.'),
    ],
    'FAVOUR': [
        ('You did me a kindness %7$s, %2$s. I mean to repay it to the letter.', 'Você me fez um favor %7$s, %2$s. Pretendo retribuir à risca.'),
        ('%2$s you helped me when you did not have to.', '%2$s você me ajudou quando não precisava.'),
        ('I owe you for %2$s. I dislike owing.', 'Devo a você por %2$s. Não gosto de dever.'),
    ],
    'STOLE_FROM': [
        ('You took from me %7$s, %2$s, and walked out as if it were yours.', 'Você me roubou %7$s, %2$s, e saiu como se fosse seu.'),
        ('%2$s my things went missing, and so did you.', '%2$s minhas coisas sumiram, e você também.'),
        ('I want %3$s back. You know the one, from %2$s.', 'Quero %3$s de volta. Você sabe qual, de %2$s.'),
    ],
    'KILLED_FRIEND': [
        ('I cut down someone who walked with you %7$s, %2$s. Do you still look for them?', 'Derrubei alguém que andava com você %7$s, %2$s. Ainda procura essa pessoa?'),
        ('%2$s I took from you the one who stood beside you. I did not enjoy it. Much.', '%2$s tirei de você quem lutava ao seu lado. Não gostei. Muito.'),
        ('There is an empty place at your side %7$s, left %2$s. It is my work.', 'Há um lugar vazio ao seu lado %7$s, deixado %2$s. É obra minha.'),
    ],
    'TOOK_FROM_YOU': [
        ('I took something of yours %7$s, %2$s. It suits me.', 'Peguei algo seu %7$s, %2$s. Combina comigo.'),
        ('%2$s your pack was lighter when I left it. You did not notice at first.', '%2$s sua mochila estava mais leve quando a deixei. Você não notou de início.'),
        ('I still have %3$s, from %2$s. Do come and ask for it.', 'Ainda guardo %3$s, de %2$s. Venha pedir de volta.'),
    ],
    'BROKE_PROMISE': [
        ('You gave me your word %7$s, %2$s. Where is it now?', 'Você me deu sua palavra %7$s, %2$s. Onde está agora?'),
        ('%2$s you promised and did not keep it. I keep a ledger of those.', '%2$s você prometeu e não cumpriu. Mantenho um livro dessas coisas.'),
        ('A promise is a debt. You owe me one from %2$s.', 'Promessa é dívida. Você me deve uma de %2$s.'),
    ],
    'USED_SILVER': [
        ('You burned me with silver %7$s, %2$s. I smell it still.', 'Você me queimou com prata %7$s, %2$s. Sinto o cheiro ainda.'),
        ('%2$s you came with silver, as if I were a rumour.', '%2$s você veio com prata, como se eu fosse um boato.'),
        ('%3$s, silver-bright, %2$s. I have learned to look at hands.', '%3$s, brilhando em prata, %2$s. Aprendi a olhar as mãos.'),
    ],
    'USED_FIRE': [
        ('You set me alight %7$s, %2$s. A good trick. Once.', 'Você me pôs em chamas %7$s, %2$s. Bom truque. Uma vez.'),
        ('%2$s I burned because of you. I take care around torches since.', '%2$s eu queimei por sua causa. Desde então, tenho cuidado com tochas.'),
        ('%3$s in your hand, and fire in your head, %2$s. I remember.', '%3$s na mão, e fogo na cabeça, %2$s. Lembro.'),
    ],
    'USED_GARLIC': [
        ('Garlic, %2$s. Garlic! %7$s! It offended me for days.', 'Alho, %2$s. Alho! %7$s! Aquilo me ofendeu por dias.'),
        ('%2$s you hung garlic where I had to pass. Petty. Effective.', '%2$s você pendurou alho onde eu tinha de passar. Jogada mesquinha. Eficaz.'),
        ('I can still taste it, from %2$s. I will not forgive the cloves.', 'Ainda sinto o gosto, de %2$s. Não perdoo os dentes de alho.'),
    ],
    'DECLINED': [
        ('I offered you a deal %7$s, %2$s, and you said no. Bold.', 'Ofereci um trato a você %7$s, %2$s, e você recusou. Ousadia.'),
        ('%2$s you turned down my terms. The offer has aged badly.', '%2$s você recusou meus termos. A oferta envelheceu mal.'),
        ('You refused me %2$s. I am still deciding how to take it.', 'Você me recusou %2$s. Ainda decido como encarar isso.'),
    ],
    'HONOURED': [
        ('You kept your word %7$s, %2$s. It is a rarer thing than gold.', 'Você cumpriu a palavra %7$s, %2$s. É mais raro que ouro.'),
        ('%2$s you did what you said you would. I made a note of it.', '%2$s você fez o que disse que faria. Anotei.'),
        ('There is honour in you, %1$s, since %2$s. I did not expect to say so.', 'Há honra em você, %1$s, desde %2$s. Não esperava dizer isso.'),
    ],
    'BRIBED': [
        ('You paid me %7$s, %2$s, and the bargain held. Mostly.', 'Você me pagou %7$s, %2$s, e o trato valeu. Quase sempre.'),
        ('%2$s your silver bought you a quiet night. Do not make a habit of it.', '%2$s sua prata comprou uma noite quieta. Não faça disso hábito.'),
        ('Coin talks. Yours spoke well %2$s.', 'Moeda fala. A sua falou bem %2$s.'),
    ],
    'BLACKMAILED': [
        ('I know what you did %7$s, %2$s, and what it would cost you if it were told.', 'Sei o que você fez %7$s, %2$s, e o que custaria se fosse contado.'),
        ('%2$s I held your secret. I still hold it.', '%2$s guardei seu segredo. Ainda o guardo.'),
        ('One word from me, %1$s, and %2$s comes back to meet you.', 'Uma palavra minha, %1$s, e %2$s volta para encontrar você.'),
    ],
}

# riders
ARC = {
    'COWARD': [
        ('I have learned to keep a way out behind me. You taught me.', 'Aprendi a manter uma saída atrás de mim. Você me ensinou.'),
        ('Running is not shame, %1$s. Running is arithmetic.', 'Fugir não é vergonha, %1$s. Fugir é aritmética.'),
    ],
    'DUELIST': [
        ('I fight without help, and I fight clean. I would be glad if you did the same.', 'Luto sem ajuda, e luto limpo. Ficaria feliz se você fizesse o mesmo.'),
        ('I will not take you when you are down. Do not mistake that for softness.', 'Não ataco quem está no chão. Não confunda isso com fraqueza.'),
    ],
    'SCHEMER': [
        ('Nothing I do needs me to be in the room.', 'Nada do que faço exige que eu esteja na sala.'),
        ('Mind what you eat, and what your friends eat.', 'Cuide do que você come, e do que seus amigos comem.'),
    ],
    'BERSERKER': [
        ('I do not plan. I arrive.', 'Não planejo. Chego.'),
        ('Do not hurt me, %1$s. It only makes it worse for you.', 'Não me machuque, %1$s. Só piora para você.'),
    ],
    'TACTICIAN': [
        ('I walked this ground before you did. Watch where you stand.', 'Pisei neste chão antes de você. Cuide onde pisa.'),
        ('Every fight is a map. I draw it slowly.', 'Toda luta é um mapa. Eu o desenho devagar.'),
    ],
    'COLLECTOR': [
        ('I like to keep things that belonged to people I have beaten.', 'Gosto de guardar coisas de quem venci.'),
        ('What is in your pack, %1$s? Show me.', 'O que você leva na mochila, %1$s? Mostre.'),
    ],
    'ZEALOT': [
        ('I have been hunting your kind for years. I know the road.', 'Caço a sua espécie há anos. Conheço a estrada.'),
        ('It is not hatred. It is a vow, %1$s.', 'Não é ódio. É um voto, %1$s.'),
    ],
}
LEARN = {
    'BARE': [
        ('Your fists taught me where to stand.', 'Seus punhos me ensinaram onde ficar.'),
        ('I am done being surprised by bare hands.', 'Acabou a surpresa com mãos nuas.'),
    ],
    'SWORD': [
        ('I know your blade by now. It has no new questions for me.', 'Já conheço sua lâmina. Ela não tem perguntas novas para mim.'),
        ('Steel again? I have grown plates for it.', 'Aço outra vez? Criei placas para ele.'),
    ],
    'AXE': [
        ('Your axe is loud, and I have learned its rhythm.', 'Seu machado é barulhento, e aprendi seu ritmo.'),
        ('Swing it all you like. I know where it ends.', 'Balance-o à vontade. Sei onde ele termina.'),
    ],
    'BOW': [
        ('Arrows. I have a way with arrows now.', 'Flechas. Agora tenho um jeito com flechas.'),
        ('I count the string when it sings. You will not get another clean shot.', 'Conto a corda quando ela canta. Você não terá outro tiro limpo.'),
    ],
    'SILVER': [
        ('I have had silver in me. I have worked out the price.', 'Já tive prata em mim. Descobri o preço.'),
        ('Silver hurts less every time. That is how it is with fear.', 'A prata dói menos a cada vez. É assim com o medo.'),
    ],
    'FIRE': [
        ('Fire was a lesson. I wear the answer now.', 'O fogo foi uma lição. Agora visto a resposta.'),
        ('Your flames no longer find much to eat.', 'Suas chamas já não encontram muito para comer.'),
    ],
    'ARTS': [
        ('Your arts are loud in the blood. I have learned to listen past them.', 'Suas artes são ruidosas no sangue. Aprendi a ouvir além delas.'),
        ('Whatever you cast, something like it has been cast at me before.', 'O que você lançar, algo parecido já foi lançado contra mim.'),
    ],
}
BOND = {
    'ALLY': [
        ('%5$s stands with me now. We fight better than we speak.', '%5$s está ao meu lado agora. Lutamos melhor do que falamos.'),
        ('I do not walk without company any more. %5$s walks with me.', 'Já não ando sem companhia. %5$s anda comigo.'),
    ],
    'LOST': [
        ('You took %5$s from me. I say the name when I sharpen the edge.', 'Você me tirou %5$s. Digo o nome quando afio o fio da lâmina.'),
        ('%5$s would have liked to see this.', '%5$s teria gostado de ver isto.'),
    ],
    'MENTOR': [
        ('%5$s taught me everything I know, and you have just tested all of it.', '%5$s me ensinou tudo o que sei, e você acaba de testar tudo isso.'),
    ],
    'HATE': [
        ('There is %5$s as well. You are not the only name I keep.', 'Há também %5$s. Você não é o único nome que guardo.'),
    ],
    'DEBT': [
        ('I owe %5$s a life, and I pay what I owe.', 'Minha dívida com %5$s é uma vida, e pago o que devo.'),
    ],
    'RIVAL': [
        ('%5$s and I have an old quarrel. Do not stand between.', '%5$s e eu temos uma briga antiga. Não fique no meio.'),
    ],
}
MARK = {
    'SCAR': [
        ('Look at this scar. It is yours, I think.', 'Veja esta cicatriz. É sua, acho.'),
        ('The scar still itches when the weather turns, thanks to you.', 'A cicatriz ainda coça quando o tempo vira, graças a você.'),
    ],
    'CLOAK': [
        ('Do you like the cloak? It belonged to somebody, once.', 'Gostou da capa? Já foi de alguém, um dia.'),
    ],
    'BRAND': [
        ('I carry a brand for every time I have beaten you.', 'Carrego uma marca para cada vez que venci você.'),
    ],
}
CLOSE = {
    'threat.house': [
        ('Do try to be interesting this time.', 'Tente ser interessante desta vez.'),
        ('I would hate to have to end the evening early.', 'Eu odiaria ter de encerrar a noite cedo.'),
        ('Shall we?', 'Vamos?'),
    ],
    'threat.pack': [
        ('Run, if you like. I will catch you.', 'Corra, se quiser. Eu alcanço você.'),
        ('The pack is hungry.', 'A matilha está faminta.'),
        ('Bare your throat or your teeth.', 'Mostre o pescoço ou os dentes.'),
    ],
    'threat.order': [
        ('The sentence will now be carried out.', 'A sentença será cumprida agora.'),
        ('Resistance will be noted.', 'A resistência será anotada.'),
        ('Kneel, or I will see to it.', 'Ajoelhe-se, ou eu cuido disso.'),
    ],
    'respect.house': [
        ('You have earned a better class of enemy.', 'Você merece uma classe melhor de inimigo.'),
        ('Be careful what you do with my respect.', 'Cuidado com o que faz com o meu respeito.'),
        ('We understand each other, you and I.', 'Nós nos entendemos, você e eu.'),
    ],
    'respect.pack': [
        ('You walk like one of the pack. Almost.', 'Você anda como quem é da matilha. Quase.'),
        ('I will not bite first.', 'Não vou morder primeiro.'),
        ('The pack remembers a fair fight.', 'A matilha lembra uma luta justa.'),
    ],
    'respect.order': [
        ('The Order recognises conduct. Yours is on file.', 'A Ordem reconhece conduta. A sua está registrada.'),
        ('I will speak for you, if asked.', 'Falarei por você, se pedirem.'),
        ('Do not make me regret the note.', 'Não me faça lamentar a anotação.'),
    ],
    'plain.house': [
        ('Now. What shall we do about each other?', 'Agora. O que faremos um com o outro?'),
        ('Say something worth remembering.', 'Diga algo digno de lembrança.'),
        ('The evening is young.', 'A noite é uma criança.'),
    ],
    'plain.pack': [
        ('Speak. Quickly.', 'Fale. Depressa.'),
        ('The wind is changing. Say what you came for.', 'O vento muda. Diga o que veio fazer.'),
        ('Say it plain.', 'Diga claro.'),
    ],
    'plain.order': [
        ('State your business.', 'Declare sua intenção.'),
        ('Be brief. The record is long.', 'Seja breve. O registro é longo.'),
        ('Proceed.', 'Prossiga.'),
    ],
}

# the English words a Portuguese fragment must not contain, and the adjectives of the speaker's gender it must not use
ENGLISH = re.compile(r'\b(the|you|your|and|with|have|will|not)\b', re.I)
GENDERED = re.compile(r'\b(sozinh[oa]|cansad[oa]|obrigad[oa]|cuidados[oa]|insultad[oa]|pront[oa]|preparad[oa]|satisfeit[oa]|forçad[oa]|rápid[oa]|ferid[oa]|sério|séria|calm[oa]|certo|certa)\b', re.I)


def family(prefix, table, errors, out):
    for sub, pairs in table.items():
        keys = []
        for i, (en, pt) in enumerate(pairs):
            k = 'noctis.nemg.%s.%s.%d' % (prefix, sub.lower().replace('.', '_'), i + 1)
            if sorted(PH.findall(en)) != sorted(PH.findall(pt)):
                errors.append('%s: placeholders differ: %r / %r' % (k, en, pt))
            if ENGLISH.search(pt) and not re.search('[áéíóúãõçê]', pt) and len(pt.split()) > 3:
                errors.append('%s: Portuguese looks English: %r' % (k, pt))
            if GENDERED.search(pt):
                errors.append('%s: a gendered word in the speaker\'s mouth: %r' % (k, pt))
            if re.search(r'\b(o|a|os|as|um|uma|do|da|dos|das|no|na|ao|à)\s+%\d\$s', pt) and prefix != 'when':
                errors.append('%s: an article before a placeholder: %r' % (k, pt))
            if len(en) > 140 or len(pt) > 170:
                errors.append('%s: too long' % k)
            if prefix == 'ev' and '%2$s' not in en:
                errors.append('%s: an event fragment must say when' % k)
            if prefix != 'bond' and '%5$s' in en:
                errors.append('%s: only bond fragments use %%5$s' % k)
            if prefix != 'ev' and '%3$s' in en:
                errors.append('%s: only event fragments use %%3$s' % k)
            en_keys[k], pt_keys[k] = en, pt
            keys.append((k, '%3$s' in en, '%7$s' in en))
        out[prefix][sub] = keys


en_keys, pt_keys = {}, {}


def main():
    errors = []
    out = {'open': {}, 'when': {}, 'where': {}, 'ev': {}, 'arc': {}, 'learn': {}, 'bond': {}, 'mark': {}, 'close': {}}
    family('open', OPEN, errors, out)
    family('when', {k: [v] for k, v in WHEN.items()}, errors, out)
    family('where', {k: [v] for k, v in WHERE.items()}, errors, out)
    family('ev', EV, errors, out)
    family('arc', ARC, errors, out)
    family('learn', LEARN, errors, out)
    family('bond', BOND, errors, out)
    family('mark', MARK, errors, out)
    family('close', CLOSE, errors, out)
    for kind in ['KILLED_YOU', 'YOU_FLED', 'SPARED', 'HUMILIATED', 'YOU_KILLED_KIN', 'BETRAYED', 'FAVOUR', 'STOLE_FROM', 'KILLED_FRIEND', 'TOOK_FROM_YOU', 'BROKE_PROMISE', 'USED_SILVER', 'USED_FIRE', 'USED_GARLIC', 'DECLINED', 'HONOURED', 'BRIBED', 'BLACKMAILED']:
        if kind not in EV:
            errors.append('no event fragments for ' + kind)
        elif len(EV[kind]) < 3 or sum(1 for en, _ in EV[kind] if '%3$s' not in en) < 2:
            errors.append('%s needs three variants, two of them without an item' % kind)
        elif not any('%3$s' not in en and '%7$s' not in en for en, _ in EV[kind]):
            errors.append('%s needs a variant that uses neither an item nor a place (a memory without both must still be recalled)' % kind)
    for e in errors:
        print('ERROR', e)
    total_ev = sum(len(v) for v in out['ev'].values())
    combos = 0
    for kind, v in out['ev'].items():
        # five openers x the event variants x seven whens x six hour bands x four wheres x up to (1+4)*(1+2)*(1+2) riders x four closes
        combos += 5 * len(v) * 7 * 6 * 4 * 45 * 4
    print('%d fragments, %d event clauses, up to %d combinations per pact, %d errors' % (len(en_keys), total_ev, combos, len(errors)))
    if errors:
        sys.exit(1)
    if '--check' in sys.argv:
        return
    flat = {}
    for fam, subs in out.items():
        flat[fam] = {sub: [dict([('k', k)] + ([('n', 1)] if note else []) + ([('w', 1)] if where else [])) for k, note, where in keys] for sub, keys in subs.items()}
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(flat, ensure_ascii=False, indent=1, sort_keys=True) + '\n', encoding='utf-8', newline='\n')
    for code, add in (('en_us', en_keys), ('pt_br', pt_keys)):
        p = LANG / (code + '.json')
        d = json.loads(p.read_text(encoding='utf-8'))
        for k in [k for k in d if k.startswith('noctis.nemg.')]:
            del d[k]
        d.update(add)
        p.write_text(json.dumps(d, ensure_ascii=False, indent=2, sort_keys=True) + '\n', encoding='utf-8', newline='\n')
    print('wrote', OUT.relative_to(root), 'and the noctis.nemg.* keys')


if __name__ == '__main__':
    main()
