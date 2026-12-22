# Noctis • Guia para continuar o projeto

## Integração 0.3.2 alpha • 15/12/2026

Use a mesma pasta C:\Project\Noctis. O commit 32af787 contém o estado compartilhado de 0.3.1 antes deste passe, inclusive o Hall, as dungeons de Claude e os vitrais, cidades e efeitos de Codex. Veja `git diff --stat 32af787 HEAD` e [o registro atual](docs/COORDENACAO.md). As instruções de 0.3.0 abaixo são históricas. Confira primeiro `git status -sb` e as mudanças dos outros autores.

- Hall.java constrói o salão inicial. OathVault.java complementa os quatro braços na primeira visita e atualiza os salões antigos. A pedra magnética em (originX, 62, 0) é a marca de conclusão. Preserve os doze altares, saída, coordenadas e dados de retorno. A atualização sobrescreve partes da construção original na dimensão do salão.
- O gerador dungeons.py chama arena_finish.py depois da divisão em peças. Execute check_dungeons.py. Não restaure os NBT antigos por cima da arena corrigida do Ivory Colossus. Ferramentas, ordem e cenas em [TOOLS](docs/TOOLS.md).
- PactShortcuts.java usa ScreenEvent e controles configuráveis. Preserve os números dos slots, das linhagens e dos nós salvos. Todos os textos do jogo em inglês. Use JDK 25 e NeoForge 26.1.2.130. Cliente e servidor devem usar o mesmo JAR.

## Claude, leia antes de retomar • 15/12/2026

Codex trabalhou na mesma pasta `C:\Project\Noctis`. Você estava inativo durante a integração. A base local recebida foi preservada em `31614e2`. Compare com `git diff --stat 31614e2 HEAD` e confira também `git status --short` antes de editar. O registro em [docs/COORDENACAO.md](docs/COORDENACAO.md) explica por que cada arquivo mudou, como reproduzir e onde continuar. Acrescente sua própria entrada ao assumir ou concluir uma tarefa. Não restaure a árvore inteira sobre trabalho paralelo.

**Atenção aos geradores** — `tools/world2.py` recria quatro NBT retocados. Reaplique `python tools/finish_landmarks.py` depois de regenerá-los. Os fundos vampíricos são independentes em `tools/vistas.py`. Para refazer os vitrais da Blood Web use `tools/web_windows.py`. Os limites de tamanho vêm de `WebLayout.java`, inclusive no zoom distante. Preserve a ordem de Web.NODES porque ela indexa os saves.

## Sem compatibilidade de saves (decisão do usuário, 15/12/2026)

O mod ainda não foi lançado. Não mantenha migrações nem índices legados: pode reordenar `Web.NODES`, mudar chaves de dados e apagar sistemas antigos. Isso substitui as regras de compatibilidade abaixo até a primeira versão pública.

## Acordos do projeto

O usuário conversa em português brasileiro. Todo texto visível no jogo deve permanecer em inglês. A inspiração é um RPG gótico de progressão em Minecraft, com identidade visual própria, três pactos, sociedades rivais e dimensões conectadas. Priorize legibilidade em escala de 16 pixels, silhuetas reconhecíveis e efeitos que comuniquem o que vai acontecer. Use arte original e evite copiar modelos, personagens ou arquivos de outros mods.

**Documente cada alteração** no mesmo commit. Atualize CHANGELOG.md, a página de sistema relevante e a lista de verificações em docs/TESTING.md. Marque claramente o que foi implementado, observado, inferido e ainda precisa ser testado. Inclua imagens reais para mudanças visuais relevantes. Não publique logs com nomes de usuário, tokens ou caminhos pessoais. Use README.md como índice.

## Ambiente

- Diretório principal em Windows — `C:\Project\Noctis`. O projeto anterior em Documents é um instantâneo antigo. Trabalhe na árvore Git atual.
- Origem pública — https://github.com/GabrielInacior/noctis-neoforge . A branch de integração é main.
- Minecraft Java 26.1.2 (versão padrão desde 16/12/2026), NeoForge 26.1.2.130, ModDevGradle 2.0.150, Gradle Wrapper 9.2.1, JDK 25. Java 26 causou erro de bytecode 70 no Gradle original. Confira JAVA_HOME antes de rodar.
- A instalação local de jogo usa `%APPDATA%\PrismLauncher\instances\Noctis 26.1.2\minecraft\mods` (o JEI desta versão precisa também do jar `mezz_config`). O ambiente de desenvolvimento usa run/ separado. Não abra saves pessoais para testar. Preserve uma cópia fora de mods ao trocar um JAR. Não deixe duas versões ativas.
- Veja docs/TOOLS.md para os comandos dos geradores. O build normal usa os JSON, NBT e PNG versionados. Não exige Python ou Blockbench para compilar. JDK, Prism, saves e arquivos do Minecraft não devem ser enviados ao Git.

