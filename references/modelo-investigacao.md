# Evidências estruturadas e planejamento de pesquisa

Esta camada amplia a investigação sem promover uma captura, OCR ou coincidência nominal a identidade ou parentesco. Não exige novos portais nem serviços externos: quando o destino estiver indisponível, registre a espera e retome o mesmo destino quando houver acesso.

## Registros oficiais e derivados

```text
trees/<id>/
  inbox/                  entrada do usuário
  sources/<fonte>/         originais e derivados documentais com manifestos
  data/                    registros vigentes em JSON (capturas.json guarda blocos de captura compartilhados)
  research/
    plans/                 propostas e planos operacionais
    config/                configurações de coleta, sem credenciais
    captures/              resultados operacionais; fontes citadas ficam catalogadas
    reports/               relatórios datados e manifestos de extração
    organization.json      movimentos e hashes dos artefatos reorganizados
  .history/                revisões, HEAD e objetos comprimidos por hash
  .archive/                SQLite e dossiês reconstruíveis
```

Os JSON continuam oficiais; o SQLite é somente índice, sem uma segunda fonte editável. Extrações longas continuam nos textos por página e no índice derivado. `research/` é privada e ignorada pelo Git, incluída no backup da árvore e excluída da busca documental. Evidências recuperáveis precisam de fonte catalogada; não use um plano ou relatório operacional como comprovação histórica.

## Preparar uma árvore existente ou nova

Execute na raiz, simulando antes de gravar:

```sh
npm run investigacao -- --arvore trees/<id> iniciar --resumo
npm run investigacao -- --arvore trees/<id> iniciar --resumo --gravar
npm run investigacao -- --arvore trees/<id> extrair --todas --resumo
npm run investigacao -- --arvore trees/<id> extrair --todas --resumo --gravar
npm run pesquisa -- --arvore trees/<id> planejar
npm run pesquisa -- --arvore trees/<id> planejar --gravar
npm run acervo -- --arvore trees/<id> preparar --gravar
```

`iniciar` cria as coleções ausentes e materializa eventos já existentes nas pessoas. Preserva estado, precisão e componentes originais: não cria informação genealógica. Os lugares gerados são referências **não resolvidas por evento**, mesmo quando têm o mesmo texto; isso evita unir localidades homônimas. Os eventos com `origem_registro` acompanham os campos das pessoas e são atualizados na mesma revisão por `genealogia aplicar`. Edite o campo original, não a projeção. Eventos documentais independentes são editados por plano com seu próprio ID, sem `origem_registro`.

`extrair --fonte fNNN` processa uma captura catalogada. `--todas` tenta as fontes JSON e registra formatos não reconhecidos como pendências no relatório privado indicado na saída. Preserve essa cobertura; sucesso parcial não significa que todos os documentos foram estruturados. A repetição é idempotente por fonte, hash, localizador e versão da extração. Originais, pessoas, relações e conciliação permanecem preservados.

`documentos coleta --gravar` passa a registrar observações reconhecidas junto à catalogação. Uma captura expirada ou sem conteúdo utilizável pode ser preservada sem gerar observações. Não há coleta online adicional nem interpretação de PDFs por esse comando. Para PDFs, o agente lê os trechos e imagens e propõe registros pelos planos existentes.

## Coleções e identidade

Todas as novas coleções são arrays em `data/<colecao>.json`. Cada registro possui `id`, `versao: 1` e `fontes` como lista de IDs. Use IDs estáveis e os comandos `genealogia planejar`/`aplicar`, com simulação e histórico.

