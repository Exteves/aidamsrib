# Investigação, comparação por campos e revisão documental

As três funções usam IDs estáveis. Tarefas e afirmações ficam em `data/`, fora do Git; nenhuma delas autoriza editar portais ou publicar documentos.

## Cobertura de pesquisa por pessoa

Use `npm run pesquisa -- --arvore trees/<id> cobertura` para localizar pessoas sem buscas registradas nas tarefas, inclusive perfis sem tarefa. Acrescente `--pessoa p001` para revisar um perfil. A consulta local inclui tarefas encerradas e mantém a lista de participantes de cada tarefa. Confira os nomes efetivamente buscados no campo `consulta`. Para novas buscas, registre as grafias literais e a pessoa investigada. Siga [Investigar uma pessoa](../skills/investigate-person/SKILL.md) para confrontar nomes de nascimento, de casamento e variantes.

## Correspondência com instituições

Prepare assunto e corpo autossuficientes: identifique documentos por título, titular, data, emissor e localizadores arquivísticos conhecidos. Códigos internos de fontes/pessoas e caminhos locais ficam somente nos metadados de pesquisa, nunca no texto copiável. Preserve os identificadores públicos do acervo, como número de processo, cota e DGS.

Antes do corpo, separe um bloco de instruções ao usuário com a lista de anexos: nome exato do arquivo, descrição e finalidade. Exemplo: `birth-certificate-example.pdf` — exemplo fictício de certidão de nascimento de Pessoa Exemplo, com cartório, data, livro, folha e termo conforme o documento. Disponibilize um link local para localizar o arquivo fora do texto a enviar. Se o nome original for genérico ou ambíguo, prepare uma cópia com nome descritivo e rastreável, preservando o original. Não mencione no corpo um anexo que não tenha sido identificado e disponibilizado; quando bastarem referências públicas, declare que nenhum anexo é necessário.

Distinga rascunho, envio informado pelo usuário, envio verificado e resposta recebida. Preserve o texto preparado e não o apresente como cópia comprovada do envio. Registre comprovante, data exata e anexos somente quando fornecidos; atualize a tarefa para aguardar retorno, sem reenviar automaticamente. Hipóteses familiares surgidas nessa etapa permanecem perguntas de pesquisa até haver evidência de identidade e parentesco.

## Comparação por campos

```sh
npm run capturas:comparar -- --antes anterior.json --depois atual.json --saida trees/<id>/data/comparacao-semantica.json
```

O relatório versão 2 interpreta as seções reconhecidas de perfis FamilySearch: nome, sexo, nascimento, batismo, óbito, estado vital, sepultamento, pais, cônjuges e filhos. Datas completas reconhecidas em português/inglês convergem para ISO; ano isolado e qualificadores mantêm sua precisão. Não normaliza jurisdições históricas nem presume equivalências entre nomes. Contagens de fontes, colaboradores e textos de navegação não alteram esses campos.

Pais são extraídos antes do grupo de filhos na seção de pais; irmãos não viram pais. Relações são conjuntos de IDs observados, sem inferir natureza biológica. Contagens incompatíveis com os IDs visíveis deixam o grupo não interpretado. Estruturas desconhecidas não são tratadas como conjuntos vazios.

`campos_genealogicos_alterados` informa os campos modificados. `campo_nao_observado_agora` significa perda de observação, não exclusão. Confira `extracao`, cobertura e os originais. Se nenhum campo for reconhecido, permanece a comparação de texto. No Registro Civil, a comparação continua por linhas/texto; filtros de busca e datas de pedido não são eventos genealógicos. Um relatório sem alertas não comprova compatibilidade integral.

## Fila persistente de investigação

```sh
npm run pesquisa -- --arvore trees/<id> iniciar
npm run pesquisa -- --arvore trees/<id> iniciar --gravar
npm run pesquisa -- --arvore trees/<id> relatorio
```

`iniciar` cria, com histórico, `tarefas.json` e `afirmacoes.json`. Pode ser repetido: acrescenta apenas pendências ainda não registradas. Divergências com pesquisa aberta geram tarefas, preservando o próximo passo e as fontes; acervo e período permanecem explicitamente por delimitar quando desconhecidos. Não inventa buscas anteriores e não encerra tarefas automaticamente quando uma divergência muda.

Cada tarefa tem `id`, `pergunta`, `pessoas`, `fontes` (listas de IDs), `divergencia` opcional, `estado`, `prioridade`, `acervo`, `periodo`, `proximo_passo` e `buscas`. Estados: `aberta`, `em_andamento`, `bloqueada`, `concluida`, `cancelada`; prioridades: `alta`, `media`, `baixa`. Conclusão ou cancelamento exige `conclusao`.

Registre cada busca na lista, por exemplo:

```json
{
  "id": "b001",
  "data": "2026-10-20",
  "acervo": "Livro de nascimentos do cartório identificado",
  "periodo": "1900–1902",
  "consulta": "Variantes do nome e filiação pesquisadas",
  "cobertura": "Livro 2, folhas 1–30; imagens efetivamente conferidas",
  "resultado": "Não localizado neste escopo",
  "proximo_passo": "Examinar as folhas seguintes",
  "fontes": ["f001"]
}
```

