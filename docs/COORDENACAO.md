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
