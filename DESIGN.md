---
name: AIdam’s Rib
description: Consulta genealógica editorial com evidências rastreáveis.
colors:
  paper: "oklch(96.6% 0.015 94)"
  surface: "oklch(99.4% 0.009 94)"
  paper-2: "oklch(94.8% 0.015 111)"
  paper-3: "oklch(93.3% 0.015 111)"
  ink: "oklch(32.9% 0.035 166)"
  muted: "oklch(47.8% 0.024 132)"
  rule: "oklch(87.3% 0.022 113)"
  edge: "oklch(62.8% 0.033 130)"
  field: "oklch(33.6% 0.049 174)"
  accent: "oklch(33.6% 0.049 174)"
  accent-hover: "oklch(41.7% 0.061 170)"
  accent-ink: "oklch(96.6% 0.015 94)"
  or: "oklch(86.6% 0.125 93)"
  or-wash: "oklch(94.1% 0.053 96)"
  focus: "oklch(50.0% 0.100 81)"
  gules: "oklch(41.2% 0.104 18)"
  brass: "oklch(69.7% 0.091 87)"
  brass-light: "oklch(87.8% 0.054 89)"
  brass-ink: "oklch(52.4% 0.080 84)"
  doc-bg: "oklch(93.3% 0.023 129)"
  doc-edge: "oklch(71.1% 0.046 138)"
  rel-bg: "oklch(92.3% 0.076 95)"
  rel-ink: "oklch(42.5% 0.082 81)"
  rel-edge: "oklch(65.1% 0.108 88)"
  hyp-bg: "oklch(91.5% 0.024 40)"
  hyp-edge: "oklch(64.0% 0.080 26)"
  disabled: "oklch(91.7% 0.011 101)"
  disabled-ink: "oklch(49.1% 0.016 116)"
  on-field: "oklch(96.6% 0.015 94)"
  on-field-muted: "oklch(89.0% 0.026 136)"
  tree-branch-1: "oklch(87.6% 0.025 147)"
  tree-branch-2: "oklch(90.3% 0.085 94)"
  tree-branch-3: "oklch(85.0% 0.036 37)"
  tree-branch-4: "oklch(87.0% 0.055 92)"
  tree-root: "oklch(79.0% 0.128 94)"
  tree-empty: "oklch(91.2% 0.014 97)"
  tree-unknown: "oklch(84.3% 0.019 145)"
typography:
  display:
    fontFamily: "Source Sans 3, Segoe UI, system-ui, sans-serif"
    fontSize: "2.592rem"
    fontWeight: 500
    lineHeight: 1.15
    letterSpacing: "-0.025em"
  headline:
    fontFamily: "Source Sans 3, Segoe UI, system-ui, sans-serif"
    fontSize: "1.8rem"
    fontWeight: 500
    lineHeight: 1.15
    letterSpacing: "-0.015em"
  title:
    fontFamily: "Source Sans 3, Segoe UI, system-ui, sans-serif"
    fontSize: "1.25rem"
    fontWeight: 500
    lineHeight: 1.3
  body:
    fontFamily: "Source Sans 3, Segoe UI, system-ui, sans-serif"
    fontSize: "1.0625rem"
    fontWeight: 400
    lineHeight: 1.6
  label:
    fontFamily: "Source Sans 3, Segoe UI, system-ui, sans-serif"
    fontSize: "0.8125rem"
    fontWeight: 400
    lineHeight: 1.6
  figure:
    fontFamily: "Source Sans 3, Segoe UI, system-ui, sans-serif"
    fontSize: "1.8rem"
    fontWeight: 400
    lineHeight: 1.15
rounded:
  control: "3px"
  card: "4px"
spacing:
  3xs: "2px"
  2xs: "4px"
  xs: "8px"
  sm: "12px"
  md: "16px"
  lg: "24px"
  xl: "40px"
  2xl: "64px"
  3xl: "96px"
  4xl: "144px"
