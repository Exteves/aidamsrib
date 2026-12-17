# Central de investigação

Abra **Investigação** na árvore local. O site consulta o harness sob demanda. O HTML estático não inclui o relatório da central. Use o servidor local de desenvolvimento ou de prévia. Não hospede o servidor local na internet. O livro e as saídas do comando podem identificar pessoas vivas.

- **Oportunidades** separa a fila da espera. Usa a ordenação de planejamento e acrescenta pontos por filiação incompleta, divergência em aberto, pista de DNA e acesso disponível. Buscas anteriores reduzem a pontuação. Revise cobertura, dependência entre fontes e custo antes de agir. A primeira página mostra até 100 itens por fila. Para decidir, use a [skill de oportunidades](../skills/research-opportunities/SKILL.md).
- **DNA** agrupa correspondências compartilhadas por teste, ordena por cM e sinaliza duplicatas declaradas. Um grupo conectado não prova ancestral comum nem triangulação. Use [origens biológicas](../skills/investigate-biological-origins/SKILL.md) para formular alternativas. A leitura de revisões antigas reconhece tabelas de três colunas com pista, consulta e total em cM em research/dna/match-review-AAAA-MM-DD.md apenas quando há um único teste. Prefira medidas estruturadas e confira a atribuição.
- **Correspondência** usa tarefas de DNA, tarefas bloqueadas que mencionam aguardar resposta e o histórico explícito por tarefa. Uma tarefa representa uma conversa. Para cartórios e arquivos, use uma tarefa distinta por solicitação. Um envio relatado não comprova entrega. Atualize também o [estado da tarefa](fluxo-investigacao.md) ao desbloqueá-la. Não envie nada sem autorização.
- **Cobertura** distingue relato, documentação, informação parcial, revisão e lacuna. Documentos conta registros vitais próprios atribuídos no [inventário](cobertura-documental.md). Foto exige uma fonte de tipo foto, fotografia ou retrato citada. Internet registra indícios de consulta online. A coluna FamilySearch distingue ID isolado de consulta datada. Sem registro de casamento ou óbito, não presuma que o evento ocorreu.
- **Documentos** sugere acervos e perguntas. Confirme a época, o país, a jurisdição e o rito. Um batismo só é alvo se fizer sentido para a família. Use o inventário para distinguir uma reprodução parcial de uma referência.
- **Lugares** aproxima ocorrências por grafia e década, mantendo identidade, papéis e fontes de cada evento. Confira homônimos. Registre nomes antigos em variantes e paróquias, comarcas ou municípios antes e depois da emancipação em jurisdições com períodos e fontes no [modelo de investigação](modelo-investigacao.md). Compare com a linha do tempo antes de propor uma migração.
- **Livro da família** também abre em Biografia no perfil. Imprima ou salve como PDF pelo navegador. Inclui todos os perfis, com a menor distância ascendente aceita até a raiz e demais pessoas ao final. Os estados das afirmações são preservados. Inclua contexto histórico só com fonte, autorize o uso de fotos e confira relatos com a [skill de história oral](../skills/oral-history/SKILL.md). Para compartilhar um recorte aprovado, use a [skill de artefatos](../skills/generate-family-artifact/SKILL.md).

## Operação privada pelo agente

Consulte com `npm run --silent research-center -- --arvore trees/<id>`. Nunca publique a saída. A leitura funciona sem configuração e não altera a árvore. Para configurar, prepare um plano privado em `trees/<id>/research/center-plan.json`. Exemplo fictício, substitua as referências e use somente os blocos necessários.

```json
{
  "intervalo": 7,
  "medidas": [{
    "teste": "d01",
    "pista": "m01",
    "data": "2026-03-15",
    "cm": 82.4,
    "segmento": 26,
    "ramo": "materno",
    "compartilhadas": ["m02"]
  }],
  "duplicados": {"d02": "d01"},
  "contatos": [{
    "tarefa": "t001",
    "estado": "aguardando",
    "data": "2026-03-15",
    "rever_em": "2026-04-01"
  }],
  "contextos": [{
    "pessoa": "p001",
    "texto": "A freguesia mudou de jurisdição naquele período.",
    "fonte": "f002",
    "localizador": "página 4"
  }]
}
```

Registre primeiro os [testes e pistas](dna.md). Cada medida atualiza somente os campos enviados. Ramo admite materno, paterno, ambos ou indefinido. Use duplicada_de para duas pistas do mesmo teste e duplicados para testes repetidos do mesmo titular. Para desfazer a indicação use null. Confirme duplicatas com o titular. Nunca identifique uma pessoa por igualdade de e-mail ou de cM.

Os estados de contato são identificado, preparado, enviado, aguardando, respondido, incorporado e sem_resposta. A data do estado é obrigatória. Informe fonte para o retorno catalogado, obrigatória ao incorporar. Não inclua textos de e-mails, endereços ou nomes dos correspondentes. Registre divergências como propostas separadas.

Simule com `npm run --silent research-center -- --arvore trees/<id> --plano trees/<id>/research/center-plan.json`. Explique as alterações. Só após confirmação repita com `--gravar`. A revisão guarda apenas o estado operacional em `research/center.json` e no histórico privado. O formato dos registros genealógicos permanece igual.

## Revisões periódicas

Combine a árvore e o intervalo em dias. Zero desativa a agenda local. A primeira ativação cria uma referência de comparação. Programe uma tarefa recorrente no agente local para consultar a central e aplicar a skill de oportunidades no intervalo aprovado. Verifique se já existe agenda para evitar duplicação. Pause também a tarefa agendada ao desativar. O comando com `--monitorar` é uma alternativa local que verifica a agenda de hora em hora enquanto estiver aberto e imprime o relatório vencido. Não instala serviço em segundo plano.

Compare registros novos ou modificados, capturas locais, pistas, tarefas e arquivos recebidos. A entrada usa tamanho e horário de modificação. Remoções não são interpretadas como descobertas. Reavalie negativas só com escopo novo. O relatório não consulta portais. Use autorização específica para pesquisas externas. Mostre o que mudou, o que continua pendente e até três prioridades. Simule a atualização da referência com `--concluir` e confira a agenda. Após confirmação use `--concluir --gravar`. Não avance a referência se a revisão falhar.
