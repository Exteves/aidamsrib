# Importação, PDFs e coleta dos portais

Depois de importar ou processar fontes, use [o acervo pesquisável](acervo-pesquisavel.md) para gerar trechos JSONL, reconstruir a busca SQLite e preparar dossiês por pessoa. Os derivados conservam procedência e revisão; não fazem OCR adicional nem alteram parentescos. Reconstrua o índice após mudanças nos dados ou documentos.

Os comandos são executados na raiz do repositório. Use `npm run setup` para instalar as ferramentas documentais e `npm run setup:check` para conferi-las. Todos os resultados permanecem privados na genealogia.

## Caixa de entrada inicial

Antes de existir uma genealogia, o usuário pode depositar todos os seus arquivos em `inbox/` na raiz do repositório (ignorada pelo Git, exceto `LEIA-ME.md` e `.gitkeep`). A skill [Criar árvore genealógica](../skills/create-family-tree/SKILL.md#começar-pelos-documentos) descreve o fluxo completo.

```sh
npm run entrada -- inventario
npm run entrada -- transferir --arvore trees/<id>
npm run entrada -- transferir --arvore trees/<id> --gravar
```

`inventario` só lê: lista cada arquivo com tipo (pela extensão e assinatura), tamanho, SHA-256, duplicados e, para PDFs, páginas e presença de camada textual nas primeiras páginas, indicando o que precisará de OCR. Marcadores `Zone.Identifier` do Windows são ignorados.

`transferir` move os arquivos para `trees/<id>/inbox/`, preservando subpastas e nomes. Cada arquivo é copiado, conferido pelo SHA-256 e só então removido da raiz; caminhos que já existem na genealogia e links simbólicos permanecem na raiz e são relatados. O recibo fica em `research/reports/entrada-inicial-*.json`. A transferência não cataloga nem interpreta: o passo seguinte é `documentos importar`.

## Importar documentos em um comando

```sh
npm run documentos -- --arvore trees/<id> importar
npm run documentos -- --arvore trees/<id> importar --gravar
```

O primeiro comando simula; o segundo executa. Varre `inbox/` recursivamente, reconhece PDF, imagens PNG/JPEG/TIFF/WebP e GEDCOM pela extensão e assinatura, calcula SHA-256 e compara com o catálogo existente. Reconhecer formato não identifica pessoas ou conteúdo genealógico.

Cada conteúdo novo recebe um ID estável e é organizado em `sources/<fonte>/original.<extensão>`, preservando os bytes. A retirada da entrada, o original no destino, `data/fontes.json` e o inventário `data/documentos.json` compartilham uma revisão no histórico. Repetir a operação não cria outra fonte para o mesmo conteúdo. Mesmo nome com bytes diferentes cria fontes distintas. Fontes existentes podem ser citadas por várias pessoas.

Duplicatas ficam na entrada, registradas com o ID da fonte reutilizada, sem eliminação automática. Formatos desconhecidos, assinatura incompatível, links simbólicos e arquivos acima de 100 MiB ficam pendentes em `inbox/`. Áudios podem ser transcritos pelo comando opcional `audio`, descrito abaixo; arquivos DOCX não são transcritos por esta automação. Não segue links para fora da árvore nem sobrescreve destinos existentes. Confira a classificação e a procedência antes de usar o conteúdo em afirmações.

## Processar PDFs e imagens

```sh
npm run documentos -- --arvore trees/<id> pdf --fonte f002 --paginas 1-3
npm run documentos -- --arvore trees/<id> pdf --fonte f002 --paginas 1-3 --gravar
```

O mesmo comando processa fotos e digitalizações em imagem (PNG, JPEG ou TIFF): o OCRmyPDF envolve a imagem num PDF temporário, reconhece o texto em português e renderiza a página, sem alterar o original. O manifesto registra `formato_original: imagem`; o texto original fica vazio, porque uma imagem não tem camada textual. Com `--manuscrito`, a imagem só é renderizada para leitura visual. WebP é catalogado, mas não passa por OCR: converta-o antes, preservando o original.

Sem `--paginas`, processa até as três primeiras páginas. Aceita `1,3-5`, até 20 páginas por execução, numeradas fisicamente a partir de 1. A simulação lê metadados, mas não gera derivados no acervo. Seleções fora do documento são recusadas.

Na execução real:

1. `pdfinfo` identifica o total de páginas; `pdftotext` extrai o texto de cada página selecionada.
2. Páginas com menos de 20 caracteres alfanuméricos são candidatas a OCR. É uma heurística de triagem, não uma medida de legibilidade: camadas textuais parciais, incorretas ou sem sentido ainda exigem revisão. OCRmyPDF usa português, seleção de páginas e `--skip-text`; páginas já textuais podem ser puladas pelo próprio OCRmyPDF.
3. Quando necessário, cria uma cópia pesquisável, sem alterar o original. Guarda texto original e texto resultante separadamente.
4. Renderiza as páginas **do original** a 150 DPI. Essas imagens ainda não são recortes de parentesco revisados.
5. Registra hash original, seleção, métodos, versões, erros, hashes dos derivados e pendências em `sources/<fonte>/processing/<execução>/manifesto.json`, referenciado no catálogo.

Textos e OCR são sempre não revisados. Nomes, datas e vínculos precisam de conferência visual antes de alimentar a árvore. O comando não cria pessoas, filiações ou citações genealógicas automaticamente. Não altera assinaturas digitais deliberadamente; se a ferramenta recusar o documento, registra a falha.

Use `--manuscrito` para extrair/renderizar sem executar OCR: manuscritos exigem leitura visual e eventualmente HTR autorizado. Use `--refazer` para uma nova execução; se conteúdo e seleção já foram processados com sucesso e os hashes dos derivados conferem, a repetição comum não gera outra revisão. Mudança nas ferramentas pode justificar `--refazer`.

Falhas de leitura ou processamento na execução real são registradas como `falhou`; não são tratadas como sucesso. Derivados parciais podem permanecer catalogados para inspeção. Para esses comandos, `genealogia desfazer` também restaura a reorganização física dos arquivos, recusando sobrescrever mudanças posteriores; não desfaz ações externas.

## Coletar páginas autenticadas

O coletor é um procedimento reutilizável para o objeto `page` do Playwright fornecido pelo navegador conectado. Não inicia outro navegador, não configura autenticação e não coleta senha, cookies, tokens, armazenamento ou respostas de APIs internas. O usuário entra no Edge; se a sessão expirar, a coleta retorna `sessao_expirada` e para. A navegação das páginas pode gerar os registros de acesso normais do serviço.

Crie um arquivo privado `trees/<id>/research/config/coleta-config.json`. Para o FamilySearch:

```json
{"portal":"familysearch","ids":["XXXX-XXX"],"timeoutMs":20000,"maxPaginas":10}
```

Para o Registro Civil:

```json
{"portal":"civil-registry","secoes":["buscas","pedidos","arquivados"],"periodos":"todos","detalhes":true,"maxPaginas":30,"maxDetalhes":100,"timeoutMs":20000}
```

`periodos` pode ser uma lista de anos visíveis no portal. Sem esse campo, a cobertura dos arquivados limita-se ao período selecionado, explicitamente registrado. O coletor lê listas e detalhes existentes; não executa novas buscas, pedidos, pagamentos ou reembolsos. As interações de apresentação são rolagem, expansão temporária de todos os membros da família (restaurada ao terminar), paginação e seleção de período.

Prepare a função reutilizável:

```sh
npm run --silent coleta:preparar -- --config trees/<id>/research/config/coleta-config.json
```

Passe o código impresso ao argumento `code` da ferramenta `browser_run_code`/`browser_run_code_unsafe` do navegador conectado, usando o `page` já disponibilizado. Esse comando **prepara**, mas não executa a navegação. O agente lê o script local; não tenta abrir caminhos WSL pelo processo Windows do navegador. Trabalhe em lotes pequenos para dar atualizações de progresso e respeitar o tempo da ferramenta.

O resultado JSON contém data, escopo solicitado, páginas/detalhes lidos, períodos, paginação e erros. As esperas usam polling temporal para funcionar também em abas em segundo plano. O carregamento de nome/dados vitais/família é conferido antes de aceitar um perfil; filhos anunciados e ainda ausentes impedem aceitar placeholders como dados. Páginas repetidas, limite atingido, controles não reconhecidos e timeout resultam em cobertura incompleta. Mudanças de interface ou idioma podem exigir adaptar os seletores: falhe explicitamente, nunca presuma ausência de pessoas ou pedidos.

Salve **somente o JSON de resultado**, sem o envelope da ferramenta ou código executado, em `research/captures/coleta-resultado.json`. Catalogue com:

```sh
npm run documentos -- --arvore trees/<id> coleta --arquivo trees/<id>/research/captures/coleta-resultado.json
npm run documentos -- --arvore trees/<id> coleta --arquivo trees/<id>/research/captures/coleta-resultado.json --gravar
```

A captura original é preservada por hash em uma fonte própria. Capturas incompletas podem ser catalogadas, mantendo esse estado explícito. Campos reconhecidos geram observações históricas e nomes interpretados podem gerar menções sem identidade na mesma revisão, conforme [o modelo de investigação](modelo-investigacao.md). Isso não atualiza automaticamente pessoas, relações, `data/conciliacao.json` ou o histórico estruturado do Registro Civil: revise e confronte o resultado, depois aplique um plano pelos comandos de genealogia. Conferir uma conta ou alguns perfis não comprova compatibilidade de toda a árvore. Crie as pastas `research/config/` e `research/captures/` antes de salvar novos arquivos operacionais.

Referência técnica: [esperas e navegação do Playwright](https://playwright.dev/docs/api/class-page#page-wait-for-function).

## Conexão do Edge e esperas do MCP

Estar logado no portal não significa que a extensão Playwright autorizou a conexão do agente. Se `browser_tabs` não responde, confira primeiro se o servidor MCP inicializa; depois, se a extensão mostra a tela **Allow & select**. Nessa tela, o usuário deve autorizar a conexão e selecionar a aba pertinente. Uma espera de pareamento não comprova sessão expirada no FamilySearch.

No Codex, a configuração fica em `~/.codex/config.toml`, fora deste repositório. Para Edge com a extensão no perfil `Default`, o comando pode incluir `--extension --browser msedge --profile-dir-name Default`. Use o perfil realmente verificado, não presuma esse nome em outras máquinas. Configure limites explícitos, por exemplo `startup_timeout_sec = 30` e `tool_timeout_sec = 45`, para que falhas não pareçam buscas ainda em execução. Após alterar a configuração, reinicie a conexão MCP no cliente para carregar os novos valores.

A reconexão automática com `PLAYWRIGHT_MCP_EXTENSION_TOKEN` exige autorização explícita do usuário para guardar essa chave: ela concede acesso ao navegador e suas sessões autenticadas. Se autorizada, mantenha-a somente na configuração privada do usuário, com permissões restritas e fora do Git. Não a imprima, não a copie para relatórios e não extraia cookies ou senhas para contornar problemas de pareamento. Sem essa autorização, mantenha a conexão manual. Confirme a recuperação com uma listagem de abas antes de declarar o acesso restaurado.

Quando o Codex roda no WSL e inicia o servidor no Windows por `powershell.exe`, inclua `PLAYWRIGHT_MCP_EXTENSION_TOKEN` também na lista `WSLENV` do ambiente desse servidor, preservando outras entradas existentes. Definir a chave somente no ambiente Linux não a encaminha ao processo Windows. Teste o encaminhamento com um valor fictício, sem imprimir a chave. Logs e capturas automáticas em `.playwright-mcp/` são privados e devem permanecer ignorados pelo Git.

Referências: [MCP no Codex](https://learn.chatgpt.com/docs/extend/mcp?surface=cli) e [conexão pela extensão Playwright](https://playwright.dev/mcp/configuration/browser-extension).

## Lotes retomáveis

`documentos lote` processa por página com checkpoints privados, limite por execução e reutilização por hashes, inclusive após interrupção. Consulte [seleção, retomada e falhas](operacao-harness.md#retomar-lotes-documentais). O comando `pdf` continua disponível para seleções pequenas.

## Transcrever áudios localmente

Prepare uma vez as dependências opcionais e o modelo (download de arquivos públicos; nenhum áudio é enviado):

```sh
npm run setup:audio
npm run setup:audio -- --check
# Opcional: modelo maior, com maior custo de memória e tempo
npm run setup:audio -- --modelo small
```

Usa faster-whisper 1.2.1 em CPU/int8, português e modelo `base` por padrão. PyAV 16.1.0 (fixado por compatibilidade com o motor) fornece decodificação; não exige executável FFmpeg. Dependências ficam em `.venv/`, o modelo no cache local do Hugging Face. A instalação requer rede; o processamento exige modelo já baixado e usa `local_files_only=True`.

```sh
npm run documentos -- --arvore trees/<id> importar
npm run documentos -- --arvore trees/<id> importar --gravar
npm run audio -- --arvore trees/<id> audio --fonte f021
npm run audio -- --arvore trees/<id> audio --fonte f021 --gravar
```

Importação reconhece assinaturas de WAV, MP3, M4A, FLAC, OGG e OPUS até 100 MiB; a decodificação efetiva ainda pode falhar. Fontes de áudio já catalogadas reutilizam o mesmo ID. `--modelo small`, `--idioma pt` e `--refazer` são opcionais. Sem `--gravar`, não carrega modelo, baixa arquivos nem transcreve.

Cada execução grava `sources/<fonte>/audio/<execucao>/{manifest.json,segments.json,transcript.txt}` com histórico e `processamento_audio` na fonte. Preserva o original, os tempos em segundos, configuração, versões do motor, hashes dos arquivos do modelo e derivados. Repetições com mesma configuração/original reutilizam os derivados íntegros; para trocar a versão efetiva do motor/modelo, use `--refazer`. Falhas geram manifesto e saída de erro; repetir permite nova tentativa. Interrupções antes do commit não registram transcrição parcial e exigem reiniciar o áudio inteiro.

A página da fonte exibe texto com tempos e revisão auditiva pendente; o acervo pesquisável indexa os segmentos ao reconstruir o índice. A cobertura é o áudio submetido ao motor com filtro de silêncio (VAD), não garantia de transcrição completa. Áudio sem segmentos não prova ausência de fala. Não há diarização, atribuição automática de pessoas ou confirmação de parentescos. Confira o áudio integral, sobretudo nomes, datas e relações, antes de citar. A revisão auditiva não pode ser declarada como revisão visual. O site conserva a indicação automática; não há editor ou fluxo de aprovação auditiva implementado nesta etapa.
