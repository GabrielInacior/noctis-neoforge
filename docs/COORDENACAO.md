# Diário compartilhado de Noctis

## 20/12/2026 · Claude (worktree server) · Servidor dedicado e dois jogadores

- **O que**: primeira passagem do mod em servidor dedicado e com dois clientes reais; `NetworkTest` (GameTest dentro de `pactos`); propriedades opcionais `-PnoctisUser`, `-PnoctisJoin`, `-PnoctisGameDir` em `build.gradle` (só no `runClient`).
- **Por quê**: ninguém tinha testado multijogador; o registrador de rede é a versão 10 e cliente e servidor precisam do mesmo JAR.
- **Resultado**: nenhum crash nem dessincronia; só ruído de log (`Unprimed heightmap` com `/place`, `Block-attached entity at invalid position` nos 76 quadros do `crimson_castle`) e o `/locate` de estruturas raras que trava o servidor por minutos. Nada de código do jogo foi alterado. Detalhes, números e o que não foi rodado em `docs/TESTING.md` ("Dedicated server and two-player pass").
- **Reproduzir**: `./gradlew.bat runGameTestServer`; servidor e clientes como descrito na seção de TESTING.
- **Onde continuar**: as 27 estruturas que não puderam ser colocadas no teste (outras dimensões), cliente sem mod e LAN, e talvez um perfil do custo de `Grounded` no `/locate`.

## 19/12/2026 · Claude (worktree lore6) · Compacto, Fase 6: os Assentos dos caçadores (+ resto da Fase 5)

- **O que**: `HunterKit` (guardas de Aldric, Dorcas, Quell e Lamb; três ataques novos; Corte local de Vigias (Dorcas) e Sentinelas (Quell, Lamb)), `Seat`/`SeatText`/`Kin`/`Compact`/`Foundry`/`Eggs`/`Sounds` com os quatro caçadores, três Dread novos (Dorcas, Quell, Lamb) com rigs, vozes e ovos, `LimiarSeats` renomeada para `LodgeSeats` (agora também as três estruturas dos caçadores), cenas `scenes_elder_hunters.py` e quatro Veredictos, `HunterSeatTest`. Resto da Fase 5: cenas de lugar do Limiar ligadas (`REACH_PLACE`), partes soltas dos rigs de Oona/Dagan/Hesper, faixa de chefe do Nemesis, retratos de diálogo, `Compact.ELDERS[12]`.
- **Por quê**: o Compacto dos caçadores precisava de Anciãos jogáveis para a Corona de quatro ser possível; cada um ganhou regra de luta e caminho de amizade próprios.
- **Rede**: nenhuma mudança (versão do registrador igual). **Reproduzir**: `./gradlew.bat runGameTestServer`; `python tools/bosses.py boss_dorcas boss_quell boss_lamb` e `python blockbench/export.py`; capturas com `-PnoctisPreview -PnoctisShowcase=lodges` (`NOCTIS_SEATS=aldric,dorcas,quell,lamb`) e `-PnoctisShowcase=lairs -PnoctisNatural -PnoctisNormal`.
- **Onde continuar**: jogar as lutas à mão e equilibrar (vidas 900 a 1350 são chutes); os corpos da Corte são Pillager/Vindicator com nome; cenas `*_post` dos Anciãos (Aldric, Bjarnulf) ainda sem gancho (`reach_pending.txt`); os quatro Anciãos novos não têm página própria no Guia além do parágrafo em Ritos. Atenção: `tools/eggs.py` continua quebrando em `mirror_double`; os três ovos novos foram feitos com `egg_portraits.py` à parte. `tools/compact_items.py` regenera `cellar_key`, `unpaid_writ` e `verdant_seal` (ícones antigos da OpenAI): restaure-os do Git depois de rodá-lo.

## 19/12/2026 · Claude (worktree lore5) · Compacto, Fase 5: os Assentos do Limiar

- **O que**: `WolfKit` (guardas, ataques, Corte local, calmaria), `LimiarSeats` (marcadores de covil nas estruturas do realms sem editar a branch), `Seat`/`SeatKit`/`SeatText`/`Verdict`/`Compact`/`Kin` generalizados para o pacto dos lobos, três Dread novos (Oona, Dagan, Hesper) com rigs, vozes e ovos, cinco Tesserae e cinco heranças, cenas em `scenes_elder_wolves.py`, `WolfSeatTest`.
- **Por quê**: o Limiar é a terra dos lobisomens; cada Ancião tem mecânica, estilo e caminho de amizade próprios.
- **Rede**: nenhuma mudança. **Reproduzir**: `./gradlew.bat runGameTestServer`; `python tools/bosses.py oona dagan hesper` e `python blockbench/export.py`.
- **Onde continuar**: cenas de lugar do Limiar (`reach_pending.txt`), captura em cliente dos cinco Assentos, equilíbrio das lutas, Fase 6 (caçadores). Atenção: `tools/eggs.py` quebra em `mirror_double` (fora do SPEC) e reescreve os ícones de ovos; os três ovos novos foram feitos à parte.

## 19/12/2026 · Claude (worktree lore5) · Compacto, Fase 4: Cofre, heranças e chegada a Gehena

- **O que**: `Vault` (o Cofre e os feitos Reinar, Soltar, Remendar), `Kin` (passivas do caminho "Dada"), `Gehena.arrival`, `Verdict.ready/corona` para os três pactos, `Compact.whole`, quatro itens `heirloom_*`, `VaultTest`, cena `vault`, `scenes_vault.py`.
- **Rede**: nenhuma mudança.
- **Reproduzir**: `-PnoctisPreview -PnoctisNatural -PnoctisNormal -PnoctisShowcase=vault`.

## 19/12/2026 · Claude (worktree lore) · Compacto, Fase 4 (parte 2): o Veredito e a Corona

- **O que**: `Verdict` (Veredito no altar do Ancião jurado: matar, trair com o segredo, dizer o que ele queria), `Elders.open` escolhe a fase `verdict`, `Hall.hurt` pergunta `Verdict.lifted`, `Lessons.refusal` fecha lições a quem foi órfão ou surdo, `Compact.award` chama `Verdict.corona` (finais Tirano, Mão Oculta, Concórdia), cena `verdict`, `VerdictTest`.
- **Rede**: nenhuma mudança.
- **Fora desta parte**: Cofre e os três feitos, passiva única e herança do caminho "Dada", Veredito das outras pactos, cena de volta a Gehena.
- **Reproduzir**: `-PnoctisPreview -PnoctisNatural -PnoctisNormal -PnoctisShowcase=verdict`, `/noctis nemesis compact grant`.

## 19/12/2026 · Claude (worktree lore) · Compacto, Fase 4 (parte 1): Rada, Naamah, Steinar, herdeiro e Órfãos

- **O que**: `Seat` generalizado por `Spec` (quatro Anciãos), `SeatArena` (salas de bolso na dimensão do Salão abertas por Cellar Key, Verdant Seal e Unpaid Writ, só em Gehena), `SeatKit` (arsenal de cada um), `SeatText`, `Dread` tipos 10 a 12, escolha do herdeiro (`@heir`), coroa na pirâmide de Clãs, Órfãos (trono vazio por 3 dias, Vingador), correção da caçada de Maren (`Seat.ahead`), itens, rigs, sons, ovos, diálogos `scenes_elder_*.py`.
- **Rede**: registrador 9 para 10 (`NemesisNet.Card.heir`).
- **Fora desta parte**: o Veredito no Salão (outro commit), portas físicas nas estruturas de Gehena (as estruturas são de outra árvore; hoje as chaves abrem as salas).
- **Reproduzir**: `/noctis nemesis compact grant how elder`, `seat enter rada`, GameTest `ElderSeatTest`.

## 19/12/2026 · Claude (worktree lore) · Compacto, Fase 3 (fatia): abdicação, herdeiro e livro-razão

- **O que**: `Seat.succession` (sete dias depois do presente a Anciã abdica; o herdeiro é a maior pretensão entre os capitães de posto 5), `Rec.heir` (+25 em disputas), estado 5 do Ancião, `Nemesis.dailyTick` chama a sucessão, linhas do livro-razão no Diário, `SuccessionTest`.
- **Rede**: nenhum campo novo (o registrador continua em 9).
- **Fora desta fatia**: escolha do herdeiro pelo jogador, Órfãos após a morte, missão de favor, tabela de XP de Nemesis, aberturas dos outros Anciãos; ver o plano.

## 19/12/2026 · Claude (worktree lore) · Compacto, Fase 2: o Infiltrado (Mole)

