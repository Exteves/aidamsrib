# Inventário de registros próprios

Em **Relatórios → Registros próprios**, cada pessoa tem uma coluna para nascimento, casamento e óbito, nos escopos de ascendência e árvore inteira. O inventário é do acervo local; não declara inexistência de documentos nem consulta atual dos portais. Casamento ou óbito ausente não significa que o evento ocorreu.

## Registrar a posse

Ao catalogar ou revisar um documento, proponha `registros_vitais` no registro da fonte por `genealogia aplicar`, com simulação e histórico. Não edite o relatório derivado. Exemplo sintético:

```json
{
  "versao": 1,
  "classificado_em": "2026-11-10",
  "metodo": "Triagem da análise vigente; revisão visual indicada separadamente.",
  "itens": [{
    "id": "birth-term-1",
    "tipo": "nascimento",
    "natureza": "registro_civil",
    "integridade": "completo",
    "pessoas": ["p001"],
    "candidatos": [],
    "titular_literal": "Nome literal do titular",
    "pagina_pdf": 1,
    "localizador": "Livro A, folha 1, termo 1",
    "limites": "Registro tardio; não é nascimento próprio dos pais mencionados."
  }]
}
```

`tipo`: `nascimento`, `casamento`, `obito`. Batismo pode ocupar a coluna natal, como `nascimento` de natureza `registro_paroquial`, explicitando “batismo” no localizador e preservando a data do evento. Não converter data de batismo em nascimento.

`natureza`: `registro_civil`, `registro_paroquial`, `declaracao_obito`, `averbacao`, `edital`. `integridade`: `completo`, `parcial`, `referencia`; registros próprios exigem completo/parcial. “Completo” descreve a reprodução, não a verdade de todas as informações. PDFs exigem página física; imagens e capturas usam localizador preciso sem página PDF fictícia.

Inclua somente titulares já atribuídos em `pessoas`; use `candidatos` quando a identidade ainda depende de investigação. Titular sem pessoa local permanece com listas vazias e seu nome em `titular_literal`; isso não autoriza criar uma pessoa ou parentesco. Um casamento tem ambos os contraentes no mesmo item. Fontes reproduzidas conservam seus IDs/dependências; as contagens por pessoa não multiplicam cópias.

Pais, avós, testemunhas e pessoas citadas retrospectivamente não recebem o registro como próprio. Um casamento que informa o nascimento da noiva não fornece seu assento natal. Declaração médica não substitui registro civil de óbito; averbação e edital não são certidão de casamento. Captura de perfil, GEDCOM ou índice não comprovam posse do original. Classificação da posse não conclui revisão visual por afirmação.

## Planejar o documento seguinte

Quando o usuário já possuir uma certidão que ainda não enviou, registre a declaração como fonte de relato e item de natureza `relato_posse`, integridade `referencia`. O inventário exibe `arquivo_pendente`, sem contar um arquivo local ou validar dados vitais. A próxima ação passa a receber e analisar o documento; pedidos rejeitados ou pendentes continuam apenas históricos. Após catalogar o original, a atribuição documental tem precedência e o relato anterior é preservado.

Na tarefa existente ou nova, acrescente `documentos_alvo: [{"tipo": "nascimento", "pessoas": ["p001"]}]` por plano. Preserve buscas anteriores e mantenha destino, jurisdição, período, identificadores, limitações de acesso e critérios de encerramento. Não crie uma tarefa automática para cada célula vazia.

Priorize registros que comprovem a ligação entre gerações, revelem pais/avós ou resolvam conflitos. Confira se o documento já existe, mesmo parcial. Um casamento encontrado pede completar sua abertura, em vez de repetir a busca genérica. Solicitações, pagamentos e edições externas continuam sujeitos à autorização já prevista no harness.

O gerador compartilhado `scripts/relatorios.py` calcula a matriz e o plano a partir de `scripts/registros_vitais.py`; não altera genealogia ou portais. Valide com `npm run genealogia -- --arvore trees/<id> validar` e regenere com `npm run reports -- --arvore trees/<id> gerar --gravar`.
