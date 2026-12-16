---
name: generate-person-card
description: Exibir no perfil ou exportar em SVG a carta ilustrada do baralho Até Adão de uma pessoa ou de todas as pessoas de uma genealogia existente.
---

# Gerar cartas ilustradas do baralho Até Adão

Use a árvore e o ID estável da pessoa indicados no pedido. Uma URL de perfil como `/trees/<árvore>/people/<pessoa>/` já fornece ambos. Se o pedido for para ver a carta, abra ou indique esse perfil. Ele compõe o SVG a partir dos dados atuais da árvore. No perfil, um toque vira a carta e mostra o verso comum do baralho: “Até Adão” e o símbolo do AIdam’s Rib. A [coleção de exemplos fictícios](../../examples/person-cards/) mostra a frente e o verso.

## Exportar os SVGs

1. Na raiz do projeto, simule com `npm run person-cards -- --tree trees/<árvore> --person <pessoa>`. Para todas as pessoas da árvore, omita `--person <pessoa>`.
2. Informe a quantidade de cartas e o destino da simulação. Com a gravação confirmada, repita o comando com `--write` e confira os arquivos em `trees/<árvore>/.archive/person-cards/`: `<pessoa>.svg` (frente) e `<pessoa>-verso.svg`. Entregue o caminho de cada SVG solicitado ou, no lote, a pasta e a quantidade gerada.
3. Para imprimir numa gráfica no tamanho padrão de cartas (63 × 88 mm, o de Pokémon e Magic), acrescente `--print` à simulação e à gravação. A exportação grava também `<pessoa>-print.svg` e `<pessoa>-verso-print.svg`, com 69 × 94 mm (3 mm de sangria em cada lado) e sem o filete escuro na linha de corte. Entregue esses arquivos e oriente o corte em 63 × 88 mm, com cantos arredondados pela gráfica. Não redimensione à mão os SVG do perfil. O harness ainda não gera PDF: se a gráfica exigir, diga isso ao usuário e não converta com ferramentas que ignorem o ajuste de largura do texto.
3. Use o mesmo gerador para atualizar as exportações após uma revisão da árvore. As cartas de famílias reais ficam no acervo privado. Reserve os exemplos versionados a personagens inteiramente fictícios.

## Interpretar a ilustração

A figura e o traje são interpretações gráficas de época. O texto da carta vem só da ficha da própria pessoa. Todas as cartas têm o mesmo tamanho, a proporção da carta padrão de 63 × 88 mm (360 × 503 unidades; 12 unidades de letra dão cerca de 6 pt no papel), qualquer que seja o conteúdo: o texto longo diminui até o menor tamanho legível na impressão, quebra linha e, se ainda faltar espaço, termina em “…”. A ilustração aparece numa janela horizontal, enquadrando cabeça e ombros. O topo traz uma estrela com a data de nascimento à esquerda e o local de nascimento à direita; abaixo vêm o nome e a figura; o corpo traz, cada bloco marcado por um ícone à esquerda do valor e sem rótulo escrito, as profissões (martelo) com o símbolo do sexo (♀ ou ♂) na mesma linha, a aparência (olho), o resumo da vida (broto) e as conquistas (troféu); o rodapé traz a data e o local do óbito, quando a pessoa faleceu, sem a palavra “óbito”. Um sexo registrado com outro valor aparece por escrito. Valores em hipótese ou sem avaliação levam “(?)”; o grau de evidência completo fica na descrição do SVG e nos dados do perfil. Confira a distinção entre nascimento e óbito, a grafia dos lugares e a precisão das datas.

A figura usa apenas registros documentados ou relatados, nunca hipóteses:

- **Sexo**: o campo `sexo` da ficha ou o papel de mãe ou pai numa filiação. Sem esse registro, ou com registros em conflito, a figura usa um cabelo neutro, na altura do queixo, sem coque nem corte curto.
- **Aparência**: o objeto `caracteristicas_fisicas` da ficha, com `cor_cabelo`, `tipo_cabelo` (liso, ondulado, cacheado, crespo ou calvo), `cor_olhos`, `cor_pele`, `pelos_faciais` (barba, bigode, cavanhaque), `estatura` e `sinais_particulares`. Cada traço é um fato com `valor`, `estado` e `fontes`. Cabelo, olhos, pele e barba mudam a figura; todos os traços aparecem em texto na linha “Aparência”. Sem traço registrado, o rosto fica no tom do papel e o cabelo em tinta, cores de gravura que não afirmam nada sobre a pessoa. O cabelo sempre aparece, mesmo sob chapéu.
- **Vida e conquistas**: os campos `resumo_vida` (um fato) e `conquistas` (lista de fatos) da ficha, impressos como “Vida” e “Conquistas” e nunca usados na figura. O resumo tem uma ou duas frases neutras, até cerca de 200 caracteres, escritas só com fatos registrados da própria pessoa; o estado dele é o do fato mais fraco resumido. Cada conquista (nomeação, diploma, cargo, terra adquirida, fundação, prêmio) leva a própria fonte e o próprio estado. Relato de família fica como `relato`; sem fonte, fica fora. Elogios sem fato (“grande homem”) não entram. Sem esses campos, os blocos não aparecem.
- **Época**: as datas de nascimento e óbito da pessoa. Na falta do nascimento, vale o primeiro registro da vida adulta: casamento, ocupação, residência, óbito ou o nascimento de um filho. Datas contestadas deixam a época indefinida.
- **Ofício**: a ocupação registrada da pessoa escolhe a cena, como costura, lavoura, escrita ou ensino.
- **Cruz**: ao lado da data e do local do óbito, só com fé cristã registrada da própria pessoa: campo `religiao`, rito cristão (batismo, crisma, primeira comunhão ou casamento religioso) ou ofício eclesiástico, como padre ou pastor.

Nome próprio, sobrenome, a região, a fé de um parente, a profissão ou a aparência de um parente, fotografias não identificadas ou a geração na árvore não bastam para atribuir sexo, ofício, época, fé ou traços físicos. Traços físicos costumam constar em carteiras de identidade, passaportes, fichas consulares e de imigração, alistamento militar e algumas certidões de óbito (a “cor”); transcreva o termo do documento, sem traduzi-lo para outra categoria. Se o usuário quiser completar a figura, registre o dado com fonte pelo fluxo de [atualização da genealogia](../add-family-members/SKILL.md). A carta acompanha a ficha na próxima geração do site ou da exportação.
