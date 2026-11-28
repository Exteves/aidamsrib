---
target: trees/{person} — página da árvore
total_score: 24
max_score: 40
na_heuristics:
p0_count: 0
p1_count: 2
target_identity: "site/src/pages/trees/[tree]/index.astro"
target_fingerprint: "sha256:69dad9d6b7697c06d500db1a49f1cb666b27f7d2526fdcea949f069846c341dc"
target_path: site/src/pages/trees/[tree]/index.astro
timestamp: 2026-10-30T10-54-15Z
slug: site-src-pages-trees-tree-index-astro
---
Method: dual-agent (A: /root/critique_a · B: /root/critique_b)

Escopo: `site/src/pages/trees/[tree]/index.astro`, a página da árvore em `/trees/<genealogia>/`, nas visões Landscape e Fan Chart. Modo: Operate, com conteúdo de leitura. Conferência visual em 1440 × 1000 e 390 × 844.

## Veredito

A identidade está coerente: sans serif, verde profundo, marfim e filetes dourados formam uma linguagem própria. A maior oportunidade é tornar a árvore tão legível e acessível quanto seus controles. A página transmite cuidado, mas exige esforço demais para reconhecer pessoas no gráfico.

## Saúde do design: 24/40 — aceitável

Nota heurística; ainda há melhorias relevantes na experiência.

| Heurística | Nota /4 | Principal observação |
|---|---:|---|
| Visibilidade do estado | 3 | Modo ativo claro; busca sem contagem ou mensagem de vazio. |
| Correspondência com o mundo real | 3 | Vocabulário familiar; os nomes ingleses dos modos pedem explicação. |
| Controle e liberdade | 2 | Reenquadramento disponível; falta retorno ao centro anterior. |
| Consistência e padrões | 3 | Controles coesos; instruções de mouse também aparecem no celular. |
| Prevenção de erros | 3 | Consulta sem ações destrutivas e incertezas identificadas. |
| Reconhecimento em vez de memória | 2 | Nomes pequenos dificultam reconhecer parentes antes de selecionar. |
| Flexibilidade e eficiência | 2 | Centro e gerações ajustáveis; exploração contextual depende de ponteiro. |
| Estética e minimalismo | 2 | Contexto e ferramentas ocupam a chegada antes do conteúdo principal. |
| Recuperação de erros | 2 | Há alternativa ao WebGL; a busca vazia não orienta recuperação. |
| Ajuda e documentação | 2 | Legenda útil; faltam orientações para toque e escolha de visualização. |
| **Total** | **24/40** | **Aceitável** |

## O que funciona

- A toolbar tem grupos claros, seleção reconhecível e controles nativos. O acabamento imperial é contido e consistente.
- Relato, hipótese e documentação aparecem em texto, além das cores. Isso ajuda a explorar sem transformar possibilidades em certezas.
- Perfis, lista textual e próximos passos conectam a visualização à investigação. Há caminhos úteis fora do WebGL.

## Prioridades

### 1. [P1] O enquadramento inicial torna os nomes ilegíveis

No Landscape, os cartões ficam com texto minúsculo; no celular, a família inteira vira um conjunto de miniaturas dentro de aproximadamente 350 × 500 px. O Fan Chart também reduz os rótulos, e alguns atravessam as divisões dos setores.

**Impacto:** o usuário precisa descobrir o zoom antes de reconhecer quem está vendo.

**Correção:** definir tamanho mínimo legível em pixels de tela, abrir um ramo próximo com expansão progressiva e adaptar o conteúdo ao zoom. No leque, posicionar e limitar os rótulos à geometria de cada setor. Fonte principal: `tree.js`, funções de texto e enquadramento.

**Comandos adequados:** `$impeccable layout` e `$impeccable typeset`.

### 2. [P1] A exploração contextual dos vínculos depende de ponteiro

O canvas é ocultado da árvore de acessibilidade, e os nós são selecionados por eventos de ponteiro. Os selects e a lista permitem acessar pessoas, mas não reproduzem a seleção de uma conexão e seu resumo contextual.

**Impacto:** usuários de teclado têm acesso parcial à informação e à exploração.

**Correção:** oferecer uma estrutura HTML sincronizada com pais, filhos e uniões da pessoa central, permitindo abrir o mesmo resumo por teclado. Colocar também “Pular para o conteúdo” antes do cabeçalho: atualmente ele aparece aproximadamente na décima parada de Tab.

**Comando adequado:** `$impeccable harden`.

### 3. [P2] A árvore aparece tarde demais, especialmente no celular

Em desktop, o canvas começa por volta de 710 px abaixo do topo. Em 390 × 844, a primeira tela ainda termina nos controles. Marca, contexto, título e ferramentas chegam antes do objeto principal da página.

**Impacto:** a chegada comunica configuração antes de permitir reconhecer a família.

**Correção:** compactar o contexto móvel e reunir ajustes secundários em uma área recolhível. Preservar a identidade da toolbar, mantendo modo e pessoa central prontamente acessíveis. Reavaliar altura do canvas e enquadramento juntos.

**Comandos adequados:** `$impeccable adapt` e `$impeccable distill`.

### 4. [P2] Uma busca sem correspondência faz as pessoas desaparecerem em silêncio

O filtro oculta os cartões, mas não informa contagem, vazio ou como recuperar a lista.

**Impacto:** o usuário precisa inferir se houve erro, ausência de dados ou apenas falta de correspondência.

**Correção:** exibir “Nenhuma pessoa encontrada”, a consulta usada e uma ação “Limpar busca”; anunciar a contagem com status acessível.

**Comando adequado:** `$impeccable harden`.

## Carga cognitiva e jornada

**Moderada: 3 de 8 critérios falharam** — tamanho dos grupos, quantidade de escolhas e hierarquia de chegada. A navegação tem seis destinos, e os seletores têm listas extensas quando abertos; as 52 pessoas não são 52 opções simultaneamente expostas na tela.

A chegada transmite seriedade. A principal queda ocorre ao tentar ler o gráfico; o resumo da pessoa e o acesso às fontes devolvem segurança quando o usuário consegue selecionar o nó.

## Personas: pontos de atenção

- **Sam, usuário de teclado:** alcança controles e perfis, mas não a mesma exploração contextual dos vínculos.
- **Casey, usuário de celular:** precisa rolar antes de ver a árvore e recebe uma instrução sobre roda do mouse.
- **Alex, pesquisador frequente:** consegue compartilhar uma URL contextual, mas o histórico do navegador não permite revisitar cada centro explorado, pois as mudanças usam `replaceState`.

## Observações menores

- Acrescentar descrições em português aos nomes Landscape e Fan Chart ajudaria iniciantes.
- A seleção de filhos e uniões não é preservada na URL.
- O detector sinalizou linhas extensas em blocos documentais; é um ajuste secundário diante da legibilidade do gráfico.

## Evidência automática

A varredura CLI da página Astro retornou **zero alertas**, mas seu escopo não cobre todo o CSS compartilhado nem os textos desenhados no canvas.

O detector executado no navegador sinalizou comprimento de linhas, paleta creme, travessões e agrupamentos. Creme corresponde à preferência explícita; travessões em registros e agrupamentos funcionais não comprovam defeito visual. As contagens exibidas pelo overlay divergiram das entradas enumeradas, portanto não foram usadas como número confiável de problemas.

Não houve overflow horizontal nos dois tamanhos inspecionados. A análise de teclado combinou navegação real e leitura do código; não incluiu leitor de tela físico.

## Questão de projeto

A abertura deve maximizar a quantidade de ancestrais no quadro ou permitir reconhecer imediatamente a família da pessoa central?
