---
name: create-family-tree
description: Criar uma nova árvore genealógica brasileira neste repositório sempre a partir de uma entrevista inicial, combinada aos documentos depositados em inbox/ quando houver, com dados documentados e integração ao site compartilhado Astro com Three.js. Para ampliar uma árvore existente, use add-family-members.
---

# Criar árvore genealógica

## Escopo atual
Aplique esta skill a genealogias brasileiras, incluindo origens e migrações internacionais ligadas às famílias pesquisadas. Use fontes estrangeiras para investigar essas conexões. O suporte geral a genealogias de outros países é uma expansão futura e deverá receber referências e procedimentos específicos.

## Entrevista inicial: sempre o primeiro passo
Toda genealogia nova começa por uma **entrevista inicial**, mesmo quando o usuário já depositou documentos. Os documentos respondem a perguntas; a entrevista define quais perguntas são essas, quem é a família e o que o usuário espera, e registra relatos que nenhum papel contém. Não substitua a entrevista pela leitura dos arquivos nem a adie para o fim.

Antes da primeira pergunta, execute `npm run entrada -- inventario` (somente leitura) para saber se há arquivos em `inbox/` na raiz. Com documentos, a entrevista inicial é curta e serve para orientar a leitura; sem documentos, ela é o caminho principal. Nos dois casos, siga as regras de [Definir a raiz](#definir-a-raiz): uma pergunta por mensagem, sem questionários, aceitando "não sei".

Cubra, no mínimo, nesta ordem flexível e sem repetir o que já foi dito:

1. **Quem está falando** e sua relação com a pessoa raiz (o informante de cada relato).
2. **A pessoa raiz** e o objetivo: o que o usuário quer descobrir ou montar, e o alcance (linha direta, colaterais, ascendência, descendência).
3. **O que o usuário já sabe** de pais e avós: nomes, variantes, datas e lugares aproximados.
4. **Origens e migrações** contadas na família, com quem contou e se há versões diferentes (veja [Levantar origens e migrações](#levantar-origens-e-migrações)).
5. **Documentos:** o que há em `inbox/` (cite o inventário) e o que ainda está com outros parentes ou em outros lugares.
6. **Contas nos portais:** se o usuário tem conta no FamilySearch (obrigatória para iniciar a pesquisa) e no Registro Civil (recomendada), e se já mantém perfis da família no FamilySearch. Se faltar a conta do FamilySearch, oriente a criação gratuita antes das buscas; a entrevista e a leitura dos documentos locais podem continuar. O login é sempre feito pelo usuário no navegador.
7. **Testes de DNA.** Pergunte “Você ou alguém da família já fez um teste de DNA para genealogia?”. Se sim, pergunte quantas pessoas fizeram, depois quantos testes há por pessoa. Para cada teste, identifique titular, laboratório, ramo ou dúvida a investigar e se já existe kit no GEDmatch. Faça uma pergunta por mensagem. Registre o relato em `entrevista.md`. Se a resposta for negativa ou desconhecida, prossiga. Com testes, siga o [fluxo privado de DNA](../../references/dna.md) após identificar os titulares na árvore. A entrevista pode terminar antes de acessar os portais.

**Fechamento da entrevista inicial.** Depois das perguntas iniciais de ambos os caminhos, ofereça o artefato em uma mensagem própria, caso o usuário ainda não tenha manifestado sua preferência:

> Você gostaria de gerar uma árvore interativa para compartilhar com seus familiares? É uma versão resumida, com o diagrama, os perfis e referências às fontes do recorte. Os documentos originais, os recortes de evidências, as tarefas e os relatórios ficam no site local.

Se houver interesse, registre a preferência e use [Gerar artefato genealógico](../generate-family-artifact/SKILL.md) quando a árvore estiver criada e os dados a incluir estiverem aprovados. Se a pessoa recusar ou preferir deixar para depois, prossiga com a genealogia.

Registre as respostas em `entrevista.md` como relatos, com informante e data, assim que a genealogia for criada; até lá, mantenha-as na conversa. Em seguida:

- **Com documentos em `inbox/`:** siga [Começar pelos documentos](#começar-pelos-documentos).
- **Sem documentos:** aprofunde a entrevista por [Definir a raiz](#definir-a-raiz) e as seções seguintes, e oriente o usuário a depositar os arquivos em `trees/<identificador>/inbox/` quando os tiver.

## Começar pelos documentos
O usuário deposita os arquivos e confirma as decisões; o trabalho de leitura, organização e proposta é seu. Esta etapa vem depois da [entrevista inicial](#entrevista-inicial-sempre-o-primeiro-passo) e usa suas respostas para escolher o que ler primeiro e para confrontar relatos com documentos. Nenhuma etapa dispensa as regras de evidência: documentos sustentam afirmações, mas parentescos só entram nos registros depois da validação do usuário.

1. **Relatar o inventário.** Com o resultado de `npm run entrada -- inventario`, informe em linguagem simples quantos arquivos há por tipo, quais PDFs e imagens precisam de OCR, áudios a transcrever, duplicados e formatos não reconhecidos.
2. **Ler para orientar.** Abra primeiro os documentos ligados às pessoas e perguntas da entrevista (certidões, GEDCOM, documentos de identidade, anotações) e identifique pessoas recorrentes, datas, lugares e possíveis vínculos. Isto é pré-análise, sem gravar nada. Nomes de arquivos e sobrenomes são pistas, não identidades.
3. **Confirmar a raiz.** Confronte a pessoa raiz indicada na entrevista com os documentos e mostre a evidência que a identifica (por exemplo, "titular da certidão de 1995, filho de..."). Se houver divergência de nome, data ou filiação, pergunte antes de seguir. Proponha o identificador da árvore e o título junto com essa confirmação.
4. **Criar a genealogia.** Crie `trees/<identificador>/` com `npm run criar` (veja [Organizar dados e fontes](#organizar-dados-e-fontes)), com a raiz confirmada, e registre em `entrevista.md` os relatos da entrevista inicial.
5. **Transferir a entrada.** Simule `npm run entrada -- transferir --arvore trees/<identificador>`; com a simulação conferida, repita com `--gravar`. Os bytes são conferidos por SHA-256 e um recibo fica em `research/reports/`. Arquivos com caminho já existente permanecem na raiz e devem ser relatados.
6. **Catalogar e processar.** Siga os [comandos documentais](../../references/automacao-documental.md): `documentos importar` (simule e grave), `documentos lote` ou `documentos pdf` para OCR de PDFs e de fotos ou digitalizações em imagem (PNG, JPEG, TIFF), `documentos audio` para gravações e `documentos coleta` para capturas de portais. Antes de transcrever, confira `npm run setup:audio -- --check`; se não estiver pronto, execute `npm run setup:audio`, que instala o motor local e baixa o modelo (cerca de 150 MB; nenhum áudio sai do computador). Transcrições automáticas erram nomes e lugares: confronte-as com os documentos e com o usuário antes de citar. Um GEDCOM é catalogado como fonte e lido como árvore de terceiros: indica pistas, não comprova vínculos. Formatos pendentes de identificação ficam em `inbox/` e entram no relatório final.
7. **Extrair evidências.** Para cada documento, leia o texto e confira a imagem nos trechos decisivos, conforme [o protocolo documental](../../references/leitura-documental.md). Registre menções, eventos e observações pela [camada de investigação](../../references/modelo-investigacao.md), com fonte, página e trecho. Separe titular, pais, avós, cônjuges, padrinhos, testemunhas e declarantes; associação não é parentesco.
8. **Propor a árvore.** Monte uma proposta por geração, a partir da raiz: para cada pessoa e vínculo, mostre documento, página, trecho, grau de confiança, conflitos com os relatos da entrevista e argumentos contrários. Agrupe as identificações duvidosas (homônimos, grafias diferentes, idades incompatíveis) como perguntas separadas. Apresente a proposta em blocos curtos e espere a validação; a aprovação de uma leitura não comprova a identidade.
9. **Gravar o aprovado.** Registre somente o que o usuário validou, por planos com histórico, com citações por afirmação. O que ficou em dúvida vira hipótese ou tarefa em `data/tarefas.json`, sem promover nomes a parentescos.
10. **Completar a entrevista.** Pergunte o que os documentos não responderam e que importa para o objetivo, uma pergunta por mensagem, e registre em `entrevista.md` como relatos.
11. **Entregar.** Conclua com [Verificar e entregar](#verificar-e-entregar): validação, conciliação com o FamilySearch quando houver perfis, site local e um resumo do que foi documentado, do que é hipótese, dos documentos não lidos e dos próximos passos.

Se a caixa de entrada da raiz receber novos arquivos depois de a genealogia existir, oriente o usuário a usar `trees/<identificador>/inbox/`; se ele já os colocou na raiz, transfira-os pela etapa 5 para a genealogia correspondente, confirmando qual é quando houver mais de uma.

## Definir a raiz
Conduza a entrevista com **uma pergunta por mensagem**, aguardando a resposta do usuário antes de fazer a próxima. Não apresente questionários completos nem agrupe perguntas independentes na mesma mensagem. Comece perguntando quem será a pessoa raiz; depois escolha a próxima pergunta conforme a resposta e as lacunas restantes. Se o usuário adiantar várias informações, registre todas e não volte a perguntar o que já foi respondido. Os tópicos e exemplos abaixo são um roteiro interno, não uma lista para enviar ao usuário. Aceite “não sei” e avance quando a informação não for indispensável.

Entreviste o usuário sobre nome completo e variantes, datas e locais conhecidos, pais, cônjuges, documentos disponíveis e objetivo. Registre incertezas e confirme a pessoa raiz antes da investigação. Aproveite informações já fornecidas sem repetir perguntas respondidas.

Pergunte também por apelidos, nomes de nascimento e casamento, profissões, migrações, endereços e documentos domésticos quando ajudarem a identificar pessoas. Registre entrevistado, data e procedência de cada relato. Defina uma pergunta inicial verificável e o alcance pretendido: linha direta, colaterais, ascendência ou descendência. Não restrinja a pesquisa ao sobrenome paterno.

## Levantar origens e migrações
Explore os tópicos abaixo em perguntas separadas, uma por mensagem. Quando um exemplo contiver mais de uma pergunta ou solicitar detalhes independentes, divida-o em etapas conforme necessário:

- “De quais países e regiões você acredita que sua família tenha vindo? Isso se refere a quais pessoas ou ramos?”
- “Quais migrações você conhece na família e quando ocorreram, mesmo que aproximadamente?”
- “De onde partiram, por quais lugares passaram e onde se estabeleceram? Foram mudanças dentro do país ou entre países?”
- “Quem migrou junto? Você conhece cidades, paróquias, portos, navios ou documentos ligados a essas viagens?”
- “Essa informação vem de uma lembrança, de outro familiar ou de algum documento? Há versões diferentes?”

Aceite respostas desconhecidas ou aproximadas e adapte as perguntas ao que já foi informado. Registre em `entrevista.md` o ramo/pessoa, origem alegada, destino, etapas, intervalo de datas, informante e evidência disponível. Trate crenças sobre origem como relatos ou hipóteses, sem inferir nacionalidade pelo sobrenome. Não atribua a mesma origem a toda a árvore nem preencha trajetos desconhecidos.

## Escolher fontes por território e época
Antes das buscas, organize em `pesquisa.md` um plano por ramo e evento: país/região, localidade histórica, período, pergunta, tipo de registro e instituição ou coleção candidata. Uma árvore pode exigir fontes de vários países; o local de residência da raiz não determina os acervos de todos os ancestrais.

Para eventos no Brasil, considere registros civis, paroquiais e a Hemeroteca Digital Brasileira conforme a época e a pergunta. Leia [Investigação genealógica brasileira](../../references/genealogia-brasileira.md), guia **exclusivamente sobre genealogias brasileiras**. Ao pesquisar outro país, identifique seus arquivos oficiais e locais, sistemas civis e religiosos e coleções pertinentes; verifique cobertura territorial, datas, custódia e acesso em fontes oficiais atuais. Google e FamilySearch ajudam a localizar acervos, mas não substituem essa verificação.

Para migrações, procure evidências tanto na origem quanto no destino e, quando documentadas, nas etapas intermediárias. Considere listas de passageiros, passaportes, registros consulares, naturalizações e registros locais conforme a disponibilidade. Se a origem for incerta, comece pelos documentos conhecidos no destino para localizar uma pista, sem escolher uma coleção estrangeira apenas por tradição familiar. Atualize o plano quando surgirem novas localidades ou datas.

## Organizar dados e fontes
Crie a genealogia com o comando próprio, nunca montando as pastas e os JSON à mão. Simule e, conferido o resultado, grave:

```sh
npm run criar -- --arvore trees/<identificador> --titulo 'Família …' --raiz 'Nome da pessoa raiz' --informante 'Quem respondeu'
npm run criar -- --arvore trees/<identificador> --titulo 'Família …' --raiz 'Nome da pessoa raiz' --informante 'Quem respondeu' --gravar
```

O identificador usa minúsculas, números e hífens. O comando recusa um caminho já existente (inspecione-o e confirme se corresponde à genealogia em andamento, preservando os arquivos) e cria, com permissões restritas ao usuário e uma primeira revisão no histórico: a pessoa raiz `p001` como relato da entrevista, a fonte `f001` apontando para `entrevista.md` (sem hash, porque a entrevista continua sendo complementada), a conciliação inicial, `data/arvore.json` com `publicacao_autorizada: false` e o `formato_dados` atual, e modelos de `entrevista.md` e `pesquisa.md`. Em seguida, preencha `entrevista.md` com os relatos colhidos e acrescente pais, avós e demais pessoas por planos com histórico (veja [adicionar membros](../add-family-members/SKILL.md)). Use `--escopo` para registrar o alcance da pesquisa.

A genealogia criada tem esta estrutura:

- `entrevista.md`: raiz, relatos, escopo e perguntas pendentes.
- `data/pessoas.json`: IDs estáveis, nomes, eventos e referências.
- `data/relacoes.json`: envolvidos, tipos de vínculo, evidências e estado da conclusão.
- `data/fontes.json`: IDs, procedência, localização e trechos relevantes. Toda fonte tem `caminho` (arquivo local) ou `url` (registro online); um documento citado mas ainda não obtido vira tarefa em `data/tarefas.json`, não fonte.
- `data/conciliacao.json`: correspondências externas e divergências atuais, inicializadas pelo `criar`. Revisões posteriores usam planos validados pelos [comandos de genealogia](../../references/ferramentas-genealogia.md).
- `inbox/`: caixa de entrada dos arquivos fornecidos pelo usuário; crie-a desde a criação da genealogia, mesmo vazia.
- `sources/`: documentos originais e transcrições separados.
- `research/{plans,config,captures,reports}/`: artefatos operacionais privados, separados dos registros vigentes.
- `pesquisa.md`: buscas, conflitos, hipóteses e próximos passos.
- `data/arvore.json`: metadados obrigatórios, com `id` igual ao identificador da pasta, `titulo`, `raiz` existente, `publicacao_autorizada: false` e `formato_dados` com a versão atual (veja [formato dos dados](../../references/ferramentas-genealogia.md#formato-dos-dados-e-migrações)). Para um modelo concreto de todos os arquivos, consulte a genealogia fictícia em `examples/familia-exemplo/`; nunca copie seus dados para uma árvore real. Não crie `site/` dentro da genealogia.

Defina um formato coerente antes de gerar a interface. Use estados explícitos como `documentado`, `hipotese` e `relato`; diferencie informação desconhecida de informação negativa. Consulte [o protocolo documental](../../references/leitura-documental.md) para PDFs e imagens. Para pesquisar e incorporar familiares, siga [adicionar membros](../add-family-members/SKILL.md).

Vincule fontes a cada afirmação, não apenas à pessoa. Preserve grafias e datas literais, variantes, intervalos estimados, localidade histórica e correspondência atual fundamentada. Separe nascimento de batismo, morte de sepultamento e data do fato de data do registro. Organize uma cronologia e um diário com cobertura das buscas, resultados negativos e próximas ações.

Represente ancestrais compartilhados com um único ID conectado a vários caminhos; implexo não é ciclo de ascendência. Preserve cópias locais e considere portabilidade GEDCOM quando necessária, sem tratá-la como substituta dos documentos e mídias.

Instrua o usuário a depositar arquivos em `inbox/`, pelo explorador de arquivos ou pela página **Enviar documentos** do site local (`/trees/<identificador>/inbox/`; antes da primeira genealogia, `/inbox/`). Processe essa entrada conforme [o protocolo documental](../../references/leitura-documental.md), reorganizando documentos em `sources/` e mantendo um registro compartilhável por ID em `data/fontes.json`. Vários membros podem citar o mesmo documento, com localizadores distintos, sem cópias por pessoa. Se a pasta vazia precisar constar no Git, use `inbox/.gitkeep`.

## Integrar ao site compartilhado
Reutilize a aplicação `site/` na raiz. Ela descobre as pastas com `data/arvore.json`; criar uma genealogia não exige duplicar componentes, dependências ou reinstalar Astro. Preserve acervos separados e use o identificador da árvore em todas as rotas e chamadas de documentos, inclusive quando IDs de pessoas ou fontes coincidirem entre árvores.

Use obrigatoriamente **Astro com Three.js** para visualizar a árvore. Ao criar ou atualizar a aplicação compartilhada, consulte a versão estável atual no registro npm (`npm view astro dist-tags.latest`) e a documentação oficial; instale com `npm install --save-exact astro@latest`, confira `npm ls astro` e registre a versão resolvida no `package.json` e no lockfile. Não fixe uma versão histórica como padrão. Se a rede impedir a instalação, registre a versão consultada, a efetivamente instalada e a pendência; não simule um lockfile nem afirme atualização concluída. Inicialize Three.js no navegador, evitando acesso a `window` durante renderização no servidor. Libere recursos gráficos e eventos ao desmontar a visualização.

Gere a árvore a partir dos dados estruturados, sem duplicá-los manualmente em componentes. Represente múltiplas uniões e tipos de filiação; identifique hipóteses e permita consultar fontes. Inclua apresentação textual navegável dos mesmos dados para acesso sem WebGL. Não copie documentos privados para `public/`.

Implemente duas visões usando como referência [as visões do FamilySearch](https://www.familysearch.org/en/blog/family-tree-views): **Landscape**, horizontal, com ascendentes à direita e descendentes à esquerda, agrupando uniões; e **Fan Chart**, semicircular, com ramo paterno à esquerda e materno à direita. Inclua escolha da pessoa central, gerações, zoom, reenquadramento e resumo com link para perfil. Preserve identidade visual própria. Marque lacunas, ambiguidades e confiança das filiações; não deduza pai/mãe pelo nome, gênero presumido ou ordem do arquivo. Registre o papel parental e sua fonte, preservando a natureza registral, adotiva ou biológica quando conhecida. Implexo pode repetir a posição gráfica, mas nunca o ID.

Crie uma página por pessoa, inclusive membros desconectados, em `site/src/pages/trees/[tree]/people/[id].astro`, com `getStaticPaths()` alimentado pelos mesmos dados. Use URLs estáveis como `/trees/<identificador>/people/p001/`. Mostre informações específicas: nomes e variantes, eventos, pais, uniões, filhos, notas, divergências e fontes com localizadores por afirmação. Os parentes devem ligar aos respectivos perfis, e o perfil deve permitir abrir a árvore centrada nessa pessoa. Preserve precisões de datas e não apresente alternativas GEDCOM como fatos preferidos.

Defina e documente scripts reais para desenvolvimento, build e prévia no `package.json`.

Mostre local e data de nascimento abaixo do nome nas duas visões, com confiança e precisão preservadas. Exiba bandeira apenas para país identificado explicitamente, sem inferir nacionalidade. Ofereça links aos documentos locais e URLs de acervos catalogados nas fontes e perfis; reutilize o ID de fonte, confira a existência dos arquivos e não copie originais privados para `public/` ou o build estático.

Em todas as árvores, aplique [os requisitos comuns da interface](../../references/interface-genealogias.md). Ao documentar parentescos com PDFs ou imagens, prepare recortes reais, revisados e compartilháveis por fonte e relação em `data/recortes.json`, conforme [o protocolo de recortes](../../references/leitura-documental.md#recortes-de-evidências-nos-perfis). Exiba-os nos perfis com página, vínculo, confiança e link ao original; registre capturas pendentes sem inventá-las.

## Verificar e entregar
Com a entrevista concluída e a árvore criada, use [Investigar uma pessoa](../investigate-person/SKILL.md) para pesquisar a primeira pergunta dentro do escopo combinado. Aproveite as consultas já realizadas.

Estabeleça a correspondência inicial com os perfis do FamilySearch pela [skill de conciliação](../reconcile-familysearch/SKILL.md). Investigue diferenças, registre a cobertura e mantenha pendentes as identidades ou afirmações ainda não resolvidas. Gere relatórios atuais a partir de `data/conciliacao.json`; capturas e comparações anteriores são histórico.

Confira IDs únicos, referências existentes, ciclos de ascendência e coerência cronológica. Documente anomalias das fontes sem apagar evidências. Execute `npm run site:test` e `npm run site:build` na raiz, validando todas as árvores descobertas, e verifique no navegador a visualização Three.js, navegação e fontes; build sozinho não verifica WebGL. Entregue caminhos, comandos e pendências. Não publique sem autorização.

Na visualização, confira também uniões múltiplas e ancestrais compartilhados, quando presentes nos dados. Digitalização, indexação ou legibilidade não equivalem a confiança documental; mantenha essas informações separadas na interface.

## Proteção e verificação do harness

Siga o [protocolo de backup, avaliações e comparação](../../references/protecao-avaliacao-comparacao.md). Antes de mudanças extensas em uma árvore existente, crie e teste seu backup. Compare novas capturas com as anteriores quando disponíveis, respeitando seus escopos; revise alertas antes de alterar o estado canônico. Ao modificar esta skill, use os casos sintéticos para avaliar respostas independentes e registre as limitações da avaliação.

## Investigações e revisão documental

Prepare a [camada de investigação](../../references/modelo-investigacao.md) com `investigacao iniciar`, simulando antes de gravar; inicialize o planejamento das tarefas. Preserve menções sem identidade e os eventos/lugares já conhecidos sem elevar sua evidência. Use `research/` para artefatos operacionais e `.archive/` para dossiês derivados. Na pesquisa inicial, consulte contexto por pergunta e ramo e delimite documento alvo, cobertura e critérios de encerramento. Se o destino estiver indisponível, registre a espera e retome o mesmo destino quando houver acesso.

Aplique o [fluxo de investigação](../../references/fluxo-investigacao.md): inicialize e mantenha tarefas e revisões por afirmação pelos comandos documentados. Consulte buscas anteriores antes de repetir uma pesquisa; registre acervo, período, cobertura, resultado e próximo passo. Na conciliação, compare campos reconhecidos e revise limitações de extração. Vincule cada conclusão documental ao trecho, página e recorte pertinentes; inicialização, OCR e recortes existentes não autorizam marcar conferência visual como realizada.

Para diagnóstico, revisão com perguntas sequenciais, alertas cronológicos e PDFs retomáveis, siga os [comandos de operação](../../references/operacao-harness.md). Trate alertas como pistas e preserve revisões pendentes até conferir as imagens; use checkpoints em lotes extensos.