Use fontes reais da árvore. A lista de buscas é cumulativa: para corrigir uma entrada, acrescente outra com referência à anterior; o aplicador recusa remover ou modificar entradas antigas. Antes de consultar, leia as buscas já realizadas para evitar repetição. Uma negativa vale somente para a cobertura registrada.

### Onde executar a próxima ação

Preencha `destinos` em cada tarefa nova ou revisada. A lista identifica o portal, acervo local ou instituição em que se espera executar a ação, com caminho de navegação ou localizador, objetivo e link conhecido. Exemplo:

```json
{
  "destinos": [
    {
      "plataforma": "FamilySearch",
      "canal": "online",
      "caminho": "Pesquisar > Catálogo > Bahia > município > livros paroquiais",
      "objetivo": "Localizar o livro e conferir sua cobertura antes de pesquisar o assento.",
      "url": "https://www.familysearch.org/en/search/catalog"
    }
  ]
}
```

`canal` aceita `online`, `local` ou `instituicao`. `plataforma`, `caminho` e `objetivo` exigem texto; `url` é opcional e aceita HTTPS sem credenciais ou rota local absoluta. O validador mantém compatibilidade com tarefas antigas sem o campo; o site informa quando o destino ainda não foi delimitado.

Use localizadores específicos quando conhecidos: perfil, DGS/item/imagem, livro/folha/termo ou caixa/maço/processo. Para Registro Civil, indique evento, estado, município, intervalo e serventia quando identificados; não invente cartório, cobertura ou disponibilidade digital. Diferencie a consulta ao índice online da obtenção de autos em arquivo físico. Explicite custódia, login ou acesso ainda a verificar. Destinos são planejamento, não buscas executadas: não alteram `buscas`, não comprovam parentesco e não autorizam pedidos, pagamentos ou alterações externas. Atualize-os por plano com histórico.

## Revisão por afirmação

Cada entrada em `afirmacoes.json` aponta para `alvo: {colecao, id, campo}`. A coleção é `pessoas` ou `relacoes`; `campo` é um JSON Pointer relativo ao registro, por exemplo `/nascimento/data`, `/eventos/0` ou `""` para a relação inteira. Prefira apontar para o objeto que contém valor, estado e fontes. A afirmação tem ID estável, `valor_sha256` calculado sobre o JSON codificado pelo harness, `evidencia`, `estado` e `citacoes`.

A inicialização encontra objetos `documentado` com fontes e abre revisões **pendentes**, sem alterar esses objetos ou afirmar que uma leitura ocorreu. O relatório aponta afirmações sem revisão, pendentes ou cujo valor mudou. Estados: `pendente`, `em_revisao`, `revisada`, `inconclusiva`. É possível registrar também relatos e hipóteses, sem promovê-los a documentação.

Cada citação mantém `fonte`, `pagina_pdf` (base 1), `localizador`, `transcricao` literal, `recortes` (IDs de `recortes.json`) e `revisao_visual`. Preserve grafias e dúvidas; a interpretação não substitui a transcrição.

Uma conferência visual informa `estado: "conferida"`, `responsavel`, `data` ISO, `metodo` e `sha256_original`. Se usar `imagem`, identifique seu caminho relativo e registre `sha256_imagem`. O original local, página/imagem e transcrição são obrigatórios. Para concluir revisão documental de PDF/imagem, vincule um recorte revisado da mesma fonte e página; em relações, ele deve sustentar o ID da relação. Um recorte pode ser reutilizado por várias afirmações. Arquivos e hashes são verificados, mas isso não substitui a inspeção humana.

`nao_aplicavel` exige motivo e serve, por exemplo, a relatos sem imagem; não conclui revisão de afirmação documentada. Não marque conferência apenas porque OCR ou recorte já existem. Original, imagem, recorte ou valor alterados exigem nova revisão.

## Atualizar com plano e histórico

Use o mesmo mecanismo de planos das outras coleções:

```sh
npm run --silent genealogia -- --arvore trees/<id> planejar --colecao tarefas --id t001 --depois trees/<id>/research/plans/tarefa-proposta.json --motivo 'Registrar busca e próximo passo' > /tmp/plano-pesquisa.json
npm run genealogia -- --arvore trees/<id> aplicar --plano /tmp/plano-pesquisa.json
npm run genealogia -- --arvore trees/<id> aplicar --plano /tmp/plano-pesquisa.json --gravar
```

O exemplo usa uma tarefa cujo ID deve existir ou ser criado no registro proposto. Para revisão, use `--colecao afirmacoes`; planos múltiplos permitem reabrir uma revisão e corrigir o fato na mesma operação. As alterações têm controle de concorrência e podem ser desfeitas pelo ID de revisão. `validar` e a restauração de backups também verificam essas coleções quando presentes. Não edite JSON diretamente para contornar validações.

## Operação assistida

Use `npm run revisar` para preparar fichas ou conduzir perguntas sequenciais e gerar planos de revisão, sem aplicação automática. `doctor`, `alertas` e `documentos lote` complementam a operação. Veja o [protocolo operacional](operacao-harness.md).