- **O que**: `Mole` (lealdade, suspeita, patrocínio de +40, abastecer, incriminar, Ordens, descoberta, consequências do roubo), em `Seat` o sono, o alarme de 90 s, `heist`, `hunted` e `hunt` (sete noites), `Raids.Gate.PUPPET`, painel do Infiltrado e linha do Ancião na tela de Clãs, aba Compact no Diário, cena `maren_heist`, comando `/noctis nemesis turn`.
- **Contrato de rede**: registrador 8 para 9. `NemesisNet.Card` ganhou `MoleFile`, `Pages` ganhou `elder`, `Ask` ganhou as ações 4 a 7, `DialogueNet.Journal` ganhou `compact` (lista de `Chapter`). Produtores e consumidores atualizados juntos.
- **Reproduzir**: `python tools/dialogue_build.py`, `python tools/i18n.py`, `python tools/i18n_check.py`, `./gradlew.bat runGameTestServer`; capturas com `-PnoctisPreview -PnoctisNatural -PnoctisNormal -PnoctisShowcase=mole`.
- **Fronteiras**: arquivos compartilhados tocados com poucas linhas: `Nemesis` (`claim`, `exile`, `playerWon`), `NemesisVerbs` (`resolve`, `daily`), `Raids` (um portão), `Dread` (`mobInteract`, `hunt`), `Ledger` (registrador), `RaidTest` (a tabela tem 14 portões).
- **Pendências**: ver `docs/PLAN_NEMESIS_CORE.md` (seção da Fase 2: o que ficou de fora e o que é fraco). `docs/TESTING.md` diz o que foi visto no cliente.

## 19/12/2026 · Claude (worktree lore) · Compacto, Fase 1: a Tessera de Vesper de ponta a ponta

- **O que**: `Compact` (registro por jogador: como cada Tessera foi ganha e os laços, em `noctis.tess` e `noctis.bonds`), `Seat` (Maren como Assento: recebe ou cerca; a Corte de até três Nemeses da cadeia de Vesper; escudo de 0,5 enquanto a Corte vive; consequências na cadeia: `NemesisData.elder`, crônica, bounty do Príncipe, memórias, estima), o item Tessera de Vesper, o salão mostrando o encaixe em partículas (sem payload novo: o registrar continua 8), `/noctis compact` e `/noctis seat summon`, os scripts `maren_audience` e `maren_pre` agora alcançáveis (efeitos novos `bond:`, `tessera:`, `fight`), tradução nos oito idiomas, `SeatTest`.
- **Reproduzir**: `python tools/compact_items.py`, `python tools/dialogue_build.py`, `python tools/dialogue_check.py`, `python tools/i18n_check.py`, `./gradlew.bat runGameTestServer`; capturas com `./gradlew.bat runClient -PnoctisPreview -PnoctisNatural -PnoctisNormal -PnoctisShowcase=compact` (mundo normal; o mundo plano esconde a mansão abaixo do piso).
- **Fronteiras**: arquivos compartilhados tocados com poucas linhas: `Dread` (`lair`, `hurtServer`, `mobInteract`, `customServerAiStep`, `die`), `Dialogue` (campo `boss`, `holds`, `ended`), `Hall` (uma chamada), `Foundry` (um item e `stacksTo(1)`), `NemesisData` e `Nemesis` (campo `elder`, duas crônicas no fim), `NemesisCommand`. Não mexi em `Noctis.java`.
- **Pendências**: tudo o que a Fase 1 do plano listava e não entrou está em `docs/PLAN_NEMESIS_CORE.md` (Concord, rumor no NpcBrain, `avenger` e atraso do sucessor, `maren_post`, renderizador do salão no cliente). Ver `docs/TESTING.md` para o que foi visto no cliente.

## 19/12/2026 · Claude (worktree lore) · Compacto, Fase 0: cinco verdades corrigidas

- **O que**: `Web.Sync.points` usa `Web.earned` (a tela mostrava 0 pontos a um personagem novo); matar um Ancião num altar não paga mais +60 de reputação (custa 25), quem jurou a um Ancião não pode chamá-lo no altar e o Ancião não caça o próprio herdeiro (`Dread`, `Rites`, `Elders.lineOfKind`); só o elmo de um conjunto vampiro (qualquer nível) protege do sol, qualquer outro elmo só reduz o dano à metade (`Foundry.vampireHelm`, `Noctis`); item novo `trial_writ` (Escrito da Prova) dado no juramento por um efeito `give:` (`Elders.give`, `oath_lib.py`) e o rito `trial_writ`; `tools/dialogue_check.py` ganhou o lint de alcance (`--reach`, `--write-pending`, `tools/dialogue_src/reach_pending.txt`); texto do Aldric unificado (439 sentenças, Alys Marrable). Novos `tools/compact_items.py` e `CompactTest` (chamado do `PactTest`). Chaves de idioma nos oito arquivos.
- **Reproduzir**: `python tools/compact_items.py`, `python tools/dialogue_build.py`, `python tools/dialogue_check.py`, `python tools/i18n_check.py`, `./gradlew.bat runGameTestServer` (CompactTest).
- **Fronteiras**: arquivos compartilhados tocados com poucas linhas: `Dread`, `Rites`, `Noctis`, `Foundry`, `Web`, `Elders`, `PactTest` (uma linha). Branch `wt/lore`; nada enviado.
- **Pendências**: ver `docs/TESTING.md` (nada observado no cliente ainda); Fase 1 do plano (Tessera de Maren) em seguida.

## 19/12/2026 · Claude (worktree lore) · Lore, mapa dos mundos e plano do núcleo Nemesis (só documentos)

- **O que**: novos `docs/LORE.md`, `docs/WORLD_MAP.md`, `docs/PLAN_NEMESIS_CORE.md`; linhas em `README.md`, `CHANGELOG.md` e `docs/TESTING.md`. Premissa: treze Anciãos guardam cada um uma Tessera do selo do Salão; caminhos de matar, trair e fazer amizade sobre a hierarquia Nemesis; Gehena dos vampiros, Limiar dos lobisomens, caçadores no dia do Overworld.
- **Reproduzir**: nada a rodar; os números de roteiros alcançáveis vêm de um script de leitura sobre `data/noctis/dialogue` (104 de 332), citado no plano.
- **Fronteiras**: nenhum `.java`, dado ou ferramenta alterado; não rodei Gradle nem o jogo. Branch `wt/lore`; nada enviado.
- **Pendências**: perguntas ao dono na seção 7 do plano; Fase 0 do plano (pontos da Teia, reputação de Ancião, elmo, Mandado da Provação, lint de alcance) é pequena e pode ser integrada sozinha.

## 17/12/2026 · Claude · Interiores, rodada 11 (só Python e NBT)

- **O que**: `tools/town_access.py` (novo: porta, escada, escada de mão ou poço de escada para cada baú sem acesso nas dez cidades; modo `--singles` para os castelos), `tools/spawn_rooms.py` (novo: salas de spawner temáticas com plinto 3 x 3, lanternas, adereços e baú próprio nos castelos e catedrais), `tools/round11_images.py` (folhas antes e depois), passe de lâmpadas em todas as camadas de rua em `tools/street_pass.py`. NBT alterados: as dez cidades (root e `towns/<id>/*.nbt`), thorn_court, vesper_city, vharn_citadel, ivory_keep, ashen_warren, penitent_monastery, cinder_palace, blood_cathedral, ember_bastion, nyx_sanctum, hunter_village.
- **Reproduzir**: `python tools/town_access.py`, `python tools/lighting.py`, `python tools/street_pass.py`, `python tools/town_access.py --singles thorn_court vesper_city vharn_citadel`, `python tools/spawn_rooms.py`, depois `python tools/audit_interiors.py <cidade>` e `python tools/audit_structures.py <id>`. Tudo idempotente. Ordem dos singles: `castle_dress.py`, `town_access.py --singles`, `spawn_rooms.py`.
- **Fronteiras**: nenhum `.java`, lang ou fonte do guia; não rodei Gradle, cliente nem GameTest. `check.py` e `check_dungeons.py` passam. Sem commit; as rodadas 1 a 10 continuam só na árvore de trabalho, então `git checkout` desfaria tudo: use cópias para restaurar.
- **Pendências**: ver a lista "Interiors round 11" em `docs/TESTING.md` (portas, escadas, salas de spawner e baús em jogo); cavidades seladas de células não listadas nos singles (thorn_court 31) não viraram salas.

## 16/12/2026 · Claude · O Guia de Noctis (enciclopédia em tela cheia)

- **O que**: `Guide`, `GuideBlocks`, `GuideScreen`, `GuideState` (novos), tecla `H` e `/noctis guide`, Atlas e Códices abrem o Guia, aba do Guia na barra de `UiKit`. 216 páginas em JSON (`assets/noctis/guide`), geradas por `tools/guide_build.py` a partir de `tools/guide_src` (inglês e português lado a lado) e das tabelas do código. 45 imagens em `textures/gui/guide`. Arquitetura, formato e como acrescentar páginas em `docs/GUIDE.md`.
- **Reproduzir**: `python tools/guide_build.py`, `python tools/guide_check.py` (0 erros; 12 imagens pendentes listadas em `docs/GUIDE_SHOTS.md`), `python tools/i18n_check.py` (0 erros; `noctis.guide.*` pode faltar fora do pt_BR). GameTest `GuideTest` escrito e compilado, **não executado**.
- **Fronteiras respeitadas**: nenhum gerador de estrutura, cidade, masmorra, art-fx ou textura, nenhum NBT, nada de geração do Limiar ou de Gehena. Edições pequenas em `Noctis.java`, `NoctisClient.java`, `Ledger.java`, `Codex.java`, `UiKit.java`. Sem commit. Não abri o cliente.
- **Pendências**: ver o Guia em jogo (lista em `docs/TESTING.md`), capturar as 12 imagens, texto do corpo nos sete outros idiomas, e a passada que deixa os demais menus em tela cheia. `tools/check.py` hoje falha em `names == structure` por trabalho de outra sessão em estruturas, antes de chegar ao gancho do Guia (que roda por si só).