components:
  button:
    backgroundColor: "{colors.surface}"
    textColor: "{colors.ink}"
    rounded: "{rounded.control}"
    padding: "8px 16px"
    height: "44px"
  button-pressed:
    backgroundColor: "{colors.or}"
    textColor: "{colors.accent}"
  button-primary:
    backgroundColor: "{colors.accent}"
    textColor: "{colors.accent-ink}"
    rounded: "{rounded.control}"
  site-bar:
    backgroundColor: "{colors.field}"
    textColor: "{colors.on-field}"
  genealogy-switcher:
    textColor: "{colors.on-field}"
    rounded: "{rounded.control}"
    padding: "8px 12px"
    height: "52px"
  badge-documentado:
    backgroundColor: "{colors.doc-bg}"
    textColor: "{colors.accent}"
    rounded: "{rounded.control}"
    padding: "2px 8px"
  badge-relato:
    backgroundColor: "{colors.rel-bg}"
    textColor: "{colors.rel-ink}"
    rounded: "{rounded.control}"
    padding: "2px 8px"
  badge-hipotese:
    backgroundColor: "{colors.hyp-bg}"
    textColor: "{colors.gules}"
    rounded: "{rounded.control}"
    padding: "2px 8px"
---


# Design System: AIdam’s Rib

## Overview

A linguagem existente combina títulos editoriais, leitura documental e navegação de acervo. A hierarquia vem de tipografia, espaço e divisórias; os documentos e suas incertezas continuam centrais. Este registro descreve o código compartilhado em `site/`, sem propor uma identidade nova.

**Key Characteristics:**

- Source Sans 3 em todos os títulos, textos e controles.
- Papel claro com estrutura verde escura e acentos amarelos e vermelhos.
- Listas abertas, divisórias discretas e navegação textual.
- Leitura heráldica da paleta: sinople (verde) é o campo, ouro marca a seleção, goles (vermelho) marca a dúvida, prata (marfim) é o papel e o latão traça os filetes.

## Colors

### Primary

Verde (sinople) é o campo: `--color-field` pinta a barra do topo, a barra da árvore e o rodapé; `--color-accent`, o mesmo tom, marca links e a ação principal. O hover usa `--color-accent-hover`. Todas as cores ficam em `site/src/styles/tokens.css`, em OKLCH, com os nomes antigos (`--green`, `--paper`…) como apelidos.

### Secondary

Amarelo identifica foco e seleção em controles comuns. Na barra da árvore, marfim identifica o modo selecionado; latão e latão claro definem bordas e rótulos. Vermelho aparece em hover de links, divergências e hipóteses.

### Neutral

Papel é o fundo geral; superfície clara acolhe campos e menus. Tinta sustenta o texto, muted a informação secundária e line as divisórias. Focus é o contorno sobre fundos claros.

## Typography

Source Sans 3 é a única família, variável e local, com `font-display: swap`. O WOFF2 vem de `@fontsource-variable/source-sans-3`; a licença está em `site/public/fonts/source-sans-3-OFL.txt`. Preserve os fallbacks registrados nos tokens.

**The Reading Rule.** Use Source Sans 3 em títulos, corpo, controles e informação documental; estabeleça hierarquia por peso, tamanho e espaço.

A escala usa razão 1.2 a partir de 17px: display (2.592rem), headline (1.8rem), title (1.25rem), corpo (1.0625rem) e rótulos (0.8125rem); pesos 400, 500 e 600. Parágrafos ficam entre 65ch e 75ch; títulos limitam a largura (28ch no H1, 32ch no H2) e usam `text-wrap: balance`, listas e células `pretty`. Números de registro usam algarismos tabulares. Rótulos são caixa normal, sem espaçamento extra entre letras.

## Layout

