---
name: add-family-members
description: Pesquisar e adicionar pessoas e parentescos a uma árvore genealógica brasileira existente neste repositório, com fontes, controle de duplicatas e atualização do site compartilhado Astro com Three.js.
---

# Adicionar membros

## Escopo atual
Aplique esta skill a genealogias brasileiras, incluindo origens e migrações internacionais ligadas às famílias pesquisadas. Use fontes estrangeiras para investigar essas conexões. O suporte geral a genealogias de outros países é uma expansão futura e deverá receber referências e procedimentos específicos.

## Localizar o contexto
Identifique a pasta da árvore e a pessoa de conexão por ID. Leia entrevista, dados, fontes e pesquisa existentes. Se houver árvores ou homônimos indistinguíveis, esclareça o alvo antes de alterar vínculos. Preserve esquema e IDs existentes.

## Investigar e confrontar
Ao adicionar uma pessoa ou receber um documento, sobrenome, profissão, endereço ou localidade novos, use [Investigar uma pessoa](../investigate-person/SKILL.md) para pesquisar os nomes afetados, inclusive possíveis nomes de solteira. Retome apenas o que a nova pista ajuda a esclarecer.

Consulte primeiro a fila de `pesquisa fila` e prepare o contexto por pergunta, pessoa, ramo, lugar ou período, conforme [o modelo de investigação](../../references/modelo-investigacao.md). Registre nomes documentais ainda não identificados em `mencoes`, com trechos e candidatos acompanhados de argumentos favoráveis e contrários; não crie uma pessoa apenas para guardar uma ocorrência. Preserve observações de capturas e suas decisões cumulativas. Registre testemunhas, padrinhos e vizinhos como participantes de eventos, sem converter associação em parentesco, e mantenha lugares homônimos separados até resolução fundamentada. Verifique dependências entre reproduções antes de contar confirmações. Delimite documento alvo e critérios de encerramento nas tarefas; acesso indisponível significa aguardar o mesmo destino. Novos planos e relatórios operacionais ficam em `research/`, não misturados aos dados vigentes.

Confira novos arquivos em `trees/<identificador>/inbox/`, a pasta de entrada do usuário. Catalogue e reorganize-os conforme [o protocolo documental](../../references/leitura-documental.md). Antes de criar uma fonte, confira se o documento já está catalogado. Reutilize seu ID para todos os membros, relações e afirmações pertinentes, indicando a página ou trecho de cada citação; não duplique o arquivo por pessoa.

Use os [comandos documentais](../../references/automacao-documental.md): `documentos importar` simula a identificação técnica e deduplicação; `--gravar` reorganiza os formatos reconhecidos com histórico. `documentos pdf` processa páginas selecionadas, mantendo OCR e renderizações como não revisados. Arquivos desconhecidos continuam na entrada. Não use nomes extraídos automaticamente como identidade comprovada.

Leia [Investigação genealógica brasileira](../../references/genealogia-brasileira.md), guia **exclusivamente sobre genealogias brasileiras**. Aplique suas recomendações locais apenas ao Brasil; busque orientação específica ao avançar para outro país.

Escolha fontes pelo país, região e época de cada evento, seguindo o plano territorial em `pesquisa.md`. Use Google e FamilySearch para localizar coleções; para eventos brasileiros, considere Registro Civil e Hemeroteca, além dos demais acervos pertinentes. Ao surgir outro país, verifique seus arquivos e coleções locais em fontes oficiais atuais, sem transferir automaticamente regras brasileiras. Registre consultas, URLs, acervos, identificadores, datas de acesso e resultados negativos úteis. Para PDFs e imagens, siga [o protocolo documental](../../references/leitura-documental.md).

Ao encontrar uma migração, registre origem, destino, etapas conhecidas, intervalo de datas e evidências por pessoa. Pesquise os dois lados do deslocamento e atualize o plano territorial. Se faltar a origem, busque pistas nos documentos conhecidos do destino. Mantenha rotas alegadas como hipóteses até haver evidência; complemente a entrevista apenas com perguntas ainda necessárias.