## 16/12/2026 · Claude · Gehena: geração de biomas, solo, mobs e estruturas

- **O que**: diagnóstico e correção da geração de Gehena. `tools/gehena_census.py` (novo) mede biomas, blocos vanilla, spawns e espaçamento. `tools/gehena_world.py`: clima (escala da temperatura 0.8, continentes +0.10, grade de terra por famílias fria/amena/quente), ecologia por bioma (`ECOLOGY`), spawns vanilla removidos. `tools/spacing.py`: ranking `GEHENA_RANK` com `exclusions`. Java: `Spread.java` (lista `exclusions`), `Fiends.java` (nível de Gehena para os Fiends do Overworld, spawn aquático em sangue), `Purity.java` (novo, troca terreno vanilla por blocos do bioma em chunks novos), `Gehena.java` (1 linha), `GehenaGenTest` (novo) chamado em `PactTest.run`.
- **Reproduzir**: `python tools/gehena_world.py`, depois `python tools/spacing.py`; `python tools/gehena_census.py` deve terminar com 0 problemas. Não rodei `generate.py`, `world2.py` nem os geradores de estruturas.
- **Fronteiras respeitadas**: nenhum NBT de estrutura, `Denizens`, `Clans`, `WorldBrain*`, `NpcBrain*`. Sem commit.
- **Pendências**: blocos vanilla de construção dentro dos 222 templates (o `Purity` só troca terreno); ver em jogo a proporção dos biomas (a réplica do ruído é estatística) e o spawn aquático. Detalhes em `docs/GEHENA.md`.

## 16/12/2026 · Claude · Bjornheim Hold (quinta linhagem de lobisomem) e sangue de Gehena

- **O que**: linha `bjorn` (índice 12, `Bloodline.BJORN`, pacto 2). Armadura, machado, escudo, formas de urso, decoração, facção, vila, naufrágio, masmorra com chefe, sons e sangue em Gehena. Detalhes em CHANGELOG, TESTING e TOOLS. Nada foi compilado nem jogado; Gradle e cliente não foram executados.
- **Fronteiras respeitadas**: sem edição de `Hall.java`, `OathVault.java`, `StarHall.java`, `Web*.java`, Runes, Accessories, Alchemy, Enchants, Coffin. Não houve commit.
- **Listas Java estendidas** (marcar na revisão): `Foundry.SETS` (+bjorn), `Decor` (lista de linhas e seletor de clã), `Rooftop.LINES` (+ seletor), `Chandeliers.LINES`, `Denizens.FACTIONS`, `OWN_TITLES`, `OWN_RANKS`, `roleTitle`, `rankTitle`, `EXTRA` (trocas), `voice()`, `OathStanding.PATRONS`, `Eggs` (bossIds, factionHue), `Dread.KINDS[9]`, `LEVEL`, `DAMAGE`, `box()` por chefe, escalas, ramos do tipo 9, `Fiends.box()`, `Noctis.formScale` e som de transformação, `Codex.lines` (usa `Bloodline.linesOf`), `Exclusive.ARMORY` (+skald_roundshield), `Armory.ALL` (+skald_roundshield), `Sounds.IDS` (+25), ids de som em `Spellcraft`, `HallPieces.java` (+25 props), `PactTest`. Novos: `Blood.java`, `BloodClient.java`; `Wonders.java` (água vira sangue), `NoctisClient`, `NoctisJei`, `Noctis.init`.
- **Pendências**: `Armory.blocked` sem caso para o escudo; sons `form.bear.*` sem ponto de disparo; `Hall.MOTIF/ACCENT/LIGHT` de bjorn (nó rúnico 7x7 em `docs/` e no relatório); hitbox da Seraph/Bjarnulf a validar; `lancets.py` e `chandelier_dressing.py` não tratam bjorn; salões da masmorra ainda usam mesas vanilla; não rode `oath_audio.py` nem `towns.py` sem filtro.

## 15/12/2026 · Claude · traduções

- **Texto do jogo**: cada string visível passa por `T.tr("English", args)` (lado comum, componente traduzível com fallback em inglês) ou `TC.s(...)` (telas do cliente). `T.n(...)` só marca textos guardados em tabelas. As chaves são `noctis.t.<slug>.<hash>`; artes, linhagens e preparos usam chaves estruturadas. Quem alterar um texto em inglês deve rodar `python tools/i18n.py` e traduzir as chaves novas, senão elas caem para o inglês.
- **Arquivos**: `T.java`, `TC.java`, `tools/i18n.py`, `tools/i18n_tables_data.py`, `docs/GLOSSARY.md`, `docs/i18n-report.md`. Ligado em `tools/generate.py` (último) e `tools/check.py`. Quase todos os Java de texto foram tocados de forma mecânica; nenhum id, índice ou chave de save mudou.
- **Idiomas**: os oito arquivos (`pt_br`, `es_es`, `fr_fr`, `de_de`, `it_it`, `ru_ru`, `zh_cn`, `ja_jp`) cobrem todas as chaves de `en_us.json` (4 169 na última passada). Os sete que não são português foram escritos por mim, sem revisão de falante nativo. Novos textos de Runes, Accessories, Brews, Coffin e Bjornheim que surgiram durante o trabalho também foram traduzidos.
- **Nomes que ficam em inglês de propósito**: placas dos guardas dos clãs, soberanos, reis de Gehena, servos, porque a lógica compara o texto.
- **Textos defasados corrigidos**: Codex, Grimoire e `docs/PLAY.md` falavam em renome; agora dizem Nível de Sangue e leem os limites das constantes de `Noctis`. `Rites.java` ainda tem "Blood Level 18" e "90" escritos à mão nas descrições (batem com `ELDERS` e `SERAPH` hoje).
- **A verificar**: mensagens "+N Blood XP" (Estate, Sovereigns, Denizens, Dread) contra o que o código realmente concede; larguras das traduções longas em jogo.

## 15/12/2026 · Codex · 0.3.2 alpha

O GitHub remoto estava em 0beab8c. As alterações de Claude chegaram à árvore de trabalho local. Preservei o conjunto em 32af787 antes do novo passe. O trabalho anterior inclui JEI opcional, dungeons, dimensão do juramento, inimigos, artes, materiais, progressão, cidades e adereços. A pasta compartilhada continua C:\Project\Noctis.

### Salão de pacto e jogabilidade

- Mantive as quatro direções das linhagens. Substituí as travessas planas por arcos segmentados, abóbadas, vidraças e uma cobertura que varia com o pacto. A corte vampírica recebeu uma torre com lanterna e arcos altos. A dos lobisomens tem vigas, gelo e uma abertura no cume. Os caçadores têm cúpula de cobre, quartzo e corredores com bancos. A pedra de retorno fica entre os braseiros. O selo subterrâneo evita refazer o trabalho em cada acesso e duplicar manifestações.
- O inventário de sobrevivência mostra quatro atalhos acima da janela. As ações indicam o pacto, a escola e as teclas atuais. A quarta muda do salão para a roda após o juramento. Cinco atalhos configuráveis usam as teclas numéricas do teclado estendido. O comando de jogo continua validando custo e recarga no servidor.
- NoctisClient atualiza a tela ao trocar de pacto ou linhagem e limpa a sincronização das artes e da árvore ao sair. Grimoire remove a duplicação de texto do conjunto, evita o ícone apertado de Blood Web e inclui acessos diretos. O juramento vampírico oferece 30 segundos de proteção solar, preservando durações maiores. A primeira captura mostrou o jogador em chamas durante a leitura.
- Dezesseis arenas de chefe têm pórticos, reforços, iluminação, mosaicos de piso e tempos de ativação escalonados nos trechos alterados. O piso do Ivory Colossus estava em Y local −1. Agora fica em 1 com fundação em 0. Dread filtra os visitantes elegíveis antes de escolher o alvo. Um jogador em criativo ou sem pacto perto do marcador deixava o encontro bloqueado. Há três avisos, com partículas e cancelamento se todos recuarem. Identificadores malformados são ignorados.
- Os logs apontaram 46 modelos de ovos ausentes. O gerador eggs.py agora desenha 84 ícones em 16×16 e check.py compara os IDs dos monstros. A arte usa uma matriz própria.

### Vidro, cidades e efeitos incluídos desde 0.3.0

- Lancet e lancets.py montam cenas translúcidas por vizinhança. O arco recebe contornos contínuos com dois centros. A catedral tem 354 peças. Os arquivos de 19 modelos somam 2.955 painéis, incluindo 92 cenas altas e 171 rosáceas. São números dos modelos, que podem se repetir no mundo. Em uma superfície com mais de 256 painéis conectados o desenho automático para. Separe as janelas por colunas.
- 48 peças de court.py e 75 de joinery.py, 4 vidraças, mobiliário, assentos, luminárias, barracas e pilares. Os bancos são utilizáveis. Estantes e mesas decorativas não funcionam como contêineres. O catálogo de construção tem uma aba própria. A Blood Cathedral ganhou telhados transversais, torre de cruzamento e bancos de coro. As três cidades modulares têm uma praça, um salão, uma entrada e oito lotes sorteados. Os modelos monolíticos antigos continuam disponíveis por comando.
- SpellCue, SpellLight e RiteParticle usam nove famílias visuais. O servidor envia o evento perto da origem ou do fim do efeito. O cliente limita eventos e partículas. Spellcraft evita pulsos duplicados e mantém efeitos atrasados na dimensão original. Protocolo 4. Testar multiplayer e desempenho em lutas longas continua importante.