O site é uma ferramenta de consulta: uma barra só, em sinople, traz a marca e o seletor da genealogia na primeira linha e os destinos da genealogia como abas na segunda; um filete duplo de latão (`--fillet`) fecha a barra e abre o rodapé. No celular, as abas quebram em linhas, sem menu escondido. Cada página abre com um cabeçalho (`.page-head`): título e explicação à esquerda, números reais do registro à direita (`.figures`, algarismos tabulares, filetes verticais entre eles). Coleções de registros (genealogias, pessoas, fontes) são livros de registro: linhas com filete, sem caixas (`.register`, `.register-table`), abertos por um filete duplo de latão; no celular, cada linha da tabela vira um bloco rotulado. Na árvore, o gráfico vem primeiro; abaixo, o registro de pessoas à esquerda e a fila de pesquisa (próximas ações, perguntas e divergências) à direita, e por fim o catálogo de fontes.

O conteúdo central tem largura máxima (1440px), centralizado, com margem lateral de 64px (24px até 60rem, 16px até 40rem). Espaçamentos usam a escala de tokens (`--space-*`, de 2px a 144px). As duas colunas do perfil e da fonte usam proporção (1.8fr / 1fr) com largura mínima lateral (260px).

Até (75rem), o registro de pessoas e a fila de pesquisa se empilham, assim como o catálogo da página inicial. Até (60rem), cabeçalhos de página, colunas e a família do perfil viram uma coluna, e o seletor ocupa o espaço ao lado da marca. Até (40rem), as tabelas de registro viram blocos rotulados e as abas quebram em linhas. A escala tipográfica usa razão 1.2 a partir de 17px: H1 (2.592rem), H2 (1.8rem), H3 (1.25rem); pesos 400, 500 e 600.

## Elevation & Depth

A estrutura é plana: cor, bordas e divisórias separam as regiões. O resumo da pessoa selecionada fica abaixo do canvas, com borda discreta, sem sombra e sem cobrir a árvore. O menu de genealogias também usa borda, sem sombra.

## Shapes

Controles têm cantos de 3px; superfícies (o resumo da pessoa, a moldura do gráfico, a área de envio) têm 4px. Registros de pessoas, fontes e genealogias permanecem abertos, delimitados por filetes; o filete duplo de latão abre cada livro de registro.

## Components

### Buttons

Botões comuns usam superfície clara e borda; o estado pressionado usa ouro sobre sinople. A ação principal da tela (ler pessoa, colocar no centro) usa sinople com texto marfim. Campos e botões têm altura mínima (44px), com exceção dos checkboxes; em telas de toque, links soltos em listas e tabelas também recebem 44px. Hover altera cor; foco usa contorno visível (3px), afastado (4px), em ouro sobre a barra verde. Desativado combina opacidade, cursor e o atributo nativo.

### TreeToolbar

`TreeToolbar.astro` agrupa modo de visualização, pessoa central com acesso ao perfil e um disclosure nativo “Ajustes”, inicialmente fechado, que contém gerações e “Mostrar filhos e uniões”. Verde profundo, marfim e borda dupla fina de latão evocam a referência ao Brasil imperial solicitada, sem alegar reprodução histórica. Os selects permanecem nativos e os modos usam `aria-pressed`.

No explorador, a composição usa três grupos. Em container (65rem), as larguras se redistribuem; em (43rem), a pessoa central ocupa a segunda linha e Ajustes fica ao lado dos modos. Em (18rem), os ícones dos modos se ocultam, preservando os textos. Regras compartilhadas em (34rem) continuam compactando controles. Ícones não encolhem. Controles principais preservam mínimo (44px); selects e resumo de Ajustes usam (54px).

### Exploração e contexto familiar

A visualização inicial enquadra todas as gerações selecionadas. A faixa externa de zoom oferece afastar, aproximar, “Ler pessoa” e “Visão completa”, com orientação textual de estado. “Ler pessoa” aproxima a seleção ou a pessoa central; fica indisponível quando o alvo não existe no gráfico. Não force leitura de todos os nomes na visão geral: preserve o enquadramento completo e o caminho explícito para leitura ampliada.