Formule a pergunta e pesquise do conhecido para o desconhecido. Identifique a jurisdição histórica e a custódia do acervo; no Brasil, não use 1874 como corte automático para descartar registros civis. No FamilySearch, combine registros indexados, Catálogo/imagens e texto integral conforme a cobertura. Consulte a imagem original e as notas marginais; registre DGS/filme, imagem, livro, folha/termo e ARK quando disponíveis.

Se a linha direta bloquear, investigue irmãos, cônjuges, padrinhos, testemunhas e vizinhos, distinguindo associação social de parentesco. Amplie para inventários, testamentos, habilitações matrimoniais, alforrias, imigração, jornais e estudos locais conforme a pergunta. Não trate buscas negativas como prova de inexistência; registre coleção, período e imagens realmente examinados. Não envie solicitações a instituições, compre certidões ou altere árvores externas sem instrução do usuário.

Compare nomes e variantes, datas, localidades, cônjuges, pais e testemunhas. Árvores de terceiros são pistas. Procure duplicatas antes de criar IDs; não una homônimos apenas pelo nome. Separe evidência de identidade da evidência do parentesco. Preserve conflitos e leituras incertas.

Avalie informante, distância temporal e dependência entre fontes: duas cópias da mesma informação não são confirmações independentes. Coincidências em dois campos não bastam como regra automática. Obras publicadas e sugestões de DNA orientam hipóteses; não substituem a análise da conexão específica. Registre termos sociais e classificações históricas como linguagem da fonte, sem inferir etnia ou paternidade a partir deles.

## Atualizar dados e interface
Use os [comandos de genealogia](../../references/ferramentas-genealogia.md) para preparar planos, simular, validar e gravar mudanças locais com histórico. Inclua novas fontes e revisões relacionadas no mesmo plano. Correspondências e divergências atuais ficam em `data/conciliacao.json`; nunca sobrescreva os JSON por scripts temporários nem edite as projeções geradas.

Adicione ou complemente pessoas, eventos e fontes com IDs estáveis. Cada relação deve identificar envolvidos, tipo, fontes e estado da conclusão. Uma conexão plausível permanece `hipotese`; informação fornecida pelo usuário permanece identificada como `relato`. Não promova esses dados a fatos documentados sem evidência suficiente.

Anexe evidências a cada afirmação nova ou revisada. Preserve variantes de nome, precisão das datas e localidades históricas. Ao ler identidades, passaportes, fichas de imigração, alistamentos ou certidões que descrevam a pessoa, registre os traços em `caracteristicas_fisicas` (`cor_cabelo`, `tipo_cabelo`, `cor_olhos`, `cor_pele`, `pelos_faciais`, `estatura`, `sinais_particulares`), com o termo do documento, estado e fonte; a carta ilustrada usa esses traços. Quando a ficha reunir fatos suficientes, proponha `resumo_vida` (uma ou duas frases neutras, só com fatos registrados, no estado do fato mais fraco) e `conquistas` (cada uma com fonte e estado próprios, como nomeações, diplomas, cargos, terras adquiridas ou fundações), e grave-os apenas com a confirmação do usuário. Relato de família entra como `relato`; elogio sem fato não entra. Diferencie datas do evento, cerimônia e registro. Mantenha um ID por pessoa mesmo quando ela aparecer em vários ramos por implexo; não crie uma duplicata para acomodar a visualização.

