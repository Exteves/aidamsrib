# Conciliação com o FamilySearch

Execute este protocolo pela [skill de conciliação](../skills/reconcile-familysearch/SKILL.md). Os [comandos e estados estruturados](ferramentas-genealogia.md) mantêm a conclusão atual separada dos registros históricos. O site e os relatórios atuais usam `data/conciliacao.json`; `data/divergencias.json` é uma projeção gerada, não uma segunda fonte editável.

## Correspondência e cobertura
Use o [coletor reutilizável](automacao-documental.md#coletar-páginas-autenticadas) para preparar navegação de perfis no navegador conectado. Catalogue o resultado como fonte, preservando seu estado de cobertura; a coleta não altera a conciliação automaticamente e não substitui a investigação.

Mantenha compatibilidade entre a árvore local e o FamilySearch como requisito contínuo de cada criação, inclusão, correção ou importação genealógica. Compare o trecho afetado e os vínculos necessários para identificar seus integrantes; amplie a investigação quando uma diferença atingir outros ramos.

Associe IDs locais aos IDs e URLs do FamilySearch somente após conferir o contexto familiar. Diferencie correspondência confirmada de candidata. Nome igual não basta: confronte pais, cônjuges, filhos, datas e localidades. Homônimos de gerações distintas permanecem pessoas separadas; um esclarecimento sobre sua existência não identifica automaticamente um perfil online.

Registre data, perfis e campos realmente consultados, fontes examinadas e limitações em `pesquisa.md` e no catálogo de fontes. Quando não houver acesso, registre a comparação como pendente; PDFs e exportações representam a data de sua produção, não o estado atual da plataforma. Não prometa monitoramento automático nem declare compatibilidade global por amostragem.

## Investigar divergências
Compare nomes e variantes, datas e precisão, locais e jurisdições, estado vital, filiações e sua natureza, uniões e fontes por afirmação. Diferencie dados ausentes, diferenças de completude ou grafia e conflitos efetivos.

Registre cada conflito em `data/conciliacao.json`, na coleção `divergencias`: pessoa/relação local, perfil online, campo, valores de cada lado, fontes, data da consulta, explicação investigada e próximo passo. Mantenha separados os estados de identidade, evidência, pesquisa e sincronização. Identidade incerta permanece pendência de identificação, antes de concluir que um parentesco está errado. Ao superar uma dúvida, atualize o registro atual com um plano validado; acrescentar apenas uma nota em um relatório antigo não encerra a pendência.

Confira documentos originais, imagens, transcrições e, quando disponível, histórico de alterações. Investigue causas como erro de leitura ou indexação, homonímia, duplicidade, fusão indevida, troca de geração, datas de evento e registro e diferenças entre filiação registral e biológica. Registre hipóteses como hipóteses. Solicite esclarecimento ao usuário quando necessário, sem substituir evidência por concordância entre árvores.

## Resolver e verificar
Não adote o FamilySearch nem os dados locais como automaticamente corretos. Preserve o valor melhor sustentado, variantes e evidências contrárias. Corrija a árvore local quando a investigação justificar, mantendo IDs e histórico da revisão; atualize perfis, visualizações e validações afetadas.

Uma divergência só está resolvida quando houver conclusão fundamentada e motivo registrado. Se a evidência não bastar, mantenha-a aberta; se o erro estiver online, registre a correção recomendada e mantenha a conciliação externa pendente. A exigência de compatibilidade não autoriza editar ou fundir perfis no FamilySearch: essas ações exigem instrução do usuário.

Ao entregar, informe o escopo comparado, diferenças resolvidas, diferenças justificadas e pendências. Nunca apague uma divergência para aparentar concordância.
