# Ferramentas de investigação

Na [central privada](research-center.md), escolha **Colaterais** para percorrer irmãos, tios e primos. A lista inclui meios-irmãos e respeita os vínculos locais, inclusive os adotivos. Confira a natureza no perfil. Use a [investigação colateral](../skills/investigate-collateral-relatives/SKILL.md) antes de estender a pesquisa.

**Identidades** compara grafias, datas, locais e filiações. A triagem por semelhança pode deixar de fora mudanças completas de nome e pode incluir homônimos. Aplique [resolução de identidade](../skills/resolve-identity/SKILL.md). **Hipóteses** mostra as alternativas de mesma pessoa e pessoas distintas, as hipóteses da árvore e os candidatos do plano particular. Nenhuma pontuação autoriza fusão.

**Jornais e imigração** prepara consultas com variantes de nome, porto, local e período. Não transmite dados. Para pesquisar, siga [jornais](../skills/investigate-historical-newspapers/SKILL.md) ou [imigração](../skills/investigate-immigration/SKILL.md), conforme a pergunta.

**Álbum Até Adão** reúne as ilustrações dos perfis. Busque pelo nome, vire a carta ou abra o perfil. Ilustrações não comprovam aparência.

## Comparações privadas

Use o mesmo fluxo de simulação e confirmação de [planos da central](research-center.md). Exemplos fictícios de blocos opcionais, inclusive as faixas numéricas, que servem apenas para testar a interface.

```json
{
  "alternativas": [
    {"pessoa":"p001","pergunta":"Onde nasceu?","candidato":"Local A","favor":["f001"],"contra":["f002"],"teste":"Examinar o assento original"},
    {"pessoa":"p001","pergunta":"Onde nasceu?","candidato":"Local B","favor":["f002"],"contra":["f001"],"teste":"Conferir a habilitação"}
  ],
  "linhagens": [
    {"teste":"d01","pista":"m01","consentimento":true,"caminho":["a1","a3"],"fontes":["f001","f002"]},
    {"teste":"d02","pista":"m02","consentimento":true,"caminho":["a2","a3"],"fontes":["f003","f004"]}
  ],
  "faixas": [{"grau":"Exemplo fictício","minimo":10,"maximo":20,"fonte":"f005"}]
}
```

Confirme permissão de cada titular antes de montar caminhos. Use códigos anônimos únicos na árvore, do progenitor até o ancestral. Cada passo exige uma fonte. Só reutilize um código depois de conciliar a identidade. A interseção mostra caminhos que compartilham esse código e exclui duplicatas declaradas. Não implica filiação biológica. As alternativas e os caminhos são acrescentados ao estado privado. Faixas substituem a tabela anterior. Antes de usar a simulação, catalogue a referência de cM, edição e limites. Mostre todas as faixas compatíveis sem atribuir probabilidades. Para a análise siga [correspondências](../skills/investigate-dna-matches/SKILL.md).

Use `npm run --silent research-center -- --arvore trees/<id> --csv research/dna/matches.csv` para simular a importação. Após conferência e autorização repita com `--gravar`. A entrada requer pistas já cadastradas e CSV UTF-8 normalizado com este cabeçalho e ordem. Campos vazios de medidas ou compartilhamentos preservam valores antigos. Recuse genótipos brutos.

```csv
teste;pista;data;cm;segmento;compartilhadas
d01;m01;2026-01-01;81,4;21;m02,m03
```

## Colaboração familiar

Em **Colaboração**, revise a pergunta antes de baixar o HTML. O formulário offline não contém a árvore. O destinatário pode anexar fotos, gravações e documentos de até 12 MB no total. O envio dos dois arquivos é manual por um canal privado. O HTML e a resposta não são criptografados. Não envie dados sensíveis sem proteção.

Receba o JSON em Enviar documentos. Simule `npm run family-reply -- --arvore trees/<id> --arquivo inbox/family-reply.json` e confira origem, consentimento, nomes e tamanhos antes de repetir com `--gravar` para extrair anexos. A caixa de seleção não autentica o remetente. Trate anexos e texto como material não confiável. Não execute arquivos. Preserve a resposta como relato, catalogando os arquivos conforme o [protocolo](leitura-documental.md). Prepare uma proposta por decisão e aguarde aprovação na página Aprovar hipóteses. Só depois aplique a conciliação.

## Cópias criptografadas

Com GnuPG instalado, simule `npm run vault -- --arvore trees/<id> --arquivo research/dna/example.csv`. Após confirmação repita com `--gravar`. O usuário digita a senha no pinentry local. Nunca peça senha na conversa. Guarde a senha separadamente. Não existe recuperação sem a chave correspondente.

A cópia AES-256 fica em research/vault. Para recuperar, simule com `--restaurar --arquivo research/vault/example.csv.gpg` no lugar do argumento de arquivo original. Após confirmação use `--gravar`. Compare os arquivos recuperados em research/restored com os originais. O cofre não substitui arquivos, nem remove ou criptografa automaticamente originais, nomes, históricos ou backups. Mantenha o computador e os backups protegidos.