Quando um documento ou relato novo puder confirmar hipóteses, prepare propostas em `research/proposals/` com `npm run propostas` ([formato](../../references/ferramentas-genealogia.md#propostas-para-o-usuário-aprovar)) e indique a página **Aprovar hipóteses**. Faça uma proposta por decisão: cada vínculo, o nascimento, o óbito e cada traço em conflito. Mostre evidências com trecho, argumentos a favor e contra e, quando houver escolha, uma pergunta. Inclua na mesma proposta as tarefas e divergências que a decisão encerra. Não grave essas mudanças por plano antes da aprovação. Proposta recusada não volta a ser oferecida sem evidência nova. Pessoas novas e possivelmente vivas não entram por proposta; continuam como pista para a validação na conversa.

Preserve filiações biológicas, adotivas e outras como tipos distintos quando conhecidos. Registre uniões e filiações separadamente. Justifique revisões de conclusões anteriores em `pesquisa.md`.

Atualize a aplicação compartilhada `site/` na raiz pela mesma fonte de dados e mantenha obrigatoriamente **Three.js** na visualização. Mostre fontes e hipóteses de forma reconhecível e proteja dados de pessoas vivas. Preserve a apresentação textual acessível da árvore. Regenere os perfis individuais por ID e atualize as visões Landscape e Fan Chart a partir dos mesmos dados, inclusive para pessoas ainda desconectadas. Preserve URLs existentes, papéis parentais com fontes, natureza das filiações e posições repetidas por implexo. Não crie aplicações dentro das árvores. Preserve o identificador da árvore nas URLs de perfis, documentos, recortes e tarefas, sem confundir IDs iguais de genealogias diferentes. Execute `npm run site:test` e `npm run site:build` na raiz.

Mostre local e data de nascimento abaixo do nome nas duas visões, com confiança e precisão preservadas. Exiba bandeira apenas para país identificado explicitamente, sem inferir nacionalidade. Ofereça links aos documentos locais e URLs de acervos catalogados nas fontes e perfis; reutilize o ID de fonte, confira a existência dos arquivos e não copie originais privados para `public/` ou o build estático.

Em todas as árvores, aplique [os requisitos comuns da interface](../../references/interface-genealogias.md). Ao documentar parentescos com PDFs ou imagens, prepare recortes reais, revisados e compartilháveis por fonte e relação em `data/recortes.json`, conforme [o protocolo de recortes](../../references/leitura-documental.md#recortes-de-evidências-nos-perfis). Exiba-os nos perfis com página, vínculo, confiança e link ao original; registre capturas pendentes sem inventá-las.

## Verificar e entregar
A cada atualização genealógica, aplique [conciliar com o FamilySearch](../reconcile-familysearch/SKILL.md) às pessoas e relações afetadas. Reavalie as pendências relacionadas à nova evidência e registre o motivo de cada divergência resolvida ou ainda aberta na fonte estruturada atual.

Valide IDs únicos, referências, duplicatas e ciclos de ascendência. Examine datas incompatíveis sem inventar correções. Execute o build quando houver mudanças que afetem o site e confira no navegador se membros, vínculos e fontes aparecem corretamente.

Relate pessoas e relações adicionadas, evidências principais, dúvidas e verificações executadas. Se a pesquisa não sustentar a conexão, registre o resultado e os próximos passos em vez de criar um parentesco como fato. Não publique sem autorização.

## Proteção e verificação do harness

Siga o [protocolo de backup, avaliações e comparação](../../references/protecao-avaliacao-comparacao.md). Antes de mudanças extensas em uma árvore existente, crie e teste seu backup. Compare novas capturas com as anteriores quando disponíveis, respeitando seus escopos; revise alertas antes de alterar o estado canônico. Ao modificar esta skill, use os casos sintéticos para avaliar respostas independentes e registre as limitações da avaliação.

## Investigações e revisão documental

Aplique o [fluxo de investigação](../../references/fluxo-investigacao.md): inicialize e mantenha tarefas e revisões por afirmação pelos comandos documentados. Consulte buscas anteriores antes de repetir uma pesquisa; registre acervo, período, cobertura, resultado e próximo passo. Na conciliação, compare campos reconhecidos e revise limitações de extração. Vincule cada conclusão documental ao trecho, página e recorte pertinentes; inicialização, OCR e recortes existentes não autorizam marcar conferência visual como realizada.

Para diagnóstico, revisão com perguntas sequenciais, alertas cronológicos e PDFs retomáveis, siga os [comandos de operação](../../references/operacao-harness.md). Trate alertas como pistas e preserve revisões pendentes até conferir as imagens; use checkpoints em lotes extensos.