### Limites e continuação

As cenas usam o cliente real em mundo de desenvolvimento. A montagem de teste das arenas carrega os trechos próximos do centro. Uma partida natural completa em cada bioma e um servidor com vários jogadores continuam pendentes. Testar também o encontro entre terreno inclinado e os muros externos, combinações raras de lotes, e telas estreitas com outros mods de inventário. Use regiões novas para as estruturas atualizadas. Faça backup antes de abrir um mundo antigo.

## 15/12/2026 · Codex · integração da versão 0.3.0 alpha

A pasta de trabalho é C:\Project\Noctis. O commit 31614e2 contém o estado recebido do trabalho anterior, incluindo as linhagens, novas artes, equipamentos, rituais, chefes, Gehena e os geradores. Não atribua todo esse conteúdo ao passe visual. O repositório privado estava vazio quando a integração começou.

### O que mudei e por quê

- **Grimoire.java e NightFrame.java** — a página fixa deixava espaços vazios e os ícones disputavam atenção com a paisagem. Agora o livro usa escala proporcional e o mesmo cálculo inverso para o mouse. Setas mudam a aba. Os atalhos laterais aparecem quando cabem. Os nós usam 75% do tamanho anterior, com um pequeno marcador de aprendizado. A roda de combate mantém o tamanho original. Journey agora descreve Cinder Heart, Void Eye e Crimson Gate, eliminando instruções incompatíveis com o servidor.
- **tools/vistas.py e quatro texturas vista_** — a lua antiga ficava atrás de habilidades. Desenhei novos cenários na área da árvore com espaço entre ramos para a lua e com os detalhes concentrados na base. Vesper tem torres, Strigoi uma necrópole, Lilin um aqueduto e Draugr uma escadaria funerária. A moldura de cada linhagem continua vindo do book original.
- **Web.java e WebScreen.java** — alguns ramos passavam por cima dos anéis. Mudei só as posições no grafo. IDs, ligações, custos e dados persistidos permanecem iguais. Os 169 nós incluem 12 bênçãos. Os menores usam 12 unidades em vez de 20. No zoom distante os ícones viram losangos. F enquadra, R restaura. PactTest.java testa distância mínima entre todos os pares. Showcase.java captura a visão geral.
- **ArtScreen.java e CodexScreen.java** — a rolagem agora depende do conteúdo. Selecionar uma arte bloqueada limpa a seleção anterior. Os modificadores têm dicas completas. O códice usa duas áreas de rolagem e deixa espaço para receitas.
- **tools/finish_landmarks.py** — o verso da rosácea exibia a iluminação crua. A catedral agora tem duas faces de vitral, órgão, velas e passadeira. Vesper City, Fang Hold e Hunter Village ganharam padrões de praça, faixas de entrada e estradas iluminadas, com paletas próprias. A ferramenta altera somente quatro modelos e protege dados de contêineres. Estruturas já salvas no mundo não mudam.
- **gradle.properties e documentação** — a versão ainda dizia 0.2.0. README, PLAY, TESTING e CHANGELOG apontam para a versão e as regras atuais. O índice de receitas inclui também as subpastas.

### Segunda revisão de zoom e cabeçalho

O usuário reportou sobreposição durante o zoom. WebLayout.java calcula para cada nó o vizinho mais próximo considerando as bordas quadradas. A moldura usa tamanho par para alinhar aos pixels. A visão distante usa losangos ímpares. O GameTest exercita 201 valores entre 20% e 220% e todos os 14.196 pares por valor com arredondamento conservador. Uma margem de duas unidades da GUI é reservada entre molduras. A bênção tinha desenho duplicado da moldura, agora usa uma única moldura de destaque. Os nomes dos ramos foram afastados.

Removi o título NOCTIS no topo para aproveitar esse espaço com a linhagem atual. Os novos vitrais laterais de tools/web_windows.py deixam o centro escuro e permanecem fixos para não parecerem conexões. O enquadramento e o cabeçalho podem ser verificados em docs/gallery. Foram aprovados os dois GameTests e a verificação de recursos do JAR. Os arquivos estão liberados para a próxima sessão.

### Para continuar

Confira o último commit e o diff local. Se houver outra sessão, registre aqui o responsável, os arquivos reservados e o horário antes de editar. Ao terminar registre o motivo, a verificação e os itens liberados. Evite dois processos Gradle gravando em run ou build ao mesmo tempo. Em paralelo com UI, priorize testes de geração natural em encostas, a travessia física do portal e sincronização em multiplayer. Locais de teste planos não provam distribuição em terreno natural.

Use JDK 25 e os comandos em TESTING.md. O script de vistas usa Pillow. O acabamento de NBT usa nbtlib. Confira os diffs após cada gerador, pois scripts antigos podem sobrescrever conteúdo mais recente. Não execute o pipeline inteiro para mudar apenas uma textura.

## 15/12/2026 14:10 · Claude · Gehena sem blocos vanilla, gore, armas e armaduras 3D

Reservado para esta sessão (não editar sem registrar aqui): `Flora.java`, `Wonders.java`, novo `Gore.java`, `tools/flora.py`, `tools/gehena_world.py`, novo `tools/gore.py`, `tools/held.py`, `tools/regalia.py`, `blockbench/armor_*`, e os modelos/texturas `held/` e `armor_*`. Não vou tocar em `Grimoire.java`, `WebScreen.java`, `WebLayout.java`, `ArtScreen.java`, `CodexScreen.java`, `NightFrame.java` nem nos geradores de estruturas antigas enquanto o Codex estiver com eles.

Pedidos do usuário para esta etapa: Gehena só com blocos próprios (terra, areia, neve, pedra, ardósia e afins, texturizados como o vanilla); elementos gore em Gehena e nas facções (esqueletos, sangue, estacas, cabeças de lobisomem e vampiro empaladas nas vilas de caçadores, fogueiras e piras funcionais com fogo, carne e ossos em Gehena); atalhos no menu de habilidades e UI mais limpa. A limpeza da UI fica para quem estiver com os arquivos de tela; se o Codex terminar, eu assumo e registro aqui.

## 15/12/2026 · Claude (subagente) · Gore, troféus e fogueiras

Arquivos novos: `Gore.java` (ainda não chamado: falta `Gore.init(bus);` em `Noctis.java`, logo após `Decor.init();`), `tools/gore.py`, `tools/gore_dressing.py`, `data/noctis/damage_type/impaled.json`, `recipe/gore/`. Alterados: `tools/structures.py` (kit `GORE_PLAN`/`gore_dress` chamado em `main`; o sprite do renderizador ganhou altura para modelos acima do bloco), `tools/generate.py` (gore.py depois de decor.py, gore_dressing.py depois de structures.py), 26 NBT de estruturas, `en_us.json`, tags `mineable` e `campfires`.

Por quê: o usuário pediu gore nas facções e em Gehena, cabeças empaladas nas vilas de caçadores e piras funcionais. As 15 estruturas novas do overworld/nether foram regeneradas com `structures.py` e depois `city_details.py` (verifiquei antes que isso reproduz o NBT versionado sem diferenças). As sete de Gehena NÃO podem ser regeneradas: `gehena_palette.py` já as remapeou; por isso `gore_dressing.py` só acrescenta células. O ID `blood_splatter` colidia com o bloco de Flora: o meu virou `spilled_blood` e rodei `tools/gehena_ground.py` para restaurar os arquivos dele. Verificação: `check.py` OK, `compileJava` OK. Pendente: GameTest, cliente e as checagens de TESTING.

## 15/12/2026 · Claude (subagente) · Gehena só com blocos Noctis

Arquivos alterados: `Flora.java` (arrays novos no fim, ordem antiga intacta), `Wonders.java`, `Gehena.java` (só `BIOMES`: `flesh_maw` casa 0, `charnel_fields` casa 3), `tools/flora.py` não mudou, novo `tools/gehena_ground.py` (texturas, modelos, loot, tags e nomes dos 74 blocos), `tools/gehena_world.py` reescrito, `tools/grading.py` (duas entradas), novo `tools/gehena_palette.py` (último script de `generate.py`). Verificação: `python tools/check.py` OK, `compileJava` OK, o gerador de mundo recusa blocos e features vanilla. Pendente: GameTest e captura natural (pelo lead). Paredes, cercas, metal, vidro e tecidos continuam vanilla nas estruturas porque não há equivalente Noctis.

## 15/12/2026 · Claude (subagente) · Minérios e escada de forja

Arquivos novos: `Ores.java` (ainda não chamado: falta `Ores.init();` em `Noctis.java`, logo após `Rites.init();` e antes de `ITEMS.register(bus);`), `tools/ores.py` (em `generate.py` logo após `sprites.py`), `docs/PROGRESSION.md`, `docs/gallery/ores-0.3.png`, `recipe/smithing/`, `recipe/smelting/`, `loot_table/templates/`, `loot_modifiers/`, `data/neoforge/loot_modifiers/global_loot_modifiers.json`, `data/c/tags/`, biome modifiers `ore_*`. Alterados: `tools/gehena_world.py` (só a seção de minérios, tags de hospedeiro, BASE/STEPS e as listas de glacier e salt), `tools/arsenal.py` (não escreve mais as receitas de tier), `tools/check.py` e `tools/recipe_index.py` (entendem smithing e cooking), traduções, tags `mineable`/`needs_*`, 240 receitas antigas de tier apagadas.