## Trabalho em paralelo

1. Leia o estado atual com `git status --short --branch`, `git log -5 --oneline` e `git remote -v`. Não descarte trabalho alheio. Confira o histórico remoto antes de integrar.
2. Use um clone independente ou uma árvore de trabalho separada e uma branch por assunto. Não execute dois clientes ou dois Gradles contra a mesma pasta run ou build. Não compartilhe um .bbmodel aberto em duas sessões.
3. Combine a fronteira de edição antes de mexer em arquivos centrais. Uma divisão possível é Codex cuidando de integração, Java, rede e testes, enquanto Claude trabalha em uma família de modelos, texturas ou um gerador isolado. É uma sugestão, não uma reserva permanente.
4. Para conteúdo novo prefira um módulo independente em br.noctis e IDs com namespace noctis. Deixe uma única pessoa consolidar Noctis.java, Foundry.java, Grimoire.java, gradle.properties, traduções e geradores compartilhados. Alterar o gerador sem incluir as saídas cria builds inconsistentes.
5. Antes de integrar, rode build e GameTest separadamente. Revise o diff, confirme que o JAR não contém Preview e publique a branch de trabalho. Use PR para explicar contrato de dados, testes e capturas. Evite force push e preserve o trabalho dos demais.
6. Se uma mudança introduzir um novo campo de rede ou alterar um slot de talento, atualize simultaneamente produtor, consumidor, testes e este arquivo. Mantenha compatibilidade com saves anteriores ou escreva uma migração.

## Mapa do código

Fontes em src/main/java/br/noctis. Pacote comum sem importações net.minecraft.client. NoctisClient é carregado apenas em Dist.CLIENT.