- **`mencoes`**: `nome_original`, `fonte`, `localizador`, `trecho`, `variantes`, `associados` e `candidatos`. Pode existir sem pessoa identificada. `localizador` identifica página física, imagem, folha, termo, JSON Pointer ou descrição precisa da posição. `data` e `lugar` são opcionais. Grafias não são corrigidas silenciosamente.
- **`observacoes`**: `fonte`, `captura`, `campo`, `valor_original`, `valor_normalizado`, `localizador`, `extracao`, `pessoas` e `decisoes`. `captura` conserva arquivo/hash, origem, URL/ID externo, data quando disponível e cobertura. Não invente data de acesso para capturas antigas. `extracao` identifica método, versão e limitações. Registros extraídos são imutáveis; correções de interpretação acrescentam decisões ou uma nova observação. No disco, cada bloco `captura` distinto fica uma única vez em `data/capturas.json`, com ID derivado do seu conteúdo (`cap-<hash>`), e a observação guarda esse ID; os comandos e o site recompõem o bloco completo na leitura. Arquivos antigos com o bloco embutido continuam válidos.
- **`eventos`**: `tipo`, `data`, `lugar`, `participantes`, `estado` e fontes. Cada participante identifica **uma pessoa ou uma menção** e seu `papel`, como `noiva`, `testemunha`, `padrinho`, `proprietario` ou `titular`. Associação social não cria filiação.
- **`lugares`**: `nome_original`, `identidade` (`nao_resolvida`/`resolvida`), `variantes`, `jurisdicoes` e `equivalencias`. Jurisdições têm período e fontes; equivalências precisam de lugar alvo, justificativa e fontes. Não atribua município atual a um lugar histórico só pela grafia.
- **`dependencias`**: `fonte`, `derivada_de`, `motivo` e fontes. Registra reproduções ou compilações conhecidas, sem ciclos. Hashes idênticos e dependências explícitas formam grupos consultáveis por `investigacao dependencias`. Grupos distintos não demonstram independência documental.

Uma candidatura de identidade informa `pessoa`, `estado` (`candidata`, `descartada`, `confirmada`) e listas `favor`/`contra`. Decisão de confirmação ou descarte exige justificativa e fontes. Confirmação também exige `validacao_usuario`, ID da fonte que registra essa validação. Não confirme duas identidades para a mesma menção; nome semelhante, aprovação de leitura ou perfil externo não bastam. Registrar uma candidatura nunca adiciona pessoas ou relações automaticamente.

Uma decisão sobre observação informa `estado` (`aceita`, `conflitante`, `pendente`, `descartada`), `data`, `motivo` e `fontes`. Acrescente retificações à lista: decisões antigas não são apagadas ou reescritas. Aceitar um campo observado não equivale a confirmar a identidade do perfil.

Eventos independentes marcados como documentados também entram na auditoria por afirmação e na inicialização de revisões pendentes. A conferência continua exigindo transcrição, imagem e recorte conforme o protocolo documental. Eventos materializados das pessoas conservam a revisão do campo original, evitando duplicar a mesma revisão.

Datas usam o literal preservado e limites explícitos:

```json
{"literal": "entre 1888 e 1892", "inicio": "1888-01-01", "fim": "1892-12-31", "precisao": "intervalo"}
```

Precisões aceitas: `dia`, `mes`, `ano`, `intervalo`, `aproximada`, `desconhecida`. Datas ISO exatas, meses e anos podem gerar limites técnicos; qualificadores não interpretados ficam sem limites. Um intervalo aproximado proposto pelo agente precisa de justificativa nas evidências, não apenas de um cálculo etário.

Para ler um registro completo:

```sh
npm run investigacao -- --arvore trees/<id> registro --colecao mencoes --id m001
```

## Dossiês por pergunta, ramo, lugar e período

```sh
npm run acervo -- --arvore trees/<id> contexto --pergunta "Joaquim Almeida"
npm run acervo -- --arvore trees/<id> contexto --ramo p001 --pergunta "origem familiar" --max-caracteres 100000
npm run acervo -- --arvore trees/<id> contexto --lugar l001 --inicio 1880-01-01 --fim 1910-12-31
npm run acervo -- --arvore trees/<id> buscar "casamento" --colecao eventos --lugar l001 --inicio 1880-01-01 --fim 1910-12-31
```

`--ramo` segue filiações ascendentes aceitas localmente (`relato`/`documentado`), preservando a natureza e sem certificar biologia. Use `--pessoa` para uma pessoa e família próxima. Os seletores podem ser combinados. Lugar exige ID explícito; equivalências geográficas não são inferidas. Filtros temporais estruturados exigem limites conhecidos: datas desconhecidas ficam fora da seleção e não comprovam ausência.

O dossiê inclui cronologia, coparticipações por IDs, menções ainda não identificadas, observações, hipóteses, divergências, buscas anteriores com cobertura, fontes e fila de próximos passos. A busca nominal é global para encontrar evidências sem vínculo prévio. Resultados textuais exploratórios não certificam ramo, lugar ou período. Fontes de divergências atuais são procuradas também sem coincidência nominal, reduzindo a seleção apenas de evidências favoráveis.