Por quê: o usuário pediu minérios próprios em cada dimensão e crafts menos tediosos com a mesa de ferraria. Os templates entram nos baús por global loot modifiers para não reescrever as tabelas que `towns.py` e `dungeons.py` geram. Os drops de chefes usam `LivingDropsEvent` dentro de `Ores.java`, sem tocar `Dread.java` nem `Sovereigns.java`. Pendente para quem cuida do Java: os textos de `Codex.java` (capítulos Exalted e Eternal) ainda descrevem as receitas antigas. Verificação: `compileJava` OK, `ores.py` e `gehena_world.py` OK, `check.py` passa nas receitas mas para nas estruturas novas da outra sessão (`thorn_capital`, `vesper_town`... sem structure_set/NBT). Pendente: GameTest e cliente.


## 15/12/2026 · Claude (subagente) · Masmorras gigantes e mobília de cripta

Arquivos novos: `tools/dungeons.py`, `tools/crypt.py`, `Crypt.java` (ainda não chamado: falta `Crypt.init();` em `Noctis.java`, logo após `Decor.init();` e antes de `ITEMS.register(bus);`), `structure/<id>.nbt` e `structure/dungeons/<id>/` para 20 estruturas, `template_pool/<id>.json` e `template_pool/dungeons/<id>/`, `worldgen/structure/<id>.json`, sets `giants_overworld`, `depths_overworld`, `giants_nether`, `giants_end`, `giants_gehena`, `loot_table/chests/dungeons/`, tags `has_structure/<id>`, texturas e modelos `crypt_*`, galerias `dungeons-0.3.png` e `crypt-0.3.png`. Alterados: `tools/generate.py` (crypt.py e dungeons.py depois de towns.py), `en_us.json` (nomes da cripta), `exclusion_zone` dos sets pequenos do Overworld, Nether e End (seis chunks contra os gigantes da dimensão).

Por quê: o usuário pediu castelos, catedrais, torres e masmorras gigantes com chefes, loot e spawners em todas as dimensões, longe umas das outras. Cada estrutura é desenhada inteira e cortada em peças de até 48 blocos ligadas por pares de jigsaw únicos (árvore geradora); o conector volta a ser o bloco desenhado. `max_distance_from_center` usa `horizontal` (mais 12 de padding ≤ 128) e `vertical` separados. Os blocos de `Crypt.java` aparecem como ar até o init ser ligado; crypt.py só grava tags e receitas quando encontra `Crypt.init(` em `Noctis.java`. Verificação: `check.py` OK depois de cada estrutura, validador de estados sem erros, todos os 316 pools referenciados existem, `compileJava` OK com Crypt.java. Pendente: cliente, captura natural e as checagens de TESTING.

## 15/12/2026 · Claude (subagente) · Interiores das masmorras e variantes

Arquivos alterados: `tools/dungeons.py` (variantes, novos cômodos, decoração, murais, encontros), `tools/arena_finish.py` (lógica movida para `apply(sid, edit)`, chamada pelo dungeons.py sobre a estrutura antes do corte; `dress()` mantém a rota por arquivo e o mesmo resultado), saídas em `structure/dungeons/<id>/v/` e pools com várias entradas, `loot_table/chests/dungeons/`, galeria `dungeons-0.3.png`, CHANGELOG e TESTING.

Por quê: o usuário pediu masmorras complexas com tipos de sala variados, aleatoriedade por jigsaw, riqueza visual e encontros. Cada estrutura é gerada em 3 variantes; salas inteiramente dentro de uma peça sorteiam tipo e mobília por variante, salas que cruzam a fronteira ficam iguais (por isso as peças sempre se encaixam). O primeiro elemento de cada pool continua sendo `noctis:<peça>` e as variantes ficam em `dungeons/<id>/v/`, que `check_dungeons.py` e o globo de `arena_finish.dress` ignoram. `write_sets` preserva `noctis:spread` e lê `tools/spacing.py`. Verificação: `check.py`, `check_dungeons.py` e o validador de estados OK. Pendente: cliente (ver TESTING).

## 15/12/2026 · Claude (subagente) · Retrabalho dos telhados

Arquivos novos: `tools/rooftop.py`, `tools/roof_dressing.py`, `src/main/java/br/noctis/Rooftop.java`, texturas `<linha>_shingle*`, `<linha>_roof_trim`, `<linha>_tent_canvas|fringe|rope`, modelos, estados, itens, receitas, loot e nomes dos 132 blocos de telhado, galeria `roofs-0.3.png`. Alterados: `tools/structures.py` (`gable` e `hip` aceitam `line=`; métodos novos `gable_line` e `hip_line`, nenhuma chamada existente muda), `tools/generate.py` (rooftop.py depois de decor.py, roof_dressing.py depois de chandelier_dressing.py), 84 NBT de estruturas não-dungeon, os modelos `*_tent_roof|ridge|pole`, a textura `frost_tiles`, tags `stairs`, `slabs`, `mineable`, `en_us.json`.

Por quê: o usuário achou os blocos de telhado e as tendas muito ruins. Os telhados das estruturas eram escadas de pedra lisa. A família nova tem fiadas com juntas alternadas e sombra de sobreposição, beiral curvo com pingadeira, cumeeira com pináculos, meia-cumeeira para cumeeiras de largura dois, cata-vento, console e calha. O `roof_dressing.py` reconhece planos de telhado pela forma (escada com vizinha de mesmo `facing` uma ou duas camadas acima) e só troca blocos de ardósia, madeira de telhado e cobre; o que já foi convertido não casa mais, então roda de novo sem efeito. Não alterei `Noctis.java`: falta `Rooftop.init();` logo antes de `Decor.init();`. Sem isso os NBT mostram ar no lugar dos telhados. Ordem: rooftop.py roda depois de decor.py e joinery.py (sobrescreve os modelos das tendas). Reaplique `python tools/roof_dressing.py` depois de regenerar structures.py ou towns.py. Verificação: `compileJava` OK, `check.py`, renders antes e depois de 6 estruturas. Pendente: cliente; casas de Vesper com telhado carmesim ou de tijolo do Nether ficam como estavam.

## 15/12/2026 · Claude (subagente) · Silhuetas dos ícones, HUD, livros, gemas, escudos, ovos

Arquivos novos: `tools/icons_pass.py` (roda depois de `ui_lines.py` em `generate.py`: redesenha as colunas 20..24 de `sigils_<linha>.png`, os 15 poderes inatos, e levanta o contraste de `arts.png` sem mudar moldura nem índices), `tools/icons_items.py` (roda depois de `curios.py`: 3 Codex, 3 lingotes, 2 pós, cinder_opal, eclipse_shard). Alterados: `tools/eggs.py` (84 ovos no molde de ovo do vanilla, cores dominantes lidas da textura da criatura, galeria própria), `tools/armory.py` (emblemas dos escudos desenhados em meia grade e espelhados, anel do eclipse centrado; só `shield_textures`, regenerar com `python -c` chamando `save_png`, sem rodar o `main`).

Por quê: o usuário pediu silhuetas claras, ícones de HUD legíveis (Vesper slot 20 parecia chapéu, Frostfang peixe), livros/gemas na pesada do vanilla, símbolos de escudo centrados e ovos no molde vanilla. Reproduzir: `python tools/icons_pass.py`, `python tools/icons_items.py`, `python tools/eggs.py` (idempotentes); galerias em `docs/gallery/hud-icons-0.3.png`, `icons-books-gems-0.3.png`, `shields-0.3.png`, `eggs-0.3.png`, `armor-recheck-0.3.png`.

Atenção: `tools/ui.py parse_arts()` quebrou porque `Spellcraft.java` agora usa `T.n("...")` no arquétipo (a regex espera `"..."`); `icons_pass.py` tem a sua própria cópia tolerante. `eggs.py` também foi tornado tolerante a `T.n(...)` nos nomes de Dread e Denizens. Continuar: armaduras ainda mais pesadas que o vanilla (ver TESTING).


## 15/12/2026 · Claude (subagente) · Salões e cidades únicas

Arquivos novos: `Salon.java` e `SalonPieces.java` (gerado; ainda não chamado: falta `Salon.init();` em `Noctis.java`, logo após `Decor.init();`, e na aba de arquitetura `for (var p : Salon.ALL) out.accept(Foundry.item(p.id()));`), `tools/salon.py`, `salon_kit.py`, `salon_models.py` a `salon_models4.py` (158 blocos: texturas, modelos, estados, itens, receitas em `recipe/salon/`, loot, tags, lang), `tools/city_dressing.py`, `city_plans.py`, `city_review.py`, galerias `salon-0.3.png` e `cities-unique-0.3.png`. Alterado: `tools/generate.py` (`salon.py` depois de `gore.py`, `city_dressing.py` depois de `chandelier_dressing.py`).