| Arquivo | Contrato |
|---|---|
| Noctis | Entrada, registro de relíquias, talentos, comando /noctis, ticks, atributos, mordida, transformação, viagem ao Limiar e clone após morte |
| Ledger | Payload cliente, registrador de rede versão 19 (o Atlas, bússola e mapa, registra os payloads `AtlasNet` no mesmo registrador; inclui o payload `MightNet.Pulse` com Power Level, ficha de números e leitura de ameaça; inclui os lugares com nome descobertos, `PlaceNet`; inclui a pose de cada estrutura descoberta (giro e posição, `MiniPose`) na lista `AtlasNet.Sites`, para os modelos 3D do mapa, e a ação `AtlasNet.Act.PREF` (preferência que o servidor respeita: marca de morte); inclui o mapa do mundo vivo da aba World, `RealmNet`; inclui o campo look e o dossiê da ficha de Nemesis,  diálogo, journal com capítulos do Compact, o arquivo do Infiltrado nas fichas de Nemesis, a linha do Ancião e a marca de herdeiro na ficha; cliente e servidor precisam do mesmo JAR). Valores negativos de entity identificam livro, roda e atualização de HUD. Os outros valores são IDs de entidade para forma e VFX |
| Grimoire / NoctisClient | Screen, atalhos K, R, V, HUD, roteamento de comandos e partículas. Servidor valida custo, requisitos e recarga |
| PactModel / Appearance | Conversão dos rigs para ModelPart, mistura das animações, camada de pele e renderização de guardas |
| Web / WebScreen / Callings | A Blood Web é dado: `tools/web_layout.py` gera `data/noctis/web/layout.json` (nós, anéis, elos). O gate é função do anel e do tipo (`Web.gateOf`), as artes usam o nível da arte, `Web.REQ` guarda pré-requisitos, pontos `Web.earned` = 4 + 2L + L/5, valores x`Web.POWER`. `Web.totals` guarda somas por jogador (stat, nós por raio, tier de cada Chamado). `Callings` são regras de 3 níveis por raio (5/12/22 nós). A tela mostra só o alcançável (fog), motivo do bloqueio, próximo passo, filtro, ficha e mapa. Rede inalterada (registrador 10). Auditoria: `tools/web_audit.py`, simulação: `tools/rpg_sim.py` |
| Realm / Economy / Parties / Diplomacy / Director / Gossip / Territory / RealmNet / Sim | O mundo vivo ([FACTION_AI](docs/FACTION_AI.md) seção 14): `Realm` é o SavedData `noctis:realm` (economia, partes, tratados, guerras, cercos, eventos, crônica, rumores, uma só semente salva em `rs`), com ciclos PARTY 100@61, ECON 1200@733, DIPLO 1200@907, DIRECTOR 600@397, TALK 400@151 chamados por `WorldBrain.step`. `Economy` produção, consumo e caravanas de socorro e comércio; `Parties` caravanas, colunas e hostes com corpos LOD (no máximo 28); `Diplomacy` humor, tratados, guerras e cercos em etapas; `Director` eventos; `Gossip` rumores; `Territory` anúncios, ward de spawn e `deed`; `RealmNet` payloads do mapa; `Sim` simulação sem cabeça (rodada pelo GameTest, `tools/brain_sim.py`); comando `/noctis world ...` em `RealmCommand` |
| PlaceGen / PlaceNames / PlaceNet / PlaceBook | Nomes próprios de cada instância de estrutura ([PLACE_NAMES](docs/PLACE_NAMES.md)): `PlaceGen` é o gerador puro (semente do mundo + id + chunk inicial → nome; espelhado em `tools/place_names.py`, léxico em `data/noctis/places/lexicon.json`, gerado por `place_lex_words.py` e `place_lex_text.py`), `PlaceNames` é o SavedData `noctis:places` (fila lock-free alimentada por `ChunkEvent.Load`, drenada no servidor a cada 20 ticks; descoberta por jogador em `noctis.places`; título de descoberta; API `nameAt`, `nameOf`, `label`, `discoveredFor`), `PlaceNet` é o payload só de leitura para o cliente (`PlaceNet.known()` para o atlas), `PlaceBook` é o Gazetteer (livro escrito sob demanda; em pt_br "Livro de Lugares"). Nome próprio nunca traduzido, descritor traduzido com chaves `noctis.place.*` |
| NemesisBonds / NemesisArc / NemesisFate / NemesisRecall | Rodada de profundidade dos Nemesis ([NEMESIS](docs/NEMESIS.md) seção 12): `NemesisBonds` é o grafo de relações (derivado dos campos únicos mais as arestas salvas em `NemesisData.bonds`, no máximo 240; aliados, ódios, dívidas, traições; nós de clã), `NemesisArc` os sete temperamentos (derivados da semente, não salvos) e os contra-golpes aprendidos (limitados pelo Nível de Sangue, piso 0,7), `NemesisFate` o destino da misericórdia e a vingança de parentes, `NemesisRecall` a gramática de memória (`data/noctis/nemesis/grammar.json` e chaves `noctis.nemg.*`, gerados por `tools/nemesis_grammar.py`). A aba Laços do `ClansScreen` e as seções novas da ficha vão em `NemesisNet.Pages` (`links`, `outer`) e `Dossier` (hábitos, vida, falas, laços); nenhum payload novo, registrador continua 19. A chave `sm` do save era usada duas vezes (a máscara de cicatrizes agora é `sk`) |
| Powers | Cinco poderes por facção, alcance, linha de visão, energia, recarga e filtragem de aliados |
| Clans | Reputação, IA, marcadores de estruturas, reforços e ataques locais. Usa Raiders vanilla com dados persistentes |
| Foundry / Sovereigns | Registro de materiais e equipamentos, prata, prensa, altar, chefes, recompensas e barras de vida |
| Evershade | Feature de superfície, árvores, cobertura do solo e rotas calculadas por coordenadas |
| Guide / GuideBlocks / GuideScreen / GuideState | Enciclopédia em tela cheia (tecla H, Atlas e Códices). Páginas em JSON gerado por `tools/guide_build.py` a partir de `tools/guide_src`; veja [docs/GUIDE.md](docs/GUIDE.md). Texto novo: edite `guide_src`, rode `guide_build.py` e `guide_check.py` |
| Atlas / AtlasNet / AtlasServer / AtlasData / Marks / AtlasFilter / Waypoints / CompassHud / WorldMarks / MapScreen / MapMesh / MapRenderer | Bússola, diário de missões com acompanhamento (até 5), mapa-múndi em blocos (tecla M), pontos de referência (tecla B, até 64 por jogador, validados no servidor, guardados em `AtlasData`) e filtros. Rede: `AtlasNet`, registrada pelo registrador do Ledger (versão 19) (estado, lugares, descoberta, lista e pedidos de pontos). Veja [docs/ATLAS.md](docs/ATLAS.md). Preserve `Marks.COLORS` e `Marks.ICONS` (os índices vão para o save e para a rede) e os bits de `AtlasFilter` (vão para o config) |
| Gear / GearTest | Camada simples de equipamento (docs/GEAR.md): 8 materiais de ferramenta x 4 ferramentas, 12 conjuntos de armadura (7 de minério, 5 de drops de monstros), lâmpadas de pedra-solar e aço-lunar, itens de metal que faltavam (`raw_spirit_iron`, `frostgold_ingot`, pepitas), 5 materiais de monstro e 4 blocos. As tabelas `new Mat(...)` e `new Armor(...)` de `Gear.java` são a fonte única: `tools/gear.py` as lê por regex e escreve dados, receitas, tags e nomes (não mude a forma das linhas). Ganchos pequenos (atributos, dano de prata, velocidade de escavação, tick a cada 10) fora da curva do Might. `Spoils.drop` aplica saque (looting). Arte em `tools/tex_*_gear.py`; `tools/gear_check.py` está em `tools/check.py`; `GearTest` roda dentro do teste obrigatório. Não adicione esses drops a `Spoils.MATERIALS` (viram amuletos) |
| GearKit | Segunda rodada da camada simples (docs/GEAR.md 2.6): fios temporários (pedras de amolar, têmpera, Bancada de Forja; dados em `custom_data` `noctis_edge`, só armas vanilla e ferramentas simples), munição tipo flecha, bandagens, kits, bolsas (BundleItem), corda, gancho, capas, capacete, lanternas, minério purificado, comida e as seis poções de alambique de drops. As tabelas (`new Edge`, `new Whet`, `new Ammo`, `new Wear`, `new Lantern`, `new Brew2`, `POUCHES`, `KITS`...) são lidas por regex em `tools/gear2.py`: não mude a forma das linhas. Fora da curva do Might; lâminas de linhagem e Armory não recebem fio |
| PactTest | Teste integrado com jogador simulado. O preset de GameTest inclui dimensões explicitamente |
| src/preview | Cliente de captura optativo. Cria mundo de teste e fecha o cliente ao terminar. Nunca deve entrar no JAR distribuído |

