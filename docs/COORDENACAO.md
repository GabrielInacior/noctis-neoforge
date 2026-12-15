# Diário compartilhado de Noctis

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