Rótulos do canvas usam Source Sans 3, texturas com `SRGBColorSpace` e retângulos calculados para caber nos setores do Fan Chart. Nascimento mantém local e data. A bandeira depende de país explícito e da detecção de ligadura do glifo; quando indisponível, usa código textual entre colchetes, como `[BR]`. Isso não representa nacionalidade inferida.

`FamilyContext.astro` oferece vínculos da pessoa central em HTML nativo, com pais, filhos e uniões conforme os dados. Seus botões abrem o mesmo resumo que o gráfico, preservando estado, natureza e referências de fonte; links de perfil continuam disponíveis. Trocar o centro sincroniza o contexto. O resumo fica abaixo do gráfico, com ações para abrir perfil, mudar centro e fechar. Escape fecha e devolve foco ao acionador conectado ou ao botão de leitura.

A busca textual mostra contagem, estado vazio e ação de limpar com retorno de foco. Falha de WebGL oculta o canvas vazio e desativa ações de câmera, preservando contexto HTML, busca, perfis e fontes. Pessoa, modo, gerações e checkbox familiar permanecem na URL; preserve essas escolhas ao navegar pelo estado da árvore.

### Artefato da família

O artefato da árvore (`site/artifact/index.html`, `family.css`, `artifact.js`) segue esta ordem:
- **Cabeçalho:** o título e o resumo da história em texto corrido, em duas colunas no desktop. Abaixo vêm os números de pessoas, gerações e fontes, e depois o filete duplo de latão.
- **Palco:** à esquerda, a árvore numa área rolável em papel-2. Os mais antigos ficam em cima. Cada pessoa tem um retrato da carta num anel de sinople, o nome e os anos. O casal fica lado a lado, ligado por uma barra, e uma linha desce até o filho. A cor e o tracejado das linhas seguem a evidência da filiação. À direita, fixo, fica o painel com a carta Até Adão, o nome, a família em miniatura (casal em cima, filho embaixo), a união com o seu estado, os fatos e os vínculos.
- **Seleção:** a pessoa escolhida fica em ouro claro com borda de ouro. O parceiro ganha borda de sinople e o filho, borda tracejada de sinople. As linhas do casal até o filho se desenham em sinople. A carta entra girando, depois a barra do casal cresce, a linha desce e o filho aparece. Com movimento reduzido, tudo aparece pronto.
- **Celular:** o painel vai para baixo da árvore, e a página rola até a carta ao tocar numa pessoa.
- Depois do palco vêm a linha do tempo com mapa do mesmo recorte, as pessoas e as fontes.

### Linha do tempo

A página **Linha do tempo** e o artefato compartilham `site/timeline/timeline.css` e `timeline.js`. A ordem da página é esta: os controles (Reproduzir na cor de sinople, que passa a ouro com o rótulo Pausar enquanto toca; década anterior e próxima; um estado textual com a década e os totais), a régua das décadas, o mapa e a lista da década.

- **Régua:** fica sob o filete duplo de latão. Cada década é um botão com uma barra de latão proporcional aos eventos. A década atual usa ouro, com `aria-current`.
- **Mapa:** é um SVG plano, com terra em superfície, mar em papel-3, divisas em filete e nenhuma sombra.
  - Pontos da década atual: ouro com borda de sinople e o nome do lugar.
  - Pontos aproximados (estado ou país): contorno tracejado.
  - Décadas anteriores: pontos pequenos de latão.
  - Retratos: a ilustração da carta Até Adão de cada pessoa, recortada na cabeça e nos ombros, num anel de sinople acima do lugar (abaixo, quando uma seta chega de cima). Até quatro retratos por lugar; os demais viram um selo “+n” em sinople. Sem retrato, as iniciais em sinople sobre a superfície.
  - Setas entre registros seguintes da mesma pessoa em outro lugar: traço de tinta de latão, anel vazado na origem e ponta triangular no destino. Ao chegar a década, a seta se desenha e o retrato da pessoa, com anel de ouro, percorre o caminho; ao chegar, entrega o lugar ao retrato do destino. Décadas anteriores mantêm a seta a 30%.
  - Cada retrato tem embaixo o nome e o último sobrenome, com halo de superfície. A pessoa fica no mapa de uma década para outra, no último lugar registrado. Numa década sem registro dela, o anel fica tracejado e o rosto, um pouco apagado. O nascimento de um filho conta como registro da mãe, e um casamento com data e lugar conta para os dois cônjuges.
  - Os eventos da década viram animação, nesta ordem:
    1. as mudanças, uma depois da outra;
    2. o nascimento, com o retrato surgindo;
    3. o óbito registrado: um † em tinta à esquerda do retrato, que depois se apaga;
    4. a saída de quem não tem óbito registrado: o retrato se apaga sem o †, na década seguinte a 90 anos do nascimento.
  - A reprodução espera os eventos da década antes de avançar. Lugares próximos alternam os grupos de retratos acima e abaixo do ponto.
  - Os rótulos, os retratos e as pontas mantêm o tamanho na tela em qualquer largura; no celular os retratos ficam a 62%.
