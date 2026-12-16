# Diário compartilhado de Noctis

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