Por quê: o usuário pediu mais elementos (bibliotecas, tapetes, mobília, postes) e uma cidade única por facção. `city_dressing.py` edita os NBT de `structure/<id>.nbt` e `structure/towns/<id>/*.nbt` no lugar (nbtlib), só em células livres, com um programa por cidade em `city_plans.py`. Não toca nos telhados (`roof_dressing.py`) nem nas masmorras. Para refazer: `python tools/towns.py`, depois `python tools/city_dressing.py` (pula peças já vestidas). Ensaio sem tocar nos arquivos: `--src DIR --out DIR`. Rodar `Salon.init()` antes de abrir um mundo com as cidades.

## 15/12/2026 · Claude (subagente) · Arte dos caixões e redecoração das estruturas

Arquivos novos: `tools/coffin.py`, `tools/coffin_tex.py` (arte dos 10 caixões; `Coffin.java` é do coordenador), `tools/redress.py`, `tools/redress_plans.py`, `tools/redress_review.py`, galerias `coffins-0.3.png` e `redress-0.3.png`. Alterados: `tools/generate.py` (coffin após salon, redress após city_dressing), `tools/city_dressing.py` (tipos COFFIN e TALL_COFFIN, `compute_stand` separado), NBT de 73 estruturas em `structure/` e `structure/wards/`. Nenhum .java editado.

Ids dos caixões: `<estilo>_coffin` (facing, part foot|head, occupied) e `<estilo>_standing_coffin` (facing, half lower|upper, occupied); estilos pine, vesper, strigoi, lilin, draugr. Modelos `_foot/_head[_closed]` e `_lower/_upper[_closed]`.

Regras do pass: só células livres, costas na parede, frente para a sala, portas/escadas/jigsaws livres, caixão deitado com 2 células em linha e uma livre ao lado, pé na parede, altura da peça + 1 bloco, no máximo 1 peça por 9 células (3 a 20), semente pelo nome do arquivo, idempotente. O papel da sala vem dos blocos que já existem; salas vazias recebem o programa do andar (subsolo, térreo, superior).

| Estrutura | Salas e programa |
|---|---|
| vesper_manor, vesper_city | salão (piano, lareira, relógio, espelho), música, biblioteca, quarto de vampiro (caixão vesper pé na parede, guarda-roupa, espelho), hóspedes (cama de dossel), cripta (fileiras e nichos), depósito |
| blood_cathedral, vesper_blood_shrine, sunken_cathedral | capela (tapete, atril, velas, santos, caixões em pé nos nichos), cripta |
| velvet_caravan, scarlet_belfry, capela | hóspedes e salão, santuário |
| lilin_spire, nyx_sanctum, thorn_court | estudo, biblioteca, alquimia, quarto (caixão lilin ou vesper), capela com roseiras |
| strigoi_crypt, draugr_barrow | cripta (caixões strigoi ou draugr em fileira, nichos, ossuário), mortuário, dormitório de caixões |
| vharn_citadel, cinder_palace | forja, armaria de ferramentas, dormitório de caixões draugr, salão |
| dawn_chapel, gunwarden_watchtower, hunters_last_stand, hunter_village, lantern_hospice, witchfinder_*, nightblade_hideout, arcanum_observatory, ember_bastion, seraph_gate | capela, cripta de pinho, dormitório de beliches, armaria (fuzis, manequins), prisão, alquimia, observatório, biblioteca |
| frost_longhouse, winter_lodge, winter_moot, fang_hold, thornhide_grove, bloodmaw_camp, ashen_warren, moonhowl_circle, ivory_keep | casa comprida (lareira, peles, palhetas, totem), cozinha, salão de troféus, mortuário |
| penitent_monastery, void_observatory | capela, estudo, dormitório de celas, cripta de pinho, observatório |
| wards/{vesper,frost,dawn}_* | archive: biblioteca; distillery: alquimia; forge: forja; guildhall e seat: salão, quarto, hóspedes; cloister: capela; bazaar e square: barracas, poço, lampiões |

Não redecorados: as 20 masmorras (`dungeons.py` e `Crypt` estão sendo refeitos por outra sessão e a sala de cada tipo já tem mobília própria); `circulo` (círculo ao ar livre, sem salas); `moonhowl_circle`, `sunken_cathedral`, `wards/*_gate` e `*_cloister` (nenhuma sala fechada encontrada). Se `dungeons.py` terminar, basta acrescentar linhas em `redress_plans.plans()`.


## Interiores das cidades: motor de mobília (Claude, 16/12/2026)

| Arquivo | O que mudou e por quê |
|---|---|
| `tools/furnish.py` (novo) | Motor que lê a casca pronta (piso, paredes, janelas, portas com folga, escadas) e mobília cada cômodo por regras, com validação de alcance. Escadas reais (`Flight`) são construídas antes dos cômodos; programas por finalidade e por classe social (1 a 5) e um kit por facção. Escreve `tools/furnished/<cidade>.json`. |
| `tools/towns.py` | `house()`, `manor()`, `palace()`, `cabin()` chamam o motor (escada primeiro, depois os cômodos); `terrace()` restaura a coluna do vizinho depois de cada telhado; árvores do `vt_manor` entram antes do solar. Os outros tipos de prédio não foram tocados. |
| `tools/city_dressing.py`, `tools/city_plans.py` | Não vestem de novo os cômodos que o motor mobiliou (lêem `tools/furnished/`); "já vestida" passa a significar ruas com peças Salon; pilhas, placas e postes só junto às fachadas, nunca na pista. |
| `tools/audit_interiors.py`, `tools/plan_view.py` | Novas contagens (porta obstruída, pé de escada obstruído, mobília ao ar livre), teste de escada corrigido, `--crop`, grade em texto. |

Reproduzir e conferir: `docs/INTERIORS.md`. Pendente: casas compridas, salões, quartéis, forjas, tendas, claustros, mausoléus, prédios de Bjornheim e o resto da decoração de ruas em `towns.py`. Pendente no jogo: lista em `docs/TESTING.md`.

## Interiores das cidades, segunda passada: prédios cívicos, ruas e luz (Claude, 16/12/2026)

| Arquivo | O que mudou e por quê |
|---|---|
| `tools/furnish_civic.py` (novo) | Programas do motor para quartéis, salões (capela, ópera, moot, guilda, salão), casas compridas, forjas e fundição, tendas, claustro, mausoléu, torre do relógio, torre de menagem e igreja de madeira. |
| `tools/towns.py` | Os construtores correspondentes chamam o motor; `tidy_street`, `clear_gates`, lâmpadas que não ficam diante de portas, bancos de jardim ao lado dos caminhos, braseiros da arena no chão. |
| `tools/furnish.py` | O motor enxerga blocos colocados por outra sala, baú exige ar livre por cima, `dump` grava materiais de rua e meio-fio. |
| `tools/lightmap.py`, `tools/lighting.py` (novos) | Luz de bloco estimada e fontes de luz adicionadas onde a mobília fica no escuro; roda no fim de `city_dressing.py`. |
| `tools/city_dressing.py`, `tools/city_plans.py`, `tools/audit_interiors.py` | Regra de pista igual à da auditoria, só materiais de rua da cidade, novas métricas (`road_prop`, `lamp_off`, `dark`). |

Reproduzir e conferir: `docs/INTERIORS.md`. Pendente: `bj_storehouse`, barracas de Bjornheim, núcleos dos distritos, `sh_gate`, `sh_wing`, forca, pátios de treino, porões, salão do trono do palácio. `tools/check_dungeons.py` falhou na última execução porque outro processo regenerava `structure/dungeons` ao mesmo tempo. Pendente no jogo: lista em `docs/TESTING.md`.

## Interiores das cidades, terceira passada: pátios, praças, torres e salas de assinatura (Claude, 16/12/2026)

| Arquivo | O que mudou e por quê |
|---|---|
| `tools/furnish_yards.py` (novo) | Colocação externa validada (`Out`: chão firme, fora da pista, reservas), bancos, poços, antepátios, praças de mercado, andares de torre, cela da guarda, baias de porão e salão do trono. |
| `tools/towns.py` | Armazém e torre de Bjornheim refeitos; escadas penduradas em blocos sólidos (119 no castelo Vesper, 54 em Bjornheim); pátio de treino, forca, porão, salão do trono, núcleos e mercados chamam o módulo; `tidy_chests` remove baús que um telhado fechou; muralha norse desenha por último o lado com torre; casebres de Frostfang sem a fileira de mesas no chão. |
| `tools/furnish_civic.py`, `tools/city_plans.py` | Defumadouro, mesas de chá, mesas de embalsamar e biblioteca da cripta; bancos e quadro de avisos nos núcleos. |
| `tools/audit_interiors.py`, `tools/lighting.py` | Métrica `bad_ladder`; praças de alas contam como externas; escada nunca recebe luz. |

Reproduzir: `python tools/towns.py <id> --no-render`, `python tools/city_dressing.py <id>`, `python tools/roof_dressing.py <id>`. Números e pendências em `docs/INTERIORS.md`. `tools/check.py` para na cobertura de linhagens (assets `afx_*` ausentes, trabalho de outro autor) e `tools/check_dungeons.py` por arquivos de pool de dungeons ausentes (outro processo regenera). Pendente no jogo: lista em `docs/TESTING.md`.

