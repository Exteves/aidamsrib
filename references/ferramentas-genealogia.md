# Estado atual e comandos de genealogia

Execute a partir da raiz do repositório, com Python 3.10 ou superior; não há dependências Python externas. `npm run genealogia -- ...` equivale a `python3 scripts/genealogia.py ...`.

Prepare as ferramentas de PDF e OCR com `npm run setup`; confira com `npm run setup:check`. Instalação, requisitos e modo de simulação estão no [README](../README.md#preparar-o-ambiente-documental).

## Fonte única

`trees/<id>/data/conciliacao.json` contém `versao: 1`, `correspondencias`, `divergencias` e `cobertura`. O site importa suas divergências diretamente. O comando gera:

- `data/conciliacao-atual.md` e `.csv`: decisões e próximos passos atuais, sem incorporar conclusões antigas de capturas.
- `data/divergencias.json`: projeção de compatibilidade com consumidores anteriores; não editar.

Capturas, planilhas antigas, `entrevista.md` e `pesquisa.md` são histórico de pesquisa. A conclusão vigente vem da conciliação atual. Não remova relatos antigos para ocultar revisões.

Cada correspondência tem `id`, `pessoa`, `ids_familysearch`, `identidade` e `fontes`. Identidade aceita `nao_avaliada`, `candidata`, `confirmada_por_relato`, `confirmada_documentalmente` e `descartada`. Confirmação exige exatamente um perfil e fontes; um perfil confirmado não pode identificar duas pessoas locais. Isso não impede que a mesma pessoa ocupe várias posições da árvore.

Cada divergência mantém seus campos anteriores (`id`, `pessoa`, `campo`, `atual`, `importado`, `decisao`, `fontes`, `proximo_passo`) e acrescenta `situacao`:

| Dimensão | Estados |
| --- | --- |
| `identidade` | Os mesmos estados das correspondências |
| `evidencia` | `nao_avaliada`, `hipotese`, `relato`, `documentado` — sustentação da conclusão local |
| `pesquisa` | `aberta`, `concluida` |
| `sincronizacao` | `nao_verificada`, `pendente`, `conciliada`, `nao_aplicavel` |

Exemplo: a pessoa está identificada por relato, sua filiação está documentada e a correção externa está pendente. Nenhuma dimensão implica automaticamente as outras. `conciliada` exige data de resolução e justificativa com fontes. O campo legado `estado` permanece para contexto; `situacao` é o estado atual estruturado. Não marque conciliação por inferência sobre uma ação externa ainda não verificada.

## Inicializar e validar

Uma genealogia nova é criada por `npm run criar -- --arvore trees/<id> --titulo '…' --raiz '…' [--informante '…'] [--escopo '…'] [--gravar]` (`scripts/criar_arvore.py`): estrutura, pessoa raiz como relato, fonte `f001` da entrevista, conciliação inicializada e primeira revisão no histórico, já válidas. O `iniciar` abaixo serve a acervos que já têm pessoas e fontes, mas ainda não têm conciliação.

```sh
python3 scripts/genealogia.py --arvore trees/<id> iniciar
python3 scripts/genealogia.py --arvore trees/<id> iniciar --gravar
python3 scripts/genealogia.py --arvore trees/<id> validar
python3 scripts/genealogia.py --arvore trees/<id> relatorio --gravar
```

Inicialização não sobrescreve conciliação existente. `iniciar --comparacao caminho/comparacao.json` pode aproveitar `mapeamento_candidatos` de uma consulta histórica, mantendo-os candidatos e preservando sua cobertura como histórica. Sem esse arquivo, aproveita apenas identificadores externos locais; não busca perfis automaticamente.

Validação confere IDs, referências a pessoas/fontes, ciclos, cronologia básica, confinamento de caminhos, arquivos/hash quando catalogados, estados e integridade das projeções. Ela não comprova veracidade genealógica, legibilidade de imagens ou completude de uma consulta online. `npm test` na raiz testa o harness com dados sintéticos; os testes do site continuam no diretório `site/`.

## Planejar e aplicar

Prepare um JSON com o registro completo desejado em `research/plans/registro-proposto.json`, incluindo fontes. Gere o plano sem escrever os dados da árvore:

```sh
python3 scripts/genealogia.py --arvore trees/<id> planejar \
  --colecao pessoas --id p001 --depois trees/<id>/research/plans/registro-proposto.json \
  --motivo 'Retificação sustentada pela fonte catalogada' > trees/<id>/research/plans/plano.json
python3 scripts/genealogia.py --arvore trees/<id> aplicar --plano trees/<id>/research/plans/plano.json
python3 scripts/genealogia.py --arvore trees/<id> aplicar --plano trees/<id>/research/plans/plano.json --gravar
```

Um plano tem `motivo` e `alteracoes`: cada alteração informa `colecao`, `id`, `antes` e `depois`. Coleções aceitas: `pessoas`, `relacoes`, `fontes`, `divergencias`, `correspondencias`, `tarefas`, `afirmacoes`. Para inclusão, `antes` é `null`; para correção, é o registro atual completo. Várias alterações no mesmo plano permitem atualizar pessoa, conclusão e fontes em uma revisão. Não há exclusão por este comando. IDs devem permanecer estáveis; fonte nova deve ser catalogada no mesmo plano ou já existir.

Para registrar uma consulta atual, o plano pode incluir `cobertura: {antes, depois}` junto às alterações ou com `alteracoes: []`. O estado anterior deve coincidir com `conciliacao.cobertura`; o novo objeto exige citações em `fontes`. Isso atualiza a cobertura com o mesmo histórico e controle de concorrência, sem editar o JSON canônico diretamente. Preserve o escopo real e diferencie leitura de perfis de conferência de anexos.

`hipoteses` e `recortes` também são coleções de plano, com o mesmo controle de `antes`/`depois`. Para mudar `data/arvore.json` (título, escopo, raiz, autorização de publicação), use `arvore: {antes, depois}` no plano, como na cobertura: o estado anterior deve coincidir e o `id` nunca muda. `documentos.json`, `registro-civil.json`, `importacoes.json` e `revisoes.json` são registros das próprias ferramentas: são validados, mas não editados por plano.

A simulação é o padrão. `--gravar` repete a validação, recusa planos desatualizados e compara arquivos para detectar edição concorrente. Os arquivos são substituídos individualmente com `os.replace`; o diário permite restaurar o conjunto em caso de falha. Isso não equivale a uma transação de banco de dados para leitores concorrentes: pare trabalhos concorrentes durante a revisão e valide antes de build/publicação.

## Propostas para o usuário aprovar

Quando a decisão cabe ao usuário, como confirmar uma hipótese com um documento ou um relato novo, prepare uma proposta em vez de um plano. Cada proposta fica em `trees/<id>/research/proposals/<proposta>.json` e aparece na página **Aprovar hipóteses** do site (`/trees/<id>/approvals/`). Lá o usuário lê as evidências e aprova ou recusa. Ao aprovar, o site executa o comando abaixo com `--gravar`. Ao recusar, só a decisão fica registrada.

```sh
npm run propostas -- --arvore trees/<id> listar [--json]   # situação de cada proposta
npm run propostas -- --arvore trees/<id> validar
npm run propostas -- --arvore trees/<id> aprovar --id <proposta> [--comentario '…'] [--gravar]
npm run propostas -- --arvore trees/<id> recusar --id <proposta> [--comentario '…'] [--gravar]
```

Campos da proposta: `id` (igual ao nome do arquivo, em minúsculas com hífens), `estado` (`pendente`, `aprovada` ou `recusada`), `titulo`, `resumo`, `evidencias` (lista com `fonte`, que precisa estar catalogada, e opcionalmente `localizador` e `trecho`), `argumentos` (`a_favor` e `contra`), `pergunta` opcional e `alteracoes`. Cada alteração tem `colecao`, `id`, `antes` e `depois`, e opcionalmente `campo`:

- Com `campo`, só aquele campo muda, e `antes` é o valor atual dele. O caminho usa pontos (`nascimento.data`, `caracteristicas_fisicas.cor_pele`) e pode terminar num seletor de lista (`eventos[tipo=obito]`). Com `antes: null` o item é incluído; com `depois: null`, removido.
- Sem `campo`, `antes` e `depois` são o registro inteiro, como num plano.

Ao aprovar, o comando monta o plano a partir do estado atual, confere que cada campo ainda tem o valor que a proposta viu e grava uma revisão com histórico. A decisão fica na própria proposta: data, comentário e revisão. Como a conferência é por campo, duas propostas sobre a mesma pessoa podem ser aprovadas em qualquer ordem. Se um campo mudou depois, a proposta fica **desatualizada**: refaça-a em vez de editá-la à mão. Divida o que o usuário pode querer decidir separadamente, como o nascimento, o óbito, cada vínculo e um traço em conflito. Tarefas e divergências afetadas entram na mesma proposta. Uma revisão aprovada por engano é desfeita com `desfazer --revisao`.

## Esquemas dos dados

`schemas/<arquivo>.schema.json` descreve, em JSON Schema 2020-12, os campos obrigatórios, tipos e vocabulários de `arvore`, `pessoas`, `relacoes`, `fontes`, `hipoteses`, `recortes`, `documentos`, `registro-civil`, `importacoes` e `revisoes`. Campos extras são aceitos, para preservar informações registradas. `validar` (e todo plano antes de gravar) confere os esquemas e, em seguida, as referências entre arquivos: raiz e `id` de `arvore.json` iguais à pessoa e à pasta, pessoas das hipóteses, fontes, relações e pessoas dos recortes, fontes do registro de documentos e das importações, pessoas e fontes do histórico do Registro Civil. Toda fonte precisa de `caminho` (arquivo local, que deve existir) ou `url` (registro online); um documento citado mas não obtido é uma tarefa, não uma fonte. `npm run esquemas -- --arvore trees/<id>` confere apenas os esquemas. Tarefas, afirmações e a camada de investigação têm validadores próprios em Python, mais detalhados que um esquema.

Ao acrescentar um campo obrigatório ou um valor de vocabulário, atualize o esquema e, se dados existentes precisarem mudar, crie uma etapa em `scripts/migracoes.py`.

## Histórico e recuperação

Cada gravação cria `.history/<revisao>/revisao.json` com motivo, estado, data (`criado_em`), commit do harness (`ferramenta.git`), hashes antes/depois de cada arquivo e o elo `anterior` (ID e SHA-256 do manifesto da revisão anterior). `.history/HEAD` aponta a última revisão concluída. Os conteúdos ficam uma única vez em `.history/objects/<aa>/<sha256>.z`, comprimidos com zlib e nomeados pelo SHA-256 do conteúdo original; a leitura descomprime e confere o hash. Essa pasta é privada e ignorada no Git. O comando imprime seu ID.

Revisões antigas, com cópias completas em `before/` e `after/`, continuam legíveis. Para convertê-las, faça e verifique um backup e execute `python3 scripts/migrate_history.py --arvore trees/<id>` (simulação) e depois com `--gravar`. A migração confere cada cópia com o hash do manifesto, recusa divergências ou arquivos não registrados, encadeia as revisões em ordem e grava um recibo em `.history/history-migrations/`.

Cada arquivo oficial é gravado em arquivo temporário, sincronizado com o disco (`fsync`) e só então substituído; a pasta também é sincronizada.

```sh
python3 scripts/genealogia.py --arvore trees/<id> desfazer --revisao <revisao>
python3 scripts/genealogia.py --arvore trees/<id> desfazer --revisao <revisao> --gravar
```

Desfazer recusa arquivos modificados depois da revisão e cria outra revisão auditável. Nas revisões dos [comandos documentais](automacao-documental.md), também restaura a movimentação física registrada e os derivados; revisões comuns de dados não incluem arquivos fora de seu manifesto. Nunca desfaz alterações externas nem substitui backup do acervo.

`formatar --gravar` regrava os arquivos oficiais no formato atual de armazenamento, sem alterar o conteúdo lógico, como revisão reversível.

## Formato dos dados e migrações

`data/arvore.json` registra `formato_dados` (atualmente 3). O `criar` grava o valor atual. `npm run migrar -- --arvore trees/<id>` detecta as etapas pendentes, na ordem: `diretorios` (layout `data/`, `sources/`, `inbox/`), `historico` (objetos compactados e encadeados) e `armazenamento` (JSON oficiais no formato atual). Com `--gravar`, aplica cada etapa pelos comandos acima, com recibo ou revisão no histórico, e então registra o formato. Faça e verifique um backup antes. Dados com `formato_dados` maior que o do harness são recusados: atualize o repositório antes de editá-los. Uma nova mudança de formato entra como etapa em `scripts/migracoes.py`, com detecção, aplicação e teste.

O código fica em camadas: `scripts/atomic_io.py` (JSON canônico, hashes, caminhos confinados e gravação atômica com `fsync`), `scripts/history.py` (objetos, cadeia, revisões, recuperação e desfazer) e `scripts/genealogia.py` (validação, conciliação e comandos), que reexporta as funções das camadas inferiores.

Se o processo for interrompido, novos comandos recusam o marcador `PENDENTE`. Após confirmar que o processo anterior terminou, execute `recuperar` para restaurar os arquivos anteriores; se o diário já registrar conclusão, apenas limpa o marcador. Um `LOCK` sem `PENDENTE` exige inspeção do processo e dos snapshots antes de remover manualmente o bloqueio. Não execute recuperação enquanto outro comando estiver gravando.

## Proteção e avaliação

Os comandos `npm run backup`, `npm run avaliar` e `npm run capturas:comparar` seguem o [protocolo de proteção, avaliação e comparação](protecao-avaliacao-comparacao.md). Eles não aplicam alterações genealógicas nem escrevem nos portais.

## Investigação e revisão documental

As coleções opcionais `data/tarefas.json` e `data/afirmacoes.json` usam os mesmos planos e histórico. Inicialize com `npm run pesquisa -- --arvore trees/<id> iniciar`, primeiro em simulação e depois com `--gravar`. Consulte os [esquemas e comandos](fluxo-investigacao.md). O validador verifica suas referências e a integridade de revisões visuais declaradas, sem realizá-las automaticamente.
