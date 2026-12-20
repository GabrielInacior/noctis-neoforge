"""Adds one short !lore callout to existing Guide pages (idempotent). Run before guide_build.py.
Story sources: docs/LORE.md. Secrets of the Elders are never written here: they are found in the Hall."""
import re, pathlib, sys
SRC = pathlib.Path(__file__).resolve().parent / 'guide_src'
L = {
 'maren': ("Story: Maren is the awake Elder of the Vesper bloodline and one of the thirteen who built the Hall. Her Tessera lies at Vesper Manor, her Seat. See [[lore_elders_vampire|the vampire Elders]]. ¦ História: Maren é a Anciã desperta da linhagem Vesper e uma das treze que construíram o Salão. Sua Tessera fica na Mansão Vesper, sua Sede. Veja [[lore_elders_vampire|os Anciãos vampiros]]."),
 'hrodulf': ("Story: Hrodulf is the awake Elder of the Frost bloodline. His Tessera lies at the Frost Longhouse, his Seat. See [[lore_elders_werewolf|the werewolf Elders]]. ¦ História: Hrodulf é o Ancião desperto da linhagem Frost. Sua Tessera fica na Casa Longa Gélida, sua Sede. Veja [[lore_elders_werewolf|os Anciãos lobisomens]]."),
 'aldric': ("Story: Aldric is the awake Elder of the Dawn bloodline and leads the Dawn Order. His Tessera lies at the Dawn Chapel. See [[lore_elders_hunter|the hunter Elders]]. ¦ História: Aldric é o Ancião desperto da linhagem Dawn e lidera a Ordem da Aurora. Sua Tessera fica na Capela da Aurora. Veja [[lore_elders_hunter|os Anciãos caçadores]]."),
 'bjarnulf': ("Story: Bjarnulf is the awake Elder of the Bjorn bloodline. His Tessera lies at the Bjornheim mead hall. See [[lore_elders_werewolf|the werewolf Elders]]. ¦ História: Bjarnulf é o Ancião desperto da linhagem Bjorn. Sua Tessera fica no salão de hidromel de Bjornheim. Veja [[lore_elders_werewolf|os Anciãos lobisomens]]."),
 'gorged_one': ("Story: the Gorged One is a vampire the Compact failed to save: what the blood hunger does with no law. See [[lore_trials|the three trials explained]]. ¦ História: o Empanturrado é um vampiro que o Pacto não conseguiu salvar: o que a fome de sangue faz sem lei. Veja [[lore_trials|as três provações explicadas]]."),
 'fenrath': ("Story: Fenrath is a werewolf the Compact failed to save: what the moon does with no law. See [[lore_trials|the three trials explained]]. ¦ História: Fenrath é um lobisomem que o Pacto não conseguiu salvar: o que a lua faz sem lei. Veja [[lore_trials|as três provações explicadas]]."),
 'kael': ("Story: Kael is a hunter the Compact failed to save: what zeal does with no law. See [[lore_trials|the three trials explained]]. ¦ História: Kael é um caçador que o Pacto não conseguiu salvar: o que o zelo faz sem lei. Veja [[lore_trials|as três provações explicadas]]."),
 'sovereigns': ("Story: the Sovereigns are the three Firsts, the founders of the pacts. They refused to swear to any law, so the Compact bound them at the Threshold. See [[lore_firsts|the Three Firsts]]. ¦ História: os Soberanos são os três Primeiros, fundadores dos pactos. Recusaram-se a jurar qualquer lei, então o Pacto os prendeu no Limiar. Veja [[lore_firsts|os Três Primeiros]]."),
 'kings': ("Story: each King is a Prince-regent who holds the seat of an Elder who does not wake. Their fall opens the way to that Elder. See [[lore_gehena_courts|the Courts of Gehena]]. ¦ História: cada Rei é um Príncipe-regente que ocupa a sede de um Ancião que não acorda. A queda dele abre o caminho até esse Ancião. Veja [[lore_gehena_courts|as Cortes de Gehena]]."),
 'vharn': ("Story: Vharn refused to give up his fire, so the Compact cast him out to the Nether. He and Nyx once kept the Gate to Gehena. See [[lore_exiles|the Exiles]]. ¦ História: Vharn recusou-se a abrir mão do seu fogo, então o Pacto o expulsou para o Nether. Ele e Nyx já guardaram o Portão para Gehena. Veja [[lore_exiles|os Exilados]]."),
 'nyx': ("Story: Nyx refused to stop gathering those the Compact left to fall, so the Compact cast them out to the End. They and Vharn once kept the Gate to Gehena. See [[lore_exiles|the Exiles]]. ¦ História: Nyx recusou-se a parar de acolher os que o Pacto deixou cair, então o Pacto expulsou Nyx para o End. Nyx e Vharn já guardaram o Portão para Gehena. Veja [[lore_exiles|os Exilados]]."),
 'seraph': ("Story: the Seraph is the steward of the Compact's fourteenth seat, the judge's, which stayed empty. See [[lore_seraph|the Fourteenth Seat]]. ¦ História: o Serafim é o intendente do décimo quarto assento do Pacto, o do juiz, que ficou vazio. Veja [[lore_seraph|o Décimo Quarto Assento]]."),
 'faction_vesper': ("Story: House Vesper is the Mother House of the vampires and teaches the Quiet Rule. See [[lore_houses|the Mother Houses]]. ¦ História: a Casa Vesper é a Casa-Mãe dos vampiros e ensina a Regra Silenciosa. Veja [[lore_houses|as Casas-Mãe]]."),
 'faction_frostfang': ("Story: Frostfang is the Mother House of the werewolves and teaches the Law of the Hunt. See [[lore_houses|the Mother Houses]]. ¦ História: Frostfang é a Casa-Mãe dos lobisomens e ensina a Lei da Caçada. Veja [[lore_houses|as Casas-Mãe]]."),
 'faction_dawn': ("Story: the Dawn Order is the Mother House of the hunters and teaches the Silver Rule. See [[lore_houses|the Mother Houses]]. ¦ História: a Ordem da Aurora é a Casa-Mãe dos caçadores e ensina a Regra de Prata. Veja [[lore_houses|as Casas-Mãe]]."),
 'faction_thorns': ("Story: the Court of Thorns is regent over Mother Naamah (Lilin). See [[lore_gehena_courts|the Courts of Gehena]]. ¦ História: a Corte de Espinhos é regente de Mãe Naamah (Lilin). Veja [[lore_gehena_courts|as Cortes de Gehena]]."),
 'faction_pale': ("Story: the Pale Dynasty is regent over Baba Rada (Strigoi). See [[lore_gehena_courts|the Courts of Gehena]]. ¦ História: a Dinastia Pálida é regente de Baba Rada (Strigoi). Veja [[lore_gehena_courts|as Cortes de Gehena]]."),
 'faction_cinder': ("Story: the Cinder Pact is regent over Steinar Unpaid (Draugr). See [[lore_gehena_courts|the Courts of Gehena]]. ¦ História: o Pacto de Cinzas é regente de Steinar, o Não Pago (Draugr). Veja [[lore_gehena_courts|as Cortes de Gehena]]."),
 'faction_ashen': ("Story: the Ashen Pack is the clan of Dagan the Lean (Bloodmaw), living in the ruins of Gehena. See [[lore_elders_werewolf|the werewolf Elders]]. ¦ História: o Bando Cinzento é o clã de Dagan, o Magro (Bloodmaw), que vive nas ruínas de Gehena. Veja [[lore_elders_werewolf|os Anciãos lobisomens]]."),
 'faction_penitent': ("Story: the Penitent Order is the clan of Magister Quell (Arcanum), come to Gehena to atone. See [[lore_gehena_courts|the Courts of Gehena]]. ¦ História: a Ordem dos Penitentes é o clã do Magister Quell (Arcanum), que veio a Gehena para expiar. Veja [[lore_gehena_courts|as Cortes de Gehena]]."),
 'faction_bjorn': ("Story: Bjornheim Hold is the clan of Jarl Bjarnulf (Bjorn). See [[lore_elders_werewolf|the werewolf Elders]]. ¦ História: o Forte de Bjornheim é o clã do Jarl Bjarnulf (Bjorn). Veja [[lore_elders_werewolf|os Anciãos lobisomens]]."),
 'limiar_world': ("Story: the Threshold is where the Compact bound the three Firsts, and the werewolves keep watch. See [[lore_worlds|what each world is]]. ¦ História: o Limiar é onde o Pacto prendeu os três Primeiros, e os lobisomens vigiam. Veja [[lore_worlds|o que cada mundo é]]."),
 'gehena_world': ("Story: Gehena is the Cradle, where the vampires say it all began. See [[lore_unbound_night|before the Pacts]]. ¦ História: Gehena é o Berço, onde os vampiros dizem que tudo começou. Veja [[lore_unbound_night|antes dos Pactos]]."),
 'nether_end': ("Story: Vharn and Nyx were cast out of the Compact to the two ends of the road to Gehena. See [[lore_exiles|the Exiles]]. ¦ História: Vharn e Nyx foram expulsos do Pacto para as duas pontas da estrada até Gehena. Veja [[lore_exiles|os Exilados]]."),
 'oaths': ("Story: your oath makes you the heir of one Elder of the Compact. See [[lore_compact|the Compact]]. ¦ História: seu juramento faz de você herdeiro de um Ancião do Pacto. Veja [[lore_compact|o Pacto]]."),
 'nemesis_overview': ("Story: a clan's chart of Nemeses is the road to its Elder's Seat. See [[lore_cracking|the Cracking]]. ¦ História: o quadro de Nêmesis de um clã é a estrada até a Sede do seu Ancião. Veja [[lore_cracking|a Rachadura]]."),
}
n = 0
for f in sorted(SRC.glob('*.txt')):
    if f.name.startswith('95_'):
        continue
    raw = f.read_bytes().decode('utf8')
    crlf = '\r\n' in raw
    lines = raw.replace('\r\n', '\n').split('\n')
    out = []; page = None; done = set(); changed = False
    i = 0
    def flush_page_end():
        pass
    # find page spans
    starts = [k for k, l in enumerate(lines) if l.startswith('@page ')]
    starts.append(len(lines))
    res = lines[:starts[0]]
    for a, b in zip(starts, starts[1:]):
        blk = lines[a:b]
        pid = blk[0][6:].split('|')[0].strip()
        blk = [l for l in blk if not (l.startswith('!lore') and '[[lore_' in l)]
        if pid in L:
            call = '!lore ' + L[pid]
            idx = next((k for k, l in enumerate(blk) if k > 2 and l.startswith('# ')), None)
            if idx is None:
                end = len(blk)
                while end > 0 and blk[end - 1].strip() == '':
                    end -= 1
                blk = blk[:end] + [call] + blk[end:]
            else:
                blk = blk[:idx] + [call] + blk[idx:]
            changed = True; n += 1
        res += blk
    if changed:
        f.write_bytes(('\r\n' if crlf else '\n').join(res).encode('utf8'))
print('callouts added:', n)
