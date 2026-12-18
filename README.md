# AIdam’s Rib

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="site/public/brand/aidams-rib-horizontal-reversed.svg">
  <img src="site/public/brand/aidams-rib-horizontal.svg" alt="Marca AIdam’s Rib com o símbolo Costela-leque" width="280">
</picture>

[![CI](https://github.com/Exteves/aidamsrib/actions/workflows/ci.yml/badge.svg)](https://github.com/Exteves/aidamsrib/actions/workflows/ci.yml)
[![Licença: uso pessoal e familiar](https://img.shields.io/badge/licen%C3%A7a-uso_pessoal_e_familiar-blue)](LICENSE)
![Plataforma: Ubuntu, Debian, WSL](https://img.shields.io/badge/plataforma-Ubuntu%20%7C%20Debian%20%7C%20WSL-blue)
![Operado por agentes de IA](https://img.shields.io/badge/operado%20por-agentes%20de%20IA-purple)

🌐 **Site do projeto:** [aidamsrib.com](https://aidamsrib.com/)

> ☕ **Curtiu o projeto e quer mandar um incentivo?** Manda um café no Pix `mirandarenan.e@gmail.com`.

**Um harness para investigar genealogias brasileiras com um agente de IA.** Você conversa com o agente; ele entrevista você, lê os documentos da família, propõe a árvore com a evidência de cada vínculo e a mantém organizada, com histórico, no seu computador.

> **Feito para ser usado por agentes de IA.** Você não roda comandos: abre um agente de código (Codex, Claude Code ou similar) nesta pasta e pede, em português, o que quer fazer. O agente segue o [AGENTS.md](AGENTS.md) e as skills do projeto, executa os comandos, mostra o que vai mudar e pede sua confirmação.

**Primeira vez aqui?** Siga o guia de [primeiros passos](docs/getting-started.md). Para ver como fica antes de usar seus dados, peça ao agente "Instale a árvore de exemplo": uma família fictícia em [`examples/familia-exemplo/`](examples/familia-exemplo/).

## O que ele faz

| | |
| --- | --- |
| **Entrevista guiada** | Uma pergunta por vez: quem é a família, o que você já sabe, as origens e migrações contadas e o que você quer descobrir. |
| **[Investigação por pessoa](skills/investigate-person/SKILL.md)** | Pesquisa nomes de nascimento e de casamento em acervos históricos, confronta homônimos e mostra quais pessoas ainda têm lacunas de pesquisa. |
| **[Assistente de investigação](references/research-assistant.md)** | Busca em português, pistas documentais, leitura por linhas, roteiro de revisão, planejamento sincronizado, matriz de DNA, catálogo de acervos e projetos com dossiês privados. |
| **Testes de DNA** | Organiza os testes de cada pessoa por ramo, orienta a transferência autorizada da Genera ao GEDmatch e cria tarefas para investigar possíveis parentes. [Fluxo privado de DNA](references/dna.md) |
| **Lê seus documentos** | Certidões, fotos, PDFs, digitalizações (OCR em português), áudios (transcrição local), árvores GEDCOM e capturas de portais. |
| **Propõe a árvore com evidências** | Cada pessoa e vínculo aponta para documento, página e trecho, com confiança, conflitos e argumentos contrários. Nada entra sem sua aprovação. |
| **Separa fato, relato e hipótese** | Sobrenome igual não é parentesco; OCR não cria vínculos; buscas sem resultado também ficam registradas. |
| **Concilia com o FamilySearch** | Compara perfis e registra divergências, sem alterar o portal sem sua autorização. |
| **Pesquisa por território e época** | Planeja buscas em Registro Civil, registros paroquiais, Hemeroteca e arquivos conforme o lugar e o período de cada ramo. |
| **Site local da árvore** | Visões Landscape e Fan Chart em Three.js, uma página por pessoa, documentos, recortes de evidência e relatórios. |
| **Linha do tempo com mapa** | Mostra, década a década, por onde a família passou, com um botão para reproduzir o percurso. Cada ponto fica na sede atual do município citado no registro, segundo o IBGE, e funciona sem internet. Um nome histórico que não corresponde a um município atual aparece no estado, com contorno tracejado, em vez de ser atribuído a um município pela grafia. |
| **Baralho Até Adão** | Cada perfil exibe uma carta em SVG com ilustração de época, nascimento no topo, profissões, aparência, resumo da vida e conquistas marcados por ícones, o símbolo do sexo e, no rodapé, a data e o local do óbito; um toque vira a carta. **Quanto mais você contar sobre a aparência e a vida da pessoa, mais completa e fiel fica a carta:** a foto antiga em que se vê o cabelo, a certidão que traz a cor e a profissão, a história da tia sobre o bisavô sanfoneiro. Cada detalhe mostra se é documentado, relato ou hipótese, e nada é inventado. As cartas têm o tamanho padrão de cartas colecionáveis (63 × 88 mm, como Pokémon). Peça ao agente para exportar uma carta ou a coleção da árvore, inclusive na versão para gráfica, com sangria. [Ver exemplos fictícios](examples/person-cards/) · [Skill de geração](skills/generate-person-card/SKILL.md) |
| **Histórico e proteção** | Toda gravação é simulada antes, registrada e reversível; backups verificados por restauração, com retenção automática das cópias antigas. |
| **Exporta em GEDCOM** | Leva a árvore validada a outros programas, com fontes e o grau de evidência de cada fato. |
| **Compartilha um artefato** | Gera uma árvore interativa com perfis e referências às fontes, ou a linha do tempo com mapa, prontas para hospedagem no assistente em uso e compartilhamento pelo WhatsApp. [Veja o fluxo](references/artifacts.md). |

## Como funciona

```mermaid
flowchart LR
  U(["Você"]) <-->|conversa em português| A["Agente de IA<br/>(Codex, Claude Code...)"]
  A -->|lê regras e skills| R["AGENTS.md<br/>skills/ · references/"]
  A -->|executa, simula, grava| C["Comandos do harness<br/>npm run ..."]
  C --> T[("trees/sua-árvore/<br/>dados, fontes, histórico")]
  T --> S["Site local<br/>127.0.0.1"]
  S -->|você confere| U
```

Você decide e valida; o agente faz o trabalho e explica cada passo; o harness garante as regras (evidência por afirmação, simulação, histórico) e guarda tudo localmente.

## Começar

1. **Tenha um agente de código com acesso ao terminal**, usando um modelo capaz, em Ubuntu/Debian ou no WSL (Python 3.10+, Node.js 22.23+ e Git).
2. **Crie suas contas nos portais de pesquisa** (veja [Contas necessárias](#contas-necessárias)). A do FamilySearch é obrigatória para começar.
3. **Clone o repositório e abra o agente na pasta.** O Claude Code lê o [CLAUDE.md](CLAUDE.md), que importa o AGENTS.md e expõe as skills; o Codex lê o AGENTS.md diretamente.
4. **Peça:** "Prepare o ambiente deste repositório." A única coisa que você digita é a senha do `sudo`, no terminal, quando o sistema pedir. Prefere não instalar nada no sistema? Peça "Prepare o ambiente com Docker": com o Docker instalado, o agente usa o [setup com Docker](docs/commands.md#preparar-o-ambiente-com-docker), sem `sudo`, e os seus dados continuam só na pasta do projeto.
5. **Opcional:** coloque em [`inbox/`](inbox/LEIA-ME.md) todos os arquivos que você tem sobre a família, do jeito que estiverem, ou peça "Quero enviar meus documentos" para arrastá-los numa página do site.
6. **Peça:** "Quero criar a árvore genealógica da minha família."

### Contas necessárias

| Portal | Situação | Para quê |
| --- | --- | --- |
| [FamilySearch](https://www.familysearch.org) | **Obrigatória para começar** (gratuita) | Registros indexados, imagens de livros paroquiais e civis, busca por texto integral e árvore colaborativa para conciliar com a sua. Muitas imagens só abrem com login. |
| [Registro Civil](https://www.registrocivil.org.br) (Central de Informações do Registro Civil) | **Recomendada** | Localizar e pedir certidões de nascimento, casamento e óbito nos cartórios brasileiros. O cadastro é gratuito; as certidões são pagas. |
| [Transkribus](https://www.transkribus.org) | Opcional | Transcrição de manuscritos antigos difíceis de ler. |
| Outros acervos | Conforme a pesquisa | Arquivos estaduais, diocesanos e nacionais, e portais de outros países quando houver migração. O agente avisa quando um acervo exige cadastro. |

A Hemeroteca Digital Brasileira e boa parte dos catálogos de arquivos podem ser consultados sem conta.

**Você entra nos portais pelo seu próprio navegador.** O agente nunca pede nem guarda senhas: quando precisa consultar um portal, ele prepara a consulta e você faz o login no navegador. O harness não altera nada nesses portais sem sua instrução.

### Do primeiro pedido à árvore

```mermaid
flowchart TD
  E["1. Entrevista inicial<br/>quem é a família, o que você sabe,<br/>origens, objetivo, documentos"] --> D{"Há documentos<br/>em inbox/?"}
  D -- sim --> L["2. Inventário e leitura<br/>OCR, transcrição, extração<br/>de pessoas, datas e lugares"]
  D -- não --> Q["2. Entrevista aprofundada<br/>pais, avós, migrações"]
  L --> P["3. Árvore proposta<br/>geração por geração, com<br/>documento, página e trecho"]
  Q --> P
  P --> V{"Você aprova,<br/>corrige ou deixa<br/>em aberto"}
  V -- aprovado --> G["4. Gravação com histórico<br/>em trees/sua-árvore/"]
  V -- em dúvida --> H["Hipóteses e tarefas<br/>de pesquisa"]
  G --> F["5. Perguntas sobre as lacunas,<br/>FamilySearch e site local"]
  H --> F
```

**A entrevista vem sempre primeiro**, mesmo que você já tenha colocado documentos em `inbox/`: ela diz ao agente quem é a família, o que você quer descobrir e quais documentos ler antes. Com documentos, ela é curta; sem eles, é o caminho principal. Depois, o agente:

1. **Inventaria** os arquivos e identifica o que precisa de OCR ou transcrição.
2. **Lê os documentos:** o texto dos PDFs, as digitalizações por OCR e as gravações por transcrição local. Leituras automáticas, sobretudo de manuscritos, ficam marcadas para sua conferência na imagem.
3. **Confirma a pessoa raiz** confrontando o que você contou com os documentos.
4. **Cria a árvore** em `trees/<identificador>/` e move os arquivos para ela, com os bytes preservados e conferidos.
5. **Extrai pessoas, datas, lugares e vínculos**, cada um com documento, página e trecho.
6. **Apresenta a árvore proposta**, geração por geração, com a evidência e as dúvidas de cada vínculo, e grava só o que você aprovar.
7. **Pergunta o que os documentos não responderam** e deixa as lacunas como tarefas de pesquisa.

## O que pedir

| Você quer... | Peça ao agente, por exemplo |
| --- | --- |
| Preparar tudo | "Prepare o ambiente deste repositório." |
| Começar uma árvore | "Quero criar a árvore genealógica da minha família." |
| Usar documentos que você já tem | Coloque tudo em `inbox/` e peça: "Quero criar a árvore genealógica da minha família. Coloquei meus documentos na pasta inbox." O agente começa pela entrevista e depois lê tudo. |
| Adicionar documentos a uma árvore existente | Arraste os arquivos na página **Enviar documentos** do site (ou coloque-os em `trees/<identificador>/inbox/`) e peça: "Catalogue os documentos novos." |
| Pesquisar | "Investigue os pais do meu bisavô João. Por onde começo?" |
| Comparar com o FamilySearch | "Compare a árvore com o FamilySearch e me mostre as diferenças." |
| Ver a árvore | "Abra o site da árvore." |
| Ver por onde a família passou | "Mostre a linha do tempo da família no mapa." / "Gere o artefato da linha do tempo para eu compartilhar." |
| Proteger o trabalho | "Faça e verifique um backup." / "Apague os backups antigos." |
| Levar a árvore a outro programa | "Exporte a árvore em GEDCOM." (ou "só com o que está documentado") |
| Conhecer o harness sem seus dados | "Instale a árvore de exemplo." |
| Atualizar o formato dos dados | "Confira se a árvore precisa de migração." |
| Entender um problema | "Rode o diagnóstico e me explique o que precisa de atenção." |

Mais exemplos nos [primeiros passos](docs/getting-started.md#5-o-dia-a-dia-o-que-pedir).

**O que continua com você:** responder à entrevista, validar pistas antes que virem parentescos, conferir as imagens dos documentos, autorizar ações em portais e publicações, e digitar senhas (inclusive a do `sudo`) no terminal ou nos próprios sites, nunca na conversa.

**O que o agente garante:** simula antes de gravar, registra cada alteração com histórico reversível, separa fatos documentados de relatos e hipóteses, preserva os originais e mantém tudo no seu computador, fora do Git.

## Onde ficam os seus dados

```mermaid
flowchart LR
  IN["inbox/<br/>caixa de entrada:<br/>arquivos como chegaram"] -->|catalogar| SRC["sources/f001/ ...<br/>fontes catalogadas:<br/>original + OCR + recortes"]
  SRC -->|evidência| DATA["data/*.json<br/>registros oficiais:<br/>pessoas, relações, fontes"]
  DATA --> HIST[".history/<br/>cada revisão,<br/>reversível"]
  DATA --> ARC[".archive/<br/>índice de busca,<br/>reconstruível"]
  DATA --> SITE["site local"]
```

```text
inbox/                     caixa de entrada antes de existir uma árvore
trees/<identificador>/     uma pasta por genealogia, fora do Git
  entrevista.md            relatos da entrevista, com informante e data
  pesquisa.md              plano por ramo, lugar e época, e diário de buscas
  inbox/                   caixa de entrada desta árvore
  sources/<fonte>/         fontes catalogadas: original intacto, OCR, transcrições, recortes
  data/                    registros oficiais em JSON
  research/                planos, capturas e relatórios de trabalho
  .history/                revisões, com conteúdo comprimido por hash
  .archive/                índice de busca e dossiês, reconstruíveis
```

`inbox/` é onde os arquivos **chegam**; `sources/` é onde ficam depois de **catalogados**, cada um com um ID estável (`f001`, `f002`...) que várias pessoas podem citar.

## Privacidade

- Tudo fica no seu computador. `trees/`, `inbox/`, backups e builds do site são ignorados pelo Git e restritos ao seu usuário.
- Nenhum comando publica a árvore; toda genealogia começa com `publicacao_autorizada: false`.
- O agente não pede senhas na conversa e não altera portais externos sem sua instrução.
- Um fork público contém apenas o código. Não versione `trees/`.

## Estado atual e limites

- **Escopo:** genealogias **brasileiras**, incluindo origens e migrações no exterior ligadas a elas. Outros países ainda não têm referências próprias.
- **Plataforma:** Ubuntu/Debian ou WSL. macOS e Windows nativo não são suportados pela preparação automática.
- **Leitura automática:** OCR e transcrição de áudio são locais e ficam sempre como "não revisados"; manuscritos antigos exigem sua conferência e, às vezes, ferramentas especializadas como o Transkribus.
- **Portais:** a coleta no FamilySearch e no Registro Civil usa o seu navegador autenticado; o harness não faz login nem altera dados nesses portais.
- **Uso local:** não há hospedagem, contas de usuário nem sincronização em nuvem.

## Documentação

| Para | Leia |
| --- | --- |
| Começar do zero | [Primeiros passos](docs/getting-started.md) |
| Saber as regras que o agente segue | [AGENTS.md](AGENTS.md) e as skills: [criar árvore](skills/create-family-tree/SKILL.md), [adicionar membros](skills/add-family-members/SKILL.md), [conciliar com o FamilySearch](skills/reconcile-familysearch/SKILL.md) |
| Pesquisar no Brasil | [Investigação genealógica brasileira](references/genealogia-brasileira.md) |
| Ler documentos | [Protocolo documental](references/leitura-documental.md) e [automação documental](references/automacao-documental.md) |
| Organizar a investigação | [Modelo de investigação](references/modelo-investigacao.md) e [fluxo de investigação](references/fluxo-investigacao.md) |
| Proteger o acervo | [Backup, avaliações e comparação](references/protecao-avaliacao-comparacao.md) |
| Consultar os comandos | [Referência de comandos](docs/commands.md) |
| Conhecer o formato dos dados | [Esquemas JSON](schemas/) e a [árvore de exemplo](examples/familia-exemplo/) |

## Desenvolvimento

Os testes usam apenas dados sintéticos:

```sh
npm test            # harness (Python e coletores)
npm run lint        # ruff (Python) e ESLint (site)
npm run site:test   # site
npm run site:build  # build do site com as árvores locais
AIDAMS_TREES_DIR=$PWD/examples npm run site:build  # build só com a árvore de exemplo
npm run exemplo -- gerar   # regenera examples/familia-exemplo/ a partir de scripts/exemplo.py
```

O [CI](.github/workflows/ci.yml) roda a trava de privacidade, os testes, o lint e o build do site com a árvore de exemplo a cada push. O `npm run setup` instala um hook `pre-commit` que bloqueia arquivos de `trees/`, `inbox/`, backups e credenciais (`npm run guarda -- --instalar-hook` para instalar à parte).

Ao alterar skills, siga o [protocolo de avaliações](references/protecao-avaliacao-comparacao.md): o agente prepara os cenários sintéticos, uma sessão independente responde e o corretor confere as decisões. O CI confere a estrutura dos casos e testa o corretor, sem depender de chaves de API.

O formato dos dados tem versão (`formato_dados` em `data/arvore.json`). Mudanças de formato entram como uma nova etapa em [`scripts/migracoes.py`](scripts/migracoes.py), com detecção, aplicação e teste; o `doctor` avisa quando uma árvore precisa de `npm run migrar`.

## Licença

O código e a documentação deste repositório estão sob a [licença de uso pessoal e familiar](LICENSE). Ela não abrange as genealogias em `trees/`, que contêm dados pessoais, documentos e direitos de terceiros e não são versionadas. Componentes de terceiros mantêm suas próprias licenças: a skill `frontend-design` (Apache-2.0, em `site/.agents/skills/frontend-design/LICENSE.txt`) e a fonte Source Sans 3 (SIL OFL 1.1, em `site/public/fonts/source-sans-3-OFL.txt`). A genealogia de `examples/familia-exemplo/` é fictícia e segue a licença de uso pessoal e familiar.

## Marcas

“Até Adão” é o nome do baralho de cartas ilustradas do AIdam’s Rib e marca de Renan, seu titular. A licença do código não concede uso do nome “Até Adão”, do nome AIdam’s Rib nem dos símbolos, exceto para identificar este projeto.

## Central de investigação

Na árvore local, abra **Investigação** para consultar as oportunidades, os testes de DNA, os contatos, a cobertura documental, os lugares e o livro da família. O [guia da central](references/research-center.md) explica como configurar revisões periódicas e guardar o histórico privado.

Na central, explore também **Hipóteses**, **Colaterais**, **Identidades**, **Jornais e imigração**, **Colaboração** e o álbum **Até Adão**. O [guia das ferramentas](references/investigation-tools.md) explica como cruzar correspondências de DNA, proteger cópias com GnuPG e receber respostas familiares offline.

O **Início** de cada genealogia mostra a próxima ação, mudanças por ramo, prazos e integridade do acervo. A [mesa de pesquisa](references/workbench.md) reúne a revisão por fonte, as famílias em estudo, as decisões, os livros históricos, o mapa por ano e os protocolos. Na **Árvore**, alterne a perspectiva de filiação nos dois gráficos.
