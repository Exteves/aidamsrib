# Referência de comandos

Os comandos abaixo são executados pelo agente de IA, que os escolhe conforme o pedido do usuário, simula antes de gravar e relata o resultado. Esta página serve para conferência, para depurar o harness e para uso avançado; no dia a dia, ninguém precisa rodá-los à mão. Comece pelo [README](../README.md) e pelos [primeiros passos](getting-started.md).

Todos os comandos rodam na raiz do repositório. Sem `--gravar`, os que alteram dados apenas simulam.

## Caixa de entrada inicial

```sh
npm run entrada -- inventario                                 # o que há em inbox/ na raiz (somente leitura)
npm run entrada -- transferir --arvore trees/<id> [--gravar]  # mover para a genealogia criada
npm run next-steps                                            # próximos passos conforme o estado do repositório
npm run criar -- --arvore trees/<id> --titulo '…' --raiz '…' [--informante '…'] [--escopo '…'] [--gravar]  # criar a genealogia após a entrevista
```

Com o site local aberto (`npm run site:dev`), a página **Enviar documentos** recebe arquivos e pastas arrastados: `/inbox/` grava na caixa de entrada inicial e `/trees/<id>/inbox/` na de cada genealogia. Ela só aceita pedidos deste computador feitos pela própria página, preserva nomes e subpastas, grava com permissões restritas e nunca substitui um arquivo existente (conteúdo igual é informado como duplicado; diferente, como conflito). Na cópia estática (`site:build`), a página avisa que o envio está indisponível.