- **Mudanças de lugar entre registros:** acima da lista da década, uma grade com o retrato, a pessoa, origem → destino (município com UF ou “estado”) e os dois registros com data.
- **Lista da década:** é um livro de registro com data, evento e pessoa, local citado com a nota de precisão, etiqueta de evidência e fontes. No celular, os botões de década mostram só os ícones e a régua rola por dentro, sem rolagem lateral da página.
- **Movimento reduzido:** as transições de pontos, setas e retratos são desligadas e ninguém percorre o caminho. Com o JavaScript desligado, todas as décadas aparecem juntas, com as setas desenhadas e os retratos.

### Inputs / Fields

Campos herdam a fonte de leitura, usam superfície clara, borda e cantos de controle. Rótulos permanecem visíveis. Não substitua controles nativos sem preservar teclado e identificação acessível.

### Cards / Containers

Pessoas, fontes e genealogias são registros, não cartões: linhas com filete inferior, nome em destaque, estado da evidência como etiqueta, nascimento e identificador em colunas próprias. Separadores com ponto médio não são usados; o estado de um valor vai entre parênteses ou em etiqueta. Fontes mantêm seus próprios links de acesso, inclusive documentos locais.

### Chips

Etiquetas distinguem documentado, relato e hipótese por texto e cor. Preserve os termos explícitos; cor isolada não comunica confiança.

### Navigation

A barra apresenta a marca (link para o catálogo), o seletor de genealogia e, abaixo, as abas da genealogia com estado atual por `aria-current` (ouro, sublinhado de 2px). Sem genealogia, a barra mostra Genealogias e Enviar documentos. Não há menu escondido: no celular as abas quebram em linhas. Ajustes fecham por clique externo e Escape, devolvendo foco ao resumo. Rótulos da barra da árvore usam caixa normal, sem espaçamento extra entre letras.

A escolha é um disclosure nativo (`details` / `summary`) com links, não um combobox de formulário. O resumo mostra rótulo e título atual; o menu repete título e escopo, marca o atual e oferece acesso a todas as genealogias. Escape fecha e devolve foco ao resumo; clique externo fecha. O resumo fica na barra, com borda de latão no hover e altura mínima (52px; 44px no celular); o menu, claro, tem lista rolável limitada (22rem). Preserve o componente `GenealogySwitcher.astro` nas páginas que usam `Base.astro`.

## Do's and Don'ts

- **Do** reutilizar o layout compartilhado e os tokens existentes para novas páginas.
- **Do** manter fontes locais, foco visível e redução de movimento.
- **Do** distinguir evidências, relatos e hipóteses também por texto.
- **Don't** substituir links documentais por informação disponível apenas no gráfico.
- **Don't** introduzir uma fonte diferente por página ou transformar o seletor de genealogias em formulário sem necessidade funcional.

Registro extraído do código compartilhado e conferido no fluxo de leitura guiada, navegação por teclado, busca e alternativa sem WebGL em desktop e celular.