## Bloodline art effects (Claude, 17/12/2026)

- Files: new `ArtFx.java`, `ArtFxClient.java`, `tools/art_fx*.py`, `tools/art_fx_doc.py`, 90 `afx_*` rigs and textures, sheets `docs/gallery/art-fx-*.png`, `docs/ART_FX.md`. Small edits in `Fx.java` (Prop.ART/YAW/VH/VY/PH), `FxRenderer.java` (art pose, culling box, ghost tint), `Spellcraft.java` (calls into `ArtFx` for every shape, sound fallback), `Minions.java` and `MinionRenderer.java` (arrival, alpha, ghost tint), `Arts.java` (muzzle flash of the sentry), `SpellLight.java` (per-bloodline mote), `PactTest.java` (`noctis:artfx`, with `test_instance/artfx.json`), `tools/generate.py` (`art_fx.py` after `accessory_rigs.py`).
- Reproduce: `python tools/art_fx.py` (deterministic), `./gradlew.bat runGameTestServer`. Next: look at every prop in the client and tune `ArtFx.DEFS` and the recipes; redo the weak props listed in ART_FX.md.



## Claude: town interiors, fourth pass (17/12/2026)

Files owned and changed: `tools/towns.py`, `tools/furnish_civic.py`, `tools/furnish_yards.py`, `tools/city_dressing.py`, `tools/audit_interiors.py`, `tools/lighting.py`, `tools/lightmap.py`, `tools/plan_view.py` (honours `NOCTIS_STRUCT`), new `tools/street_pass.py`, docs `INTERIORS.md`, `TESTING.md`, `TOOLS.md`, `CHANGELOG.md`, and ten settlements regenerated in `structure/towns/`. No Java, textures, rigs or other generators touched. Reproduce: `python tools/towns.py <id> --no-render`, `python tools/city_dressing.py <id>` (runs `street_pass.py` and `lighting.py`), `python tools/roof_dressing.py <id>`, `python tools/lighting.py wards`, then `python tools/audit_interiors.py <id>`. `check.py` and `check_dungeons.py` pass. Continue with: the 23 open `lamp gap` blocks (Pale), frontage pieces at raised doors, banners at gates and keeps, graveyard fences, a `door_far` audit metric.

## Claude: progression pass (16/12/2026)

Files owned and changed: new `tools/progression_audit.py`, `tools/pacing_sim.py`, `tools/progression_data.py`, `src/gametest/java/br/noctis/ProgressionTest.java`, `src/main/resources/data/neoforge/data_maps/block/strippables.json`, generated blocks in `docs/PROGRESSION.md`. Targeted edits in shared Java: `Exclusive.java` (level walls), `Web.java` (`need`, `kill`, saturation, first-kill boss XP), `Denizens.java` (ware levels, contract XP cap), `Dread.java` (`HIT_CAP`, `DAMAGE`, strike cap), `Sovereigns.java` (magic slam, king health), `Ores.java` (template tiers, `templateOf`), `Rites.java` (elder offering, Red Moon guard), `Veil.java` (shard chance), `NoctisClient.java` (tooltip line), `PactTest.java` (one call to `ProgressionTest`), lang files (three keys in nine files). No generator was run except `progression_data.py`, `i18n.py`.
Reproduce: `python tools/progression_audit.py --report`, `python tools/pacing_sim.py --report --check`, `./gradlew.bat runGameTestServer`. Open: loot tables owned by `towns.py` and `dungeons.py` (see the orphan list and sequence breaks in PROGRESSION.md); in-game tuning of every number in BALANCE.md; Elder drops of Gehenite ingots.

Claude, 17/12/2026, second half of the fourth pass: new `tools/street_items.py`; `street_pass.py` is idempotent (`tools/street_log/`, deleted by `towns.py` on a rebuild); `towns.py` gained `front_banners`, `tombs` (iron fences, ossuary shed), `garden` (parterre, rose arches); `lighting.py` and `audit_interiors.py` ignore open-sky cells in the dark metric. Order for a settlement: `towns.py <id> --no-render`, `city_dressing.py <id>` (lighting, then street pass), `roof_dressing.py <id>`, `lighting.py <id> wards`. Open: banners on halls, the last 5 audit findings.

## Claude: world brain, steps 1 to 3 of FACTION_AI (16/12/2026)

Files owned and changed: new `src/main/java/br/noctis/WorldBrain.java` (SavedData, tick, influence, discovery, standing), `WorldCommand.java` (`/noctis world`), `src/gametest/java/br/noctis/WorldBrainTest.java`; docs `FACTION_AI.md` (section 10), `TESTING.md`, `CHANGELOG.md`. Minimal edits in shared files: `Noctis.java` (one line, `WorldBrain.init();` after `Ores.init();`), `Config.java` (`worldBrain` switch and `brain()`), `PactTest.java` (`WorldBrainTest.run(test, p);` after `ProgressionTest`), and 111 new `noctis.t.*` keys in all eight lang files (added by `tools/i18n.py`, translated by hand for pt_br and with the quality gate for the others; files rewritten with LF). No tools, structures, textures or rigs touched. Nothing reads the brain for behaviour yet.
Reproduce: `./gradlew.bat runGameTestServer` (look for "[WorldBrainTest] N checks passed"), `python tools/i18n_check.py`. Next: the hand checks in TESTING.md "World brain", then build step 2 of FACTION_AI (homes and schedules for residents) using `WorldBrain.settlementsOf` and `nearest`.

## Claude: NPC brain and grudge ladder, build step 2 and section 4.8 of FACTION_AI (16/12/2026)

Files owned and changed: new `src/main/java/br/noctis/NpcBrain.java`, `Ladder.java`, `src/gametest/java/br/noctis/NpcBrainTest.java`; small edits in `Denizens.java` (goals, mind, interaction), `Clans.java` (guards marked, `Ladder.friendly`), `Veil.java` (witnesses, Masquerade), `WorldBrain.java` (version 2, `told`, raid hook), `WorldCommand.java` (`npcs`, `alarm`, `calm`), `Noctis.java` (two init lines), `PactTest.java` (one call); 76 new keys in the eight lang files; docs `FACTION_AI.md` (section 11), `TESTING.md`, `CHANGELOG.md`.
Reproduce: `./gradlew.bat runGameTestServer` (look for "[NpcBrainTest] N checks, 0 failed" and the two cost lines), `python tools/i18n.py`, `python tools/i18n_check.py`. No generators, NBT, textures or rigs were touched. Next: the hand checks in TESTING.md "NPC brain and grudge ladder", then FACTION_AI step 5 (raids) reading `WorldBrain.raidPressure`/`raidTarget`.

## Claude: the Limiar rebuilt (17/12/2026)

Files owned and changed: new `src/main/java/br/noctis/Limiar.java`, `src/gametest/java/br/noctis/LimiarGenTest.java`, `tools/limiar_*.py`, `tools/finish_limiar.py`, `tools/fiends2_limiar.py`, `docs/LIMIAR.md`; edits in `Noctis.java` (one line), `SkyClient.java`, `Fiends.java`, `Codex.java`, `Spoils.java`, `Denizens.java`, `Spellcraft.java`, `PactTest.java`, `tools/spacing.py`, `tools/generate.py`, `tools/finish_blocks.py`, `tools/density.py`, the structure and town generators' biome lists (`world2.py`, `towns.py`, `road_camps.py`, `assets.py`), the structure sets (`citadels`, `sanctuaries`, `dominions`, `limiar_*`), the `evershade` dimension type and the lang files. The old Limiar biomes are deleted. City structures now start only in Overworld biomes: regenerate with `world2.py` and `finish_landmarks.py` as usual and keep the biome lists. Reproduce: `python tools/limiar_blocks.py`, `python tools/limiar_world.py`, `python tools/limiar_census.py`, `python tools/check.py`, `python tools/i18n_check.py`, `./gradlew.bat runGameTestServer`. Hand checks in docs/TESTING.md section "The Limiar".

## Claude: town stairs, voids and reachability (17/12/2026)

Files owned and changed: `tools/towns.py` (`gable_horns` and `bj_stave` stair facing, banners, Thorn rose arches), `tools/street_pass.py` (lamp filler radius), new `tools/voidfill.py`, the templates of the ten settlements (`src/main/resources/data/noctis/structure/towns/<id>/`, `<id>.nbt`), `docs/INTERIORS.md`, `CHANGELOG.md`, `docs/TESTING.md`, `docs/TOOLS.md`. Not touched: `tools/audit_structures.py` (read only), `tools/flight_dress.py`, `tools/tower_build.py`, `tools/ember_bastion_build.py`, any `.java`.

Stair rule: a stair faces the way it climbs (stRev 0 everywhere now). Reproduce: `python tools/audit_structures.py` and the per-piece scan in INTERIORS.md; settlement order `towns.py <id> --no-render`, `city_dressing.py <id>`, `roof_dressing.py <id>`, `voidfill.py <id>`, `lighting.py <id>`. Open: about 36 chests in rooms with no way in, 10 lamp gaps, 6 dark glass cells. No Gradle or client was run.

## Claude: the Limiar, round 3 (16/12/2026)

