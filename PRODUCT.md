# AIdam’s Rib

<!-- impeccable:product-schema 1 -->

## Platform

web

## Users

Pessoas que investigam a própria família com orientação de um agente, inclusive quando dispõem apenas de lembranças e documentos dispersos. Público inferido do histórico de uso e confirmado pelo usuário na inicialização.

## Product Purpose

Investigar e organizar genealogias brasileiras, transformando relatos e documentos em árvores navegáveis com evidências rastreáveis. O sucesso é compreender as conexões familiares e suas incertezas, localizar lacunas e orientar a próxima investigação verificável.

## Operating Context

- Cada genealogia começa com uma entrevista, com uma pergunta por mensagem. Origem, migrações e procedência dos relatos orientam as buscas por ramo, território e época.
- O usuário deposita arquivos em `trees/<identificador>/inbox/`. O agente preserva os originais, cataloga documentos em `sources/` e registra IDs compartilhados em `data/fontes.json`.
- Um documento pode sustentar afirmações sobre várias pessoas e relações, com localizadores específicos e sem cópias por pessoa.
- Google e FamilySearch ajudam a localizar acervos; registros civis, paroquiais, Hemeroteca e outros arquivos são escolhidos conforme a investigação.
- O site é consultado localmente. Sua criação não autoriza publicação.

## Capabilities and Constraints

- Escopo atual: genealogias brasileiras. Acervos estrangeiros apoiam origens e migrações das famílias investigadas; suporte geral a outros países é uma expansão futura.
- Cada árvore possui dados e fontes próprios em `trees/<identificador>/`. Uma única aplicação Astro com Three.js em `site/` descobre os metadados e usa rotas contextualizadas por árvore. Consultar e instalar a última versão estável do Astro ao criar ou atualizar a aplicação, registrando versão e lockfile; explicitar instalações pendentes.
- Landscape e Fan Chart usam o FamilySearch como referência de disposição e navegação. A abertura preserva a visão completa das gerações selecionadas, com zoom guiado para ler uma pessoa, ações de aproximar/afastar e retorno à visão completa. Vínculos em HTML oferecem a mesma seleção contextual por teclado. Busca de pessoas informa contagem, ausência de resultados e recuperação da lista.
- Nas duas visões da árvore, mostrar local e data de nascimento abaixo do nome, preservando confiança e precisão; a bandeira indica o país explícito do local, sem presumir nacionalidade. Fontes devem oferecer links aos originais locais e aos acervos online quando disponíveis, sem copiar documentos privados para arquivos públicos.
- Perfis apresentam recortes reais dos trechos documentais que sustentam seus parentescos, com fonte, página, vínculo, confiança e acesso ao original. Recortes são compartilhados por ID entre perfis; capturas ainda não verificadas permanecem pendentes.
- Cada pessoa tem perfil próprio com URL baseada em ID estável, parentescos navegáveis, eventos, fontes e incertezas. A consulta textual permanece disponível sem WebGL.
- Relatórios de investigação apresentam lacunas dos ascendentes, cronologia e conflitos, cobertura das evidências e distribuição geográfica, com escopos de ascendência pelos vínculos aceitos e árvore inteira. Os achados ligam a perfis e fontes da genealogia, preservam precisão, revisões pendentes e limites da análise; orientam a pesquisa sem comprovar parentescos ou migrações automaticamente.
- Fatos documentados, relatos e hipóteses são distintos. Preservar versões conflitantes, grafias literais, precisão das datas e natureza das filiações. Não inferir parentesco pelo sobrenome nem papel parental pelo nome.
- Ancestrais compartilhados mantêm um único ID, mesmo aparecendo em várias posições no gráfico.
- PDFs podem exigir extração textual, OCR e conferência visual. Não declarar leitura, transcrição ou validação que não ocorreu.
- Dados de pessoas vivas exigem proteção; credenciais, sessões e documentos privados não integram arquivos públicos do site.

## Brand Commitments

Nome: **AIdam’s Rib**. Comunicação em português, profissional, direta e investigativa. As referências ao FamilySearch orientam a navegação das árvores; o produto mantém identidade própria. Preferências confirmadas pelo usuário: amarelo, verde escuro e vermelho escuro; tipografia inteiramente sem serifa. A aparência deve remeter ao Brasil imperial de forma contemporânea, com marfim, verde profundo, filetes dourados e composição formal, preservando a praticidade da consulta.

## Evidence on Hand

- `AGENTS.md`: regras gerais, escopo, tecnologias e privacidade.
- `skills/create-family-tree/` e `skills/add-family-members/`: entrevista, investigação e manutenção dos dados e sites.
- `references/`: investigação brasileira e processamento documental, com limites de aplicação territorial.
- `trees/<id>/`: genealogia existente, dados estruturados, catálogo documental e site com árvore e perfis individuais. Conteúdo familiar privado não deve ser reproduzido neste contexto compartilhado.
- O README do site registra comandos reais e limitações de validação. Contagens de pessoas e versões instaladas são estado operacional, não compromissos permanentes do produto.

## Product Principles

1. Pesquisar do conhecido para o desconhecido, geração por geração.
2. Vincular evidências a cada afirmação e preservar conflitos em vez de fabricar certezas.
3. Manter documentos e identidades reutilizáveis entre pessoas, relações e ramos.
4. Oferecer navegação visual acompanhada de perfis e explicações textuais verificáveis.
5. Preservar a privacidade e o controle do usuário sobre a publicação.

## Decisões em aberto

Hospedagem, publicação e eventuais papéis de colaboração não foram definidos. A expansão para genealogias de outros países exigirá procedimentos próprios. Não há requisito de plataforma nativa confirmado.