## Salvamento e compatibilidade

- Dados por jogador em getPersistentData().noctis. path usa 0 mortal, 1 vampiro, 2 lobisomem e 3 caçador. power é o recurso, xp é renome, tree é uma máscara de bits, seal é a bênção, wins registra os soberanos. end, cool, lock, cast0..4 e rite usam gameTime. A posição de retorno do Limiar usa x e z. O clone após morte remove end.
- Desde a 0.3 os 20 talentos são nós do núcleo da Blood Web (Web.TALENT_OF liga o nó ao bit de "tree"); "tree" é recalculado a partir de "web" ao pegar ou resetar nós, e a flag "webcore" marca a migração única dos personagens antigos. Novos nós de Web.NODES só podem ser acrescentados no fim. As 24 artes ficam em Web.SLOT_NODE, com posição estável por pacto e linhagem (Web.arts).
- "taught" guarda os ids das artes aprendidas de outras linhagens (Lessons). Sobrevive a morte, relog e reset da teia; o Elixir of Oblivion apaga. Arts.Sync envia os índices no último campo, `taught`.
- Os talentos originais ocupam bits 0–3. Não reordene os 20 índices. NEED contém máscaras de pré-requisitos, 8–11 liberam poderes e 16–19 os melhoram. A primeira ativa é gratuita para quem tem pacto. O teto de pontos é 16. Teste os dois lados do protocolo, inclusive jogador sem pacto, morte e troca de dimensão.
- IDs históricos como grimorio, calice, presa, medalha, elixir, espelho, limiar, bosque_rubro, vale_lunar, capela e circulo são intencionais. Traduza o nome exibido e preserve a chave.
- As estruturas precisam de jigsaw size maior que zero nesta versão. O GameTest padrão desliga geração de estruturas. Para validar worldgen real use o cliente de captura natural e procure NOCTIS GENERATED, BOUNDS e FLOOR. Um template carregado sozinho não prova geração.
- Os 288 projetos Blockbench usam caixas UV, ossos e quatro clipes. O exportador não interpreta malhas, variáveis Molang, curvas Bézier ou transformações complexas de cubos. Use rotação linear dos ossos. Exporte, confira as texturas e teste em F5. A opção --recreate-models recria as fontes e pode sobrescrever ajustes manuais.

## Prioridades para a próxima sessão

**Ordem definida pelo dono do projeto (16/12/2026), um épico por vez, com foco total:** 1) interiores e ruas, estrutura por estrutura e sala por sala; 2) densidade das texturas de todos os blocos; 3) densidade dos ícones de itens. Detalhes em [docs/ROADMAP.md](docs/ROADMAP.md). Regra geral: nada pode ser a mesma coisa com outra cor; cada facção, chefe, arte e criatura precisa de mecânica e visual próprios.

Leia as pendências em docs/TESTING.md e o último CHANGELOG.md. Verifique primeiro bugs de persistência, portais, multiplayer e regressões de geração. Para expandir arte, escolha uma única família de estruturas ou criaturas por branch. A matriz de sementes deve incluir declives, costa, mundos preexistentes e mundos novos. A captura plana comprova composição, a captura natural comprova o encaixe no terreno de uma semente.