Changed: `tools/limiar_world.py` (fog start and end and colours per biome, pinned sky), `tools/fiends2_limiar.py` (Mirror Double, Mist Weaver, Lantern Moth redone; rigs, bbmodels, textures regenerated), `Fiends.java` (three hitboxes), `tools/limiar_structures.py` (fixed the non-existent `gloamstone_brick_*` ids, new `vigil_chapel` and `moon_circle`, validation), `tools/limiar_structs_census.py`, `tools/spacing.py` (comment), `tools/check.py` (allows the two orphaned structures `capela` and `circulo`), `capela.json` and `circulo.json` (biomes back to Overworld ones), `Evershade.java` (feature removed, materials kept), the two `evershade` feature JSONs (deleted), `tools/twilight.py`, `tools/hall.py`, the seven `minecraft` tag files (stale ids), `src/preview/.../Showcase.java` (`lstructs`, `NOCTIS_LINEUP`, better ground shots), `LimiarGenTest` and `PactTest` (site names), docs. Not touched: Guide files, Hall/OathVault, `Web.NODES`. Reproduce: `python tools/limiar_world.py`, `python tools/limiar_structures.py`, `python tools/fiends2_limiar.py`, `python tools/limiar_census.py a b c d`. Open: `noctis:pactos` fails in `GuideTest` (Guide work).

## Claude: raids in phases and peace (17/12/2026)

Files owned and added: `src/main/java/br/noctis/Raids.java`, `RaidForces.java`, `Peace.java`, `RaidCommand.java`, `src/gametest/java/br/noctis/RaidTest.java`. Small edits to shared files: `Config.java` (five raid keys), `WorldBrain.java` (`Kind.RAID`, `shiftGrudge`, `claim`, the raid tick), `WorldCommand.java` (`raids` subtree, describe, reset), `Ladder.java` (truce checks, raid units never friendly, effective rung), `Denizens.java` (one line in `mobInteract`), `Noctis.java` (`Raids.init()`), `PactTest.java` (`RaidTest.run`), lang files (206 strings, pt_BR by hand), `tools/guide_src/110_factions.txt` and `titles_other.py`. Design, status and stubs: `docs/FACTION_AI.md` section 12. Reproduce: `./gradlew.bat runGameTestServer` (look for "[RaidTest] N checks, 0 failed" and the cost line), `python tools/i18n.py`, `python tools/i18n_check.py`, `python tools/guide_build.py`, `python tools/guide_check.py`. No generators, NBT, textures or Guide screen code were touched. Next: the hand checks in TESTING.md "Raids and peace", then the Nemesis system reading `Raids.roster`.

## Claude: closed panes, creative tabs, travel commands, structure import (17/12/2026)

Files owned and changed: new `tools/pane_fix.py`, `tools/tabs_lang.py`, `tools/import_structure.py`, `docs/BUILD_YOUR_OWN.md`, `src/main/java/br/noctis/CreativeTabs.java`, `TravelCommand.java`, `src/gametest/java/br/noctis/TabsTest.java`; edits in `tools/structures.py` (`connect()` knows the four tracery windows and treats every opaque Noctis cube as solid), `Noctis.java` (`registerTab` now calls `CreativeTabs.init`), `WorldBrain.java` (registers `TravelCommand`), `PactTest.java` (one call), every structure NBT with a pane or bar (11,482 of 98,117 flags changed), lang files (tab titles, travel messages).
Why: jigsaw pieces keep the connection flags saved in the NBT, so a pane at a corner left a hole where vanilla draws an L. Reproduce: `python tools/pane_fix.py --dry` (must say 0), `./gradlew.bat runGameTestServer` (look for "NOCTIS TABS"). Run `python tools/pane_fix.py` after any generator or dressing pass that moves panes or the walls behind them. Next: hand checks in TESTING.md "Panes, creative tabs and travel commands".

## Claude: nomes próprios de lugares (21/12/2026, branch wt/names)

Arquivos novos: `PlaceGen.java`, `PlaceNames.java`, `PlaceNet.java`, `PlaceBook.java`, `PlaceNamesTest.java`, `PlacesShowcase.java` (só preview), `tools/place_names.py`, `tools/place_lex_words.py`, `tools/place_lex_text.py`, `tools/i18n_places_pt.py`, `docs/PLACE_NAMES.md`, `data/noctis/places/lexicon.json`, `src/gametest/resources/place_names_golden.json`. Edições pequenas em arquivos compartilhados: `Ledger.java` (registrador "15" e `PlaceNet.register`; 13 é do atlas, 14 do might: o integrador renumera), `Noctis.java` (`PlaceNames.init()`), `Config.java` (`placeNames`, `placeTitles`), `Dialogue.java` (slot `place` com nome próprio e slot novo `near`), `DialogueQuests`, `QuestFamilies`, `QuestTemplates` (títulos), `Director`, `NemesisLife`, `NemesisNet`, `NpcBrain`, `Parties`, `Realm`, `RealmCommand`, `RealmNet`, `WorldCommand` (trocam `T.tr(WorldBrain.siteName(..))` por `PlaceNames.label(..)`), `PactTest` (uma linha), `Showcase.java` (uma linha), `tools/check.py`, `tools/i18n_check.py` (prefixo `noctis.place.`), `tools/dialogue_lib.py` e três arquivos `tones_*` (slot `near` e seis linhas), `tools/guide_src/90_world.txt` (página `places_names`).
Por que: o jogo só conhecia o nome do TIPO de uma estrutura. Como reproduzir: `python tools/place_names.py --build && python tools/place_names.py --check`, `./gradlew.bat runGameTestServer` (procure `PlaceNames`). Onde continuar: o atlas lê `PlaceNet.known()` (veja a seção "What the atlas must call" em `docs/PLACE_NAMES.md`); falta um NPC cartógrafo que entregue o Gazetteer (hoje só `/noctis places gazetteer`).
## Claude: spells anywhere (20/12/2026, branch wt/spells)

Files owned and added: `Innate.java`, `SpellKit.java`, `SpellShake.java`, `src/gametest/java/br/noctis/SpellTest.java`, `src/preview/java/br/noctis/SpellShowcase.java`, `tools/spell_table.py`, `tools/i18n_spells_pt.py`, `docs/POWERS.md`. Edited in shared files: `Powers.java` (the target search and refusal removed; `INFO` rewritten), `Arts.java` (target, around, hurt, no-target fallbacks), `Spellcraft.java` (`hit`, `foe`, `powerMult`, fallbacks), `SpellCue.java` (`KICK`), `SpellLight.java`, `Config.java` (two keys), `NoctisClient.java`, `PactTest.java` (one call), `Showcase.java` (one scene), `tools/guide_src/50_arts.txt`.
Why: powers refused to cast without a monster in sight. Reproduce: `./gradlew.bat runGameTestServer` (look for "NOCTIS SPELLS"). Not touched: stat growth (wt/might). Network registrar unchanged.

## Claude: spells review fixes (20/12/2026, branch wt/spells)

Independent review of the spells branch, all findings fixed except what belongs to other worktrees. Done: global field and rune caps (oldest of anyone goes first), a true per-tick budget for particles, props and cues (`SpellKit.newTick`), `Spellcraft.levelMult` removed (the single scaling entry is `Spellcraft.powerMult`, hook `powerHook`), hit gaps per spell and target, half armour for PHYS and SILVER, a hit cap, PvP decision (`spellPvp`, default false), absorption that was clamped to zero everywhere, thicker targetless melee arts, outliers re-tuned, `SpellTest` rewritten to count what is shown, line endings of `CHANGELOG.md` and `docs/TOOLS.md` restored to main's. **For the integrator:** do not let this branch edit `Bloodline.java`; apply POWERS section 8 (wire `Spellcraft.powerHook = Might::spellMult`, replace the eight direct `hurtServer` calls of `Bloodline.art` and the blunderbuss with `Spellcraft.legacyHit(p, m, base, LINE)`, and the Nightblade "No target in sight." return with `Spellcraft.shadowDash(p)`). New dev switch: `-PnoctisSpellOnly`. Not touched: Atlas, Compass, Map, Waypoints, Might, ore files, Place*, structures.

## Claude: spell visuals, legacy arts, Might builds, Elites (21/12/2026, branch wt/spells)

Files: `Spellcraft.java` (trace and chain cues, `chainStyle`), `SpellCue.java` (4 styles, `tone`, `send` returns boolean), `SpellLight.java` (bolt, beam, lightning, chain, impact), `RiteParticle.java` (`flash`), `Bloodline.java` (legacy arts through `legacyHit`), `Might.java` (`artGear`, Elites), `Fiends.java` (one call), `MightClient.java` (language refresh), `ArtFx.java` (two recipes, Deadeye size), `tools/art_fx_fix_bolts.py` (slim blood drop) and its rig/textures, `tools/might_sim.py`, `SpellTest`, `MightTest`, `SpellShowcase` (preview only), the five spell sheets.
Why: the bolt and chain read as red cannon blocks; the legacy arts bypassed the hit method; the simulation had one build. Reproduce: `python tools/might_sim.py --check`, `./gradlew.bat runGameTestServer`, `NOCTIS_SPELLS=arts ./gradlew.bat runClient -PnoctisPreview -PnoctisShowcase=spells`. Continue: re-review the props of the other flying arts; Elites in a live world; the pact arts of `Arts.java` could use the new cue styles. Strings: "Elite %s" (`tools/i18n_might_pt.py`).