Detalhes em [automação documental](../references/automacao-documental.md#caixa-de-entrada-inicial).

## Preparar o ambiente documental

No terminal Ubuntu/Debian, incluindo WSL, execute na raiz do repositório:

```sh
npm run setup
```

O comando detecta as ferramentas disponíveis, atualiza o índice do APT e instala os pacotes que faltarem: `poppler-utils`, `tesseract-ocr`, `tesseract-ocr-por`, `tesseract-ocr-osd` e `ocrmypdf`, com suas dependências do sistema. Ao final, verifica os executáveis, suas versões e os idiomas `por` e `osd`. Pode solicitar sua senha do `sudo` no terminal; o harness não a coleta nem armazena. Falhas na instalação ou na verificação retornam erro.

```sh
npm run setup -- --dry-run  # mostrar o plano, sem instalar ou acessar a rede
npm run setup:check        # verificar ferramentas e idiomas, sem instalar
```

Pode repetir a preparação; se as ferramentas e idiomas estiverem disponíveis, somente confere seu funcionamento. Não executa atualização geral do sistema. A instalação automática usa os repositórios APT já configurados e requer rede e privilégios administrativos. No Windows, execute dentro do WSL. Outros sistemas recebem uma mensagem de plataforma não suportada quando precisam instalar pacotes.

O comando requer Python 3 e, para o atalho acima, Node.js/npm disponíveis. Também pode ser executado diretamente com `python3 scripts/preparar_ambiente.py`. As dependências do site compartilhado são gerenciadas em `site/package.json`; este comando prepara as ferramentas documentais compartilhadas.

## Preparar o ambiente com Docker

Alternativa ao `npm run setup` para quem prefere não instalar as ferramentas no sistema. Só é preciso o Docker com o Compose; não pede `sudo`. A imagem traz o Node.js, o Python, o Poppler, o Tesseract com os idiomas `por` e `osd` e o OCRmyPDF. Na raiz do repositório:

```sh
docker compose up --build   # constrói a imagem e abre o site em http://127.0.0.1:4321/
docker compose exec aidams npm run setup:check
docker compose exec aidams npm run documentos -- --arvore trees/<id> importar
docker compose run --rm aidams npm test   # um comando avulso, com o site parado
docker compose down
```

- **Os dados não entram na imagem.** O repositório é montado em `/workspace`, então `trees/` e `inbox/` continuam só nesta pasta do seu computador. A imagem é construída só a partir de `docker/`, sem copiar o repositório.
- **Dependências ficam em volumes.** Na primeira execução, o contêiner instala as dependências do site e o Python dos relatórios em volumes do Docker, sem mexer no `site/node_modules/` nem na `.venv/` do seu computador. Depois de mudanças no `site/package-lock.json`, ele reinstala sozinho. `docker compose down -v` apaga esses volumes.
- **O site só abre neste computador.** A porta fica presa a `127.0.0.1`. As páginas **Enviar documentos** e **Aprovar hipóteses** reconhecem o contêiner (`AIDAMS_CONTAINER=1`) e aceitam só pedidos que cheguem pela ponte do Docker com o endereço `127.0.0.1` ou `localhost`. Pare o site local (`npm run site:dev`) antes, porque os dois usam a porta 4321.
- **Arquivos com o seu usuário.** O usuário do contêiner usa o UID e o GID 1000. Se `id -u` ou `id -g` der outro número, construa com `AIDAMS_UID=$(id -u) AIDAMS_GID=$(id -g) docker compose build`, para que os arquivos gravados em `trees/` continuem sendo seus.
- **Áudio.** A transcrição continua opcional: `docker compose exec aidams npm run setup:audio`. O modelo fica no volume de cache.
- **Commits.** O hook de privacidade roda `python3` no computador que faz o commit. Com Git e Python no seu sistema, faça os commits fora do contêiner, como de costume.

## Trabalhar com genealogias

Importe a pasta de entrada e processe PDFs com simulação por padrão:

```sh
npm run documentos -- --arvore trees/<id> importar
npm run documentos -- --arvore trees/<id> importar --gravar
npm run documentos -- --arvore trees/<id> pdf --fonte f002 --paginas 1-3 --gravar
```

Os originais são preservados por hash; OCR e imagens ficam separados e aguardam revisão visual. Para FamilySearch e Registro Civil, `npm run coleta:preparar -- --config <arquivo.json>` prepara o procedimento a executar no navegador autenticado conectado. Não realiza login nem alterações nos portais. Comandos, cobertura e limites em [automação documental e coleta](../references/automacao-documental.md).

- [Regras do repositório](../AGENTS.md) e [skills locais](../skills/).
- [Validação, conciliação e revisões](../references/ferramentas-genealogia.md).
- [Leitura documental e recortes](../references/leitura-documental.md).
- `npm test`: testes do harness e coletores com dados sintéticos, incluindo extração/renderização/OCR reais quando as ferramentas estiverem disponíveis.

Exporte para GEDCOM 5.5.1 e mantenha o formato dos dados em dia:

```sh
npm run gedcom -- --arvore trees/<id>                          # research/exports/<id>.ged
npm run gedcom -- --arvore trees/<id> --evidencia documentado  # só fatos documentados
npm run migrar -- --arvore trees/<id>                          # simula as migrações pendentes
npm run migrar -- --arvore trees/<id> --gravar
npm run exemplo -- instalar                                    # copia a árvore fictícia para trees/
```

O GEDCOM leva fontes (com localizador) e uma nota de evidência em cada fato; relatos e hipóteses podem ser omitidos com `--evidencia`. Pessoas sempre entram, porque os vínculos apontam para elas. Sem papel de pai/mãe registrado, `HUSB`/`WIFE` indicam só a posição, com nota. `migrar` aplica, em ordem, as etapas que ainda faltam (pastas, histórico, armazenamento) e registra `formato_dados` em `data/arvore.json`; recusa dados de um formato mais novo que o harness.

Documentos entram em `trees/<id>/inbox/`. Dados familiares, fontes e históricos privados ficam fora do Git. A criação local do site não autoriza sua publicação.

## Backup, avaliações e comparação de capturas

Use `npm run backup`, `npm run avaliar` e `npm run capturas:comparar`. Os procedimentos, exemplos e limites estão no [protocolo de proteção e avaliação](../references/protecao-avaliacao-comparacao.md). Backups locais e respostas ficam fora do Git; `npm run backup -- limpar` remove cópias antigas conforme a retenção (simula sem `--gravar`).

## Investigações e revisão por afirmação

`npm run pesquisa -- --arvore trees/<id> iniciar` prepara a fila e revisões documentais em simulação; acrescente `--gravar` para registrar com histórico. `relatorio` lista contagens da fila e pendências documentais. A comparação de capturas do FamilySearch agora identifica mudanças por campo. Veja o [fluxo completo e os esquemas](../references/fluxo-investigacao.md).

## Operar e diagnosticar

Consulte os quatro [relatórios analíticos](../references/relatorios-analiticos.md) no menu **Relatórios** de cada genealogia: lacunas, cronologia/conflitos, cobertura das evidências e distribuição geográfica. A página alterna ascendência registrada e árvore inteira, com fontes e perfis contextualizados. `npm run setup` inclui pandas em `.venv/`; `npm run setup:analysis` prepara somente essa camada. Execute `npm run reports -- --arvore trees/<id> gerar` para simular e acrescente `--gravar` para salvar os derivados privados. JSON e documentos oficiais permanecem preservados.

A [camada de investigação](../references/modelo-investigacao.md) separa menções sem identidade, observações de portais, eventos com participantes e lugares históricos. As conclusões continuam nos registros oficiais; capturas não criam parentescos.

```sh
npm run investigacao -- --arvore trees/<id> iniciar --resumo
npm run investigacao -- --arvore trees/<id> iniciar --resumo --gravar
npm run investigacao -- --arvore trees/<id> extrair --todas --resumo --gravar
npm run pesquisa -- --arvore trees/<id> planejar --gravar
npm run pesquisa -- --arvore trees/<id> fila --limite 10
```

Simule a extração e o planejamento sem `--gravar` antes de gravar. Novos planos, configurações e relatórios operacionais ficam na pasta privada `research/`. Para separar artefatos antigos de `data/`, use `npm run storage -- --arvore trees/<id> organizar`, confira a simulação e acrescente `--gravar`. Originais citados e registros vigentes permanecem preservados. Consulte o guia para esquemas, reversão, cobertura e critérios de encerramento das pesquisas.

Prepare um acervo pesquisável por trechos, com SQLite FTS5 e dossiês de contexto privados:

```sh
npm run acervo -- --arvore trees/<id> preparar
npm run acervo -- --arvore trees/<id> preparar --gravar
npm run acervo -- --arvore trees/<id> buscar "nome ou expressão" --limite 5
npm run acervo -- --arvore trees/<id> contexto --pessoa p001
```

JSONL, índice e dossiês ficam em `.archive/`, ignorada pelo Git e reconstruível. Originais e JSON oficiais são preservados; OCR e hipóteses não viram fatos automaticamente. Consulte [formatos, cobertura, consultas e limites](../references/acervo-pesquisavel.md).

- `npm run doctor`: diagnóstico das árvores, ferramentas, integridade, formato dos dados, pendências, backup verificado e backups acumulados.
- `npm run guarda`: confere se o commit preparado contém dados privados (`--todos` para todo o repositório; `--instalar-hook` para o hook `pre-commit`).
- `npm run lint`: ruff e ESLint.
- `npm run esquemas -- --arvore trees/<id>`: confere os arquivos de `data/` com os [esquemas](../schemas/); `genealogia validar` faz isso e confere também as referências entre arquivos.
- `npm run revisar -- --arvore trees/<id> listar`: revisões documentais; `guiar` prepara um plano com perguntas sequenciais.
- `npm run propostas -- --arvore trees/<id> listar`: propostas da página **Aprovar hipóteses**; `aprovar` e `recusar` (com `--id` e `--gravar`) registram a decisão do usuário, e `validar` confere o formato. Veja as [propostas](../references/ferramentas-genealogia.md#propostas-para-o-usuário-aprovar).
- `npm run alertas -- --arvore trees/<id>`: triagem de cronologias e possíveis duplicatas, sem correções automáticas.
- `npm run documentos -- --arvore trees/<id> lote --gravar`: processar PDFs por página, com limite e retomada. Simule sem `--gravar`.

Consulte [comandos, parâmetros e limites](../references/operacao-harness.md).

## Site compartilhado

Existe uma única aplicação Astro com Three.js em `site/`. Dados e documentos permanecem separados em `trees/<id>/{data,sources,inbox}`. Cada `data/arvore.json` declara `id` (igual à pasta), `titulo` e `raiz`; novas genealogias aparecem automaticamente no catálogo após reiniciar o desenvolvimento ou gerar o build.

```sh
npm run site:install
npm run site:dev
npm run site:test
npm run site:build
npm run site:preview
```

A página inicial permite escolher a genealogia. Perfis usam `/trees/<id>/people/<pessoa>/`; fontes, recortes, tarefas e Registro Civil mantêm o mesmo contexto. O build contém dados familiares privados: não publique sem autorização. Originais, recortes e a página Enviar documentos são servidos localmente pelos middlewares do site no desenvolvimento e na prévia, sem cópias em `public/` ou `dist/`. A prévia (`npm run site:preview`, depois de `site:build`) usa `site/scripts/preview.mjs`, porque o `astro preview` do Astro 7 descarta os plugins do projeto. Não há instalação de hospedagem ou autenticação.

A **Linha do tempo** (`/trees/<id>/timeline/`) mostra, década a década, os lugares dos eventos datados em um mapa offline, com botão de reproduzir. O mesmo gerador exporta um HTML único para compartilhar:

```sh
python3 scripts/timeline_map.py --arvore trees/<id>
npm run artefato -- linha-do-tempo --arvore trees/<id> --toda-arvore
npm run artefato -- linha-do-tempo --arvore trees/<id> --ramo p001 --gravar
```

O primeiro comando resume décadas, lugares e eventos fora do mapa sem gravar nada. As regras de posição estão em [Linha do tempo com mapa](../references/artifacts.md#linha-do-tempo-com-mapa).

## Nomes das pastas

As pastas do projeto usam inglês: `trees/`, `data/`, `sources/`, `inbox/`, `.history/`, `.archive/` e `evaluations/`. As skills ficam em `skills/{create-family-tree,add-family-members,reconcile-familysearch}/`. Nomes próprios, arquivos e campos dos JSON são preservados.

Para migrar um acervo restaurado no layout anterior, primeiro faça e verifique seu backup. Execute `python3 scripts/migrate_directories.py --arvore <pasta>` para simular e acrescente `--gravar` para aplicar. O comando recusa colisões e revisões pendentes, registra as alterações e confere os hashes dos documentos e snapshots preservados. Depois mova a genealogia para `trees/<id>/` e reconstrua o índice com `npm run acervo -- --arvore trees/<id> preparar --gravar`. Backups antigos continuam com seus nomes e conteúdos originais. Referências históricas em documentos são resolvidas sem reescrever evidências.

## Áudios

Transcrição local opcional: `npm run setup:audio` instala faster-whisper e baixa o modelo `base`; `npm run setup:audio -- --check` verifica disponibilidade. Execute `npm run audio -- --arvore trees/<id> audio --fonte <id>` para simular e acrescente `--gravar` para transcrever. O original é preservado; texto e segmentos com tempos ficam vinculados à fonte, com revisão auditiva pendente. Consulte o [fluxo de áudio](../references/automacao-documental.md#transcrever-áudios-localmente).
