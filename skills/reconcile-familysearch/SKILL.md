---
name: reconcile-familysearch
description: Comparar uma genealogia local com o FamilySearch, identificar correspondências, investigar divergências e registrar correções locais ou externas autorizadas. Use em auditorias de compatibilidade e após mudanças genealógicas; não pressupõe autorização para editar a plataforma.
---

# Conciliar com o FamilySearch

## Preparar e delimitar
Leia [o protocolo de conciliação](../../references/conciliacao-familysearch.md) e [os comandos e estados](../../references/ferramentas-genealogia.md). Localize a árvore, leia `data/conciliacao.json` e valide-a pelo comando `validar`. Se ainda não existir, execute `iniciar` primeiro em simulação e depois com `--gravar`, preservando os arquivos anteriores no histórico automático. Capturas de consultas anteriores permanecem históricas.

Defina o escopo por pessoas, campos e relações afetados. Leia dados, fontes, entrevista e pesquisas pertinentes. Não reabra uma identificação que o usuário já confirmou: confira sua fonte e mantenha separados identidade, evidência e sincronização. Confirmação de identidade não comprova automaticamente datas ou autoriza edição externa.

## Consultar e investigar
Use o navegador autenticado disponível, sem coletar credenciais ou sessões. Se o login expirar, solicite ao usuário que entre no navegador e avance apenas no trabalho local independente. Nunca descreva uma captura antiga como consulta atual.

Prepare a navegação pelo [coletor de portais](../../references/automacao-documental.md#coletar-páginas-autenticadas), usando `coleta:preparar` e o `page` da ferramenta de navegador. Execute em lotes pequenos; catalogue o JSON resultante com `documentos coleta`. O procedimento aguarda dados, expande a visualização familiar quando necessário e restaura essa opção. Paginação, períodos, erros e limites acompanham a captura. Não trate `incompleta` ou `sessao_expirada` como compatibilidade ou ausência de registros.

Aguarde nome, dados vitais e seção de família efetivamente carregados. Campos vazios durante carregamento não são ausência de registros. Confira pais pelo trecho de pais, distinguindo-os de irmãos e filhos. Registre paginação, perfis, campos e anexos realmente examinados; preserve texto e links como fonte privada datada e catalogada. Não conclua compatibilidade global por amostragem.

Compare nomes e variantes, datas e precisão, lugares e jurisdições, estado vital, pais, uniões e filhos. Distinga homonímia, informação ausente e conflito efetivo. Confira imagens originais quando necessário, seguindo [o protocolo documental](../../references/leitura-documental.md); índice e árvore não substituem imagem. Uma fonte pode ter erro sem que os campos preferidos do perfil estejam errados.

## Atualizar o estado atual
Siga [o modelo de investigação](../../references/modelo-investigacao.md): capturas alimentam observações históricas, não conclusões automáticas. Preserve cada versão observada e acrescente decisões sem reescrever extrações ou decisões anteriores. Nomes importados podem continuar como menções sem identidade. Use o dossiê para confrontar campos conflitantes e fontes dependentes, e a fila explicável para priorizar ascendentes. Se o portal não estiver disponível, registre a espera no planejamento e retome o mesmo portal; mantenha explícito que a conciliação ainda não foi verificada. Guarde novos planos e relatórios datados em `research/`.

`data/conciliacao.json` é a fonte única de correspondências e divergências atuais. Atualize a decisão e o próximo passo quando nova evidência superar uma dúvida; não acrescente somente uma nota histórica deixando a pendência antiga ativa. Preserve IDs e citações. Mantenha inconclusões abertas, sem escolher um valor apenas para igualar árvores.

Prepare um plano com `planejar` ou com o formato documentado para múltiplos registros. Execute `aplicar` sem `--gravar` para validar; depois aplique o mesmo plano com `--gravar`. O comando confere o estado anterior e registra snapshots. Não escreva scripts descartáveis para sobrescrever JSON. Nunca edite à mão `data/divergencias.json` ou os relatórios atuais: são projeções geradas.

## Correções externas e conclusão
Respeite o alcance da instrução do usuário. Consulta e correção local não autorizam editar perfis externos. Quando a edição específica já estiver autorizada, prepare os valores, fonte e justificativa, confira o perfil e execute sem pedir novamente a mesma autorização. Não invente data, lugar ou identificador. Não faça fusões para resolver homônimos.

Após salvar externamente, recarregue e confira a persistência. Catalogue a verificação; só então marque a sincronização como conciliada. Falha ou resposta ambígua exige reconsulta antes de repetir a alteração. O comando `desfazer` restaura somente arquivos locais, nunca desfaz mudanças no FamilySearch.

Execute `validar`, testes pertinentes e build se os dados do site mudaram. Entregue cobertura, diferenças conciliadas, diferenças abertas, evidências e caminho de `data/conciliacao-atual.md`. Indique quando não houve nova consulta online.

## Proteção e verificação do harness

Siga o [protocolo de backup, avaliações e comparação](../../references/protecao-avaliacao-comparacao.md). Antes de mudanças extensas em uma árvore existente, crie e teste seu backup. Compare novas capturas com as anteriores quando disponíveis, respeitando seus escopos; revise alertas antes de alterar o estado canônico. Ao modificar esta skill, use os casos sintéticos para avaliar respostas independentes e registre as limitações da avaliação.

## Investigações e revisão documental

Aplique o [fluxo de investigação](../../references/fluxo-investigacao.md): inicialize e mantenha tarefas e revisões por afirmação pelos comandos documentados. Consulte buscas anteriores antes de repetir uma pesquisa; registre acervo, período, cobertura, resultado e próximo passo. Na conciliação, compare campos reconhecidos e revise limitações de extração. Vincule cada conclusão documental ao trecho, página e recorte pertinentes; inicialização, OCR e recortes existentes não autorizam marcar conferência visual como realizada.

Para diagnóstico, revisão com perguntas sequenciais, alertas cronológicos e PDFs retomáveis, siga os [comandos de operação](../../references/operacao-harness.md). Trate alertas como pistas e preserve revisões pendentes até conferir as imagens; use checkpoints em lotes extensos.