O orçamento de caracteres e as omissões continuam explícitos. Valores literais completos de observações podem ser recuperados por `investigacao registro`; não são repetidos em cada dossiê. Contagens de coparticipação são eventos registrados, não provas independentes nem parentescos. Consulte os originais e a cobertura antes de concluir.

Vínculos e conciliação conservam valores atuais e decisões literais, mas referenciam citações por IDs de fonte para reduzir repetições. `registro_completo` informa como recuperar metadados, localizadores e histórico completos, por exemplo `investigacao registro --colecao divergencias --id g001`. Os JSON oficiais não são compactados nem alterados por essa apresentação.

Para evitar que capturas repetidas dominem o contexto, há limites por coleção: 12 observações, 12 menções, 30 eventos, 20 lugares, 10 revisões, 8 tarefas, 20 buscas anteriores, 20 fontes e 20 entradas de cobertura. As observações com data conhecida mais recente e as tarefas prioritárias vêm primeiro. `omitidos_por_limite` distingue essa seleção dos cortes por orçamento; limites de consulta e coparticipações também ficam explícitos. Hipóteses e divergências atuais não são removidas pelo orçamento. Restrinja o ramo ou consulte registros completos quando necessário; dossiê não é exportação integral do acervo.

## Planejar e ordenar ações

`pesquisa planejar` inicializa `planejamento` nas tarefas sem inventar hipóteses, cobertura ou condições de encerramento. Esses pontos ficam `por_delimitar`. Complete-os por plano antes de considerar a investigação delimitada:

```json
{
  "versao": 1,
  "estado": "delimitado",
  "objetivo": "Distinguir dois homônimos pela filiação",
  "hipoteses": ["O noivo mencionado é a pessoa investigada"],
  "documento_alvo": "Assento de casamento do livro já identificado",
  "criterios": {
    "confirmar": "Filiação e demais identificadores distinguem o alvo, com evidência conferida",
    "descartar": "O assento identifica outro indivíduo por filiação incompatível",
    "inconclusivo": "O documento não oferece identificadores suficientes ou não foi obtido"
  },
  "cobertura_acervo": {"estado": "desconhecida", "descricao": null, "fontes": []},
  "acesso": "a_verificar",
  "ganho_esperado": "alto"
}
```

Cobertura aceita `verificada`, `parcial`, `desconhecida`, `nao_cobre`; estado conhecido exige descrição e fontes. Acesso aceita `disponivel`, `indisponivel`, `a_verificar`. Ganho aceita `alto`, `medio`, `baixo`, `desconhecido`; é prioridade de pesquisa, não probabilidade de parentesco. `periodo`, `lugares` e `rever_em` são opcionais. Registre o destino exato nos `destinos` já existentes.

```sh
npm run pesquisa -- --arvore trees/<id> fila --limite 10
```

A fila prioriza a linha ascendente da raiz, depois prioridade declarada, ganho esperado, cobertura e delimitação. Mostra os pesos e os caminhos de filiação. Tarefas bloqueadas, acesso indisponível ou acervo sem cobertura aparecem em `aguardando`, sem mudar o estado automaticamente ou trocar de portal. Repetições de acervo/período/consulta são alertadas com suas coberturas; não são canceladas, pois páginas distintas podem justificar a mesma consulta. Buscas negativas valem somente no escopo registrado.

## Reorganizar artefatos antigos

Faça e verifique backup antes de reorganizar extensivamente:

```sh
npm run storage -- --arvore trees/<id> organizar
npm run storage -- --arvore trees/<id> organizar --gravar
npm run storage -- --arvore trees/<id> localizar --caminho data/plano-antigo.json
```

O organizador move artefatos operacionais de `data/` para `research/`, preserva bytes e hashes, recusa colisões e usa revisões reversíveis. Arquivos citados pelos registros vigentes permanecem em seus caminhos; relatórios atuais de conciliação e a projeção de divergências conservam compatibilidade. O manifesto permite localizar caminhos antigos de artefatos movidos, sem reescrever snapshots históricos. Use `genealogia desfazer` para reverter a revisão, respeitando as verificações de alterações posteriores.
