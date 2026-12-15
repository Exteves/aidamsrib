# Primeiros passos

Este harness é **operado por um agente de IA**. Você não precisa saber programar nem decorar comandos: abre um agente de código (Codex, Claude Code ou similar) na pasta do repositório, descreve em português o que quer e acompanha o resultado. O agente lê as regras do [AGENTS.md](../AGENTS.md) e as skills do projeto, executa os comandos, mostra o que vai mudar e pede sua confirmação antes de gravar.

Os comandos existem para o agente usar. Eles aparecem apenas na [referência](#9-referência-de-comandos) no fim deste guia, para conferência ou uso avançado.

Tudo fica no seu computador. Nada é publicado, e as pastas das genealogias ficam fora do Git.

## 1. O que você precisa

- **Um agente de código com acesso ao terminal**, como Codex ou Claude Code, usando um modelo capaz. É ele quem faz o trabalho.
- **Um computador com Ubuntu ou Debian.** No Windows, use o [WSL](https://learn.microsoft.com/windows/wsl/install) com Ubuntu.
- Python 3.10+, Node.js 22.23+ e Git. Se faltar algo, o agente avisa e explica como instalar.
- **Uma conta no [FamilySearch](https://www.familysearch.org)**, obrigatória para começar. É gratuita e dá acesso a registros indexados, imagens de livros paroquiais e civis (muitas só abrem com login), busca por texto integral e à árvore colaborativa que o agente compara com a sua.
- **Uma conta no [Registro Civil](https://www.registrocivil.org.br)**, recomendada. É onde se localizam e pedem certidões dos cartórios brasileiros; o cadastro é gratuito e as certidões são pagas.
- Outras contas conforme a pesquisa: o [Transkribus](https://www.transkribus.org), para manuscritos difíceis, e acervos de arquivos estaduais, diocesanos ou de outros países. O agente avisa quando um acervo exige cadastro. A Hemeroteca Digital Brasileira não exige conta.

Você faz login nos portais **no seu próprio navegador**. O agente nunca pede nem guarda senhas; ele prepara as consultas e você entra com a sua conta.

No WSL, mantenha o repositório no sistema de arquivos do Linux (por exemplo, `~/genealogia`), não em `/mnt/c/...`. Ali as permissões privadas não funcionam e tudo fica bem mais lento.

## 2. Preparar o ambiente

Baixe o repositório (`git clone <url-do-repositório> genealogia`), abra o agente nessa pasta e peça:

> Prepare o ambiente deste repositório.

> **Usando o Claude Code?** O `CLAUDE.md` do repositório importa o `AGENTS.md`, e as skills aparecem em `.claude/skills/`; não é preciso nenhum pedido especial.

O agente simula a instalação, mostra o que falta e instala as ferramentas de PDF e OCR em português, o ambiente Python dos relatórios e as dependências do site.

**A única coisa que só você pode fazer é digitar a senha do `sudo`**, quando o sistema pedir, diretamente no terminal. O agente nunca pede essa senha na conversa, e o harness não a guarda. Se o agente não tiver um terminal interativo, ele indica o comando para você rodar e depois confere o resultado.

> **Prefere Docker?** Com o Docker Desktop (ou o Docker Engine com o Compose) instalado, peça "Prepare o ambiente com Docker." Nada é instalado no sistema e não há senha do `sudo`. O agente sobe um contêiner com todas as ferramentas e o site em `http://127.0.0.1:4321/`. As árvores continuam na pasta do projeto, no seu computador. Detalhes em [Preparar o ambiente com Docker](commands.md#preparar-o-ambiente-com-docker).

No fim, o agente mostra os **próximos passos**, conforme o estado do repositório. Para revê-los depois, pergunte "Quais são os próximos passos?".

## 3. Privacidade

- Cada genealogia fica em `trees/<identificador>/`. Essa pasta é **ignorada pelo Git**: seus dados não entram em commits nem vão para o GitHub.
- Se você fizer um fork público, ele contém apenas o código. Não peça ao agente para versionar `trees/`.
- Toda árvore começa com `publicacao_autorizada: false`. Ver o site localmente não o publica.
- Os backups ficam em `.backups/`, também fora do Git e restrita ao seu usuário.

## 4. Sua primeira árvore

> **Quer ver antes como fica?** Peça "Instale a árvore de exemplo". O agente copia uma família fictícia para `trees/familia-exemplo/` e você navega pelo site sem usar dados reais.

Toda árvore começa por uma **entrevista inicial** com o agente, curta quando você já tem documentos. Ela diz ao agente quem é a família, o que você já sabe, o que quer descobrir e quais documentos ler primeiro. Os documentos, quando houver, entram em seguida e são confrontados com o que você contou.

Ao fim da entrevista, o agente pergunta se você quer gerar uma **árvore interativa para compartilhar com familiares**. Esse artefato é uma versão resumida, com o diagrama, os perfis e as referências às fontes do recorte. O site local reúne também os documentos originais, recortes de evidências, tarefas e relatórios. Se quiser o artefato, você poderá escolher o recorte e confirmar a geração quando a árvore estiver pronta. [Como funciona o artefato](../references/artifacts.md)

### 4.1. Com documentos (o caminho mais simples)

Antes de abrir o agente, reúna **tudo o que você tem sobre a família** e coloque na pasta `inbox/` da raiz do repositório, do jeito que estiver:

- certidões de nascimento, casamento e óbito, inclusive as de inteiro teor;
- documentos de identidade, carteiras de trabalho, passaportes, títulos de eleitor;
- fotos (escaneie também o verso, se houver anotações), santinhos, convites e cartas;
- PDFs baixados de cartórios, arquivos, jornais ou do FamilySearch;
- gravações de conversas com parentes (`.m4a`, `.mp3`, `.ogg`...);
- árvores exportadas de outros sites (GEDCOM, `.ged`) e anotações suas.

Pode usar subpastas e manter os nomes originais; não precisa renomear nem organizar nada. Se preferir não mexer em pastas, peça ao agente **"Quero enviar meus documentos"**: ele abre o site local na página **Enviar documentos**, onde você arrasta os arquivos ou pastas para o navegador. Depois, peça ao agente:

> Quero criar a árvore genealógica da minha família. Coloquei meus documentos na pasta inbox.

O que acontece a seguir:

1. **Entrevista inicial.** Uma pergunta por vez: quem é você e qual sua relação com a pessoa raiz, o que quer descobrir, o que sabe de pais e avós, as origens e migrações contadas na família e quais documentos ainda estão com outros parentes. Com documentos, são poucas perguntas.
2. **Inventário.** O agente conta os arquivos por tipo e avisa o que precisa de OCR, o que é áudio para transcrever, o que está duplicado e o que ele não reconhece.
3. **Leitura inicial.** Ele lê primeiro os documentos ligados ao que você contou, para descobrir quem aparece, quando e onde.
4. **A pessoa raiz.** Ele confronta a pessoa raiz da entrevista com os documentos, mostra a evidência e pede sua confirmação, junto com um nome para a árvore.
5. **Organização.** A árvore é criada em `trees/<identificador>/` e os arquivos são movidos para ela, com os bytes conferidos. Cada documento recebe um código (`f001`, `f002`...).
6. **Leitura completa.** PDFs sem texto passam por OCR, áudios são transcritos, e o agente extrai pessoas, datas, lugares e vínculos, sempre anotando documento, página e trecho.
7. **A proposta.** Geração por geração, ele mostra quem seriam os pais, avós e outros parentes, com a evidência de cada vínculo, o grau de confiança, os conflitos com o que você contou e as dúvidas, como homônimos, grafias diferentes ou idades que não batem. **Você aprova, corrige ou deixa em aberto.**
8. **Gravação.** Só o que você aprovou entra na árvore. O resto vira hipótese ou tarefa de pesquisa.
9. **Perguntas finais.** O agente volta à entrevista para o que os documentos não responderam e que importa para o seu objetivo.

Com muitos documentos, isso pode levar mais de uma sessão; o agente registra onde parou. Leituras automáticas, principalmente de letra manuscrita, ficam marcadas como **não revisadas** até você conferir a imagem. Nenhum parentesco é criado só por OCR ou por um sobrenome igual.

A pasta `inbox/` da raiz é ignorada pelo Git. Depois que a árvore existir, novos documentos vão para `trees/<identificador>/inbox/` (seção 5).

### 4.2. Sem documentos: só a entrevista

Se você ainda não tem documentos, a entrevista inicial se aprofunda e a árvore nasce da conversa. Reserve de 20 a 40 minutos; você pode parar e continuar depois. Quando os documentos aparecerem, coloque-os na caixa de entrada da árvore e peça para catalogá-los (seção 5).

#### Antes de começar

Não é preciso ter nada pronto, mas a entrevista rende mais se você tiver por perto:

- nomes completos (de solteira e de casada, apelidos) de você, seus pais e avós;
- datas e cidades aproximadas de nascimentos, casamentos e óbitos ("por volta de 1950, no interior da Bahia" já ajuda);
- documentos de casa: certidões, carteiras de identidade e de trabalho, passaportes, fotos com anotações no verso, convites e santinhos;
- o que a família conta sobre origens e migrações, e quem contou.

Pense também no **objetivo**: descobrir os pais de um bisavô, confirmar uma origem estrangeira, montar a ascendência completa ou reunir os descendentes de um casal.

#### Peça ao agente

Com suas palavras. Por exemplo:

> Quero criar a árvore genealógica da minha família, começando por mim.

> Quero montar a árvore da minha avó materna, Maria José da Silva, nascida por volta de 1938 em Feira de Santana.

> Minha família diz que viemos de Portugal. Quero investigar se isso é verdade, começando pelo meu pai.

O agente segue a skill [Criar árvore genealógica](../skills/create-family-tree/SKILL.md).

#### A entrevista

O agente faz **uma pergunta por mensagem** e escolhe a próxima conforme sua resposta. Em geral ele percorre:

1. **A pessoa raiz:** quem é o ponto de partida da árvore (você ou outro familiar).
2. **A família próxima:** nomes, variantes, datas e lugares dos pais, cônjuges e avós.
3. **Documentos disponíveis:** o que você tem em casa ou já encontrou na internet.
4. **Origens e migrações:** de onde a família teria vindo, quando, por quais lugares passou e quem contou essa história.
5. **Objetivo e alcance:** linha direta, colaterais, ascendência ou descendência.

Dicas:

- "Não sei" e "acho que..." são respostas válidas. O agente registra o grau de certeza; não invente para preencher.
- Diga de onde vem cada informação: lembrança sua, relato de um parente ou documento. Isso entra no registro.
- Se você adiantar várias informações de uma vez, o agente aproveita tudo e não repete a pergunta.
- Para parar, diga que quer continuar depois. A entrevista fica salva em `entrevista.md`.

### 4.3. O que o agente cria

Nos dois caminhos, o agente confirma a pessoa raiz e um **identificador** para a árvore, em minúsculas e com hífens (por exemplo, `familia-silva-feira-de-santana`), e cria `trees/<identificador>/`:

```text
trees/<identificador>/
  entrevista.md   relatos da entrevista, com informante e data
  pesquisa.md     plano de pesquisa por ramo, lugar e época, e diário de buscas
  data/           registros oficiais: pessoas, relações, fontes, conciliação...
  inbox/         sua caixa de entrada de documentos (começa vazia)
  sources/        documentos catalogados, um por ID (f001, f002...)
  research/       planos, capturas e relatórios de trabalho
```

O que vem de um documento entra com a citação exata (documento, página, trecho). O que vem da entrevista entra como **relato**, não como fato documentado; os documentos é que vão confirmar, corrigir ou contradizer cada informação.

### 4.4. Conferir o resultado

Peça:

> Valide a árvore e abra o site para eu ver.

O agente confere a consistência dos dados e inicia o site local; abra o endereço que ele indicar (normalmente `http://127.0.0.1:4321/`). Confira se a pessoa raiz, os pais e os avós aparecem nas visões Landscape e Fan Chart e se cada perfil mostra de onde veio cada informação.

Algo errado? Diga ao agente o que corrigir ("O nome da minha avó é Maria José, não Maria Josefa"). Ele altera com histórico, e a alteração pode ser desfeita.

### 4.5. E depois?

> Faça o primeiro backup da árvore.

> Quais documentos posso buscar para confirmar o nascimento do meu avô?

## 5. O dia a dia: o que pedir

| Você quer... | Peça ao agente, por exemplo |
| --- | --- |
| Adicionar documentos | Arraste os arquivos na página **Enviar documentos** do site (ou coloque-os em `trees/<identificador>/inbox/`) e peça: "Catalogue os documentos novos da pasta inbox." |
| Confirmar o que os documentos provam | "Quero aprovar as hipóteses." Na página **Aprovar hipóteses** do site, cada proposta mostra o que muda, as evidências e os argumentos a favor e contra; você aprova ou recusa uma a uma. |
| Ler um documento | "Leia a certidão f003 e me diga o que ela traz sobre os pais do meu avô." |
| Transcrever uma gravação | "Transcreva o áudio da entrevista com minha tia." |
| Pesquisar um antepassado | "Investigue os pais do meu bisavô João. Por onde começo?" |
| Ampliar a árvore | "Adicione os irmãos da minha avó que aparecem nos documentos." |
| Comparar com o FamilySearch | "Compare a árvore com os perfis do FamilySearch e me mostre as diferenças." |
| Buscar nos documentos | "Procure 'Feira de Santana' em todos os documentos." |
| Ver as pendências | "Quais são as tarefas abertas e o que está esperando revisão?" |
| Ver a árvore | "Abra o site da árvore." |
| Proteger o trabalho | "Faça e verifique um backup." |
| Liberar espaço de backups | "Apague os backups antigos." O agente mostra o que fica (os recentes, um por mês e o último verificado) antes de apagar. |
| Levar a árvore a outro programa | "Exporte a árvore em GEDCOM." Para levar só o que tem prova: "só com o que está documentado". |
| Ver um exemplo pronto | "Instale a árvore de exemplo." Uma família fictícia aparece no site; apague-a quando quiser. |
| Desfazer algo | "Desfaça a última alteração." |
| Escrever a um cartório ou arquivo | "Prepare um pedido de certidão de inteiro teor do casamento dos meus bisavós." |
| Entender um problema | "Rode o diagnóstico e me explique o que precisa de atenção." |

Para pesquisar e incorporar novos parentes, o agente segue a skill [Adicionar membros](../skills/add-family-members/SKILL.md); para o FamilySearch, a skill [Conciliar com o FamilySearch](../skills/reconcile-familysearch/SKILL.md).

## 6. Seu papel

O agente faz o trabalho pesado, mas algumas decisões são sempre suas:

- **Responder e validar.** Antes de incorporar uma pessoa ou um parentesco novo, o agente apresenta as pistas, com argumentos a favor e contra, para você aprovar. Quando um documento confirma uma hipótese, a proposta aparece na página **Aprovar hipóteses**: aprovar grava a mudança com histórico, e recusar não altera nada.
- **Conferir imagens.** OCR e transcrições automáticas ficam marcados como **não revisados** até você conferir a leitura no documento.
- **Autorizar ações externas.** O agente não altera nada no FamilySearch nem envia e-mails ou pedidos sem sua instrução. Ele prepara os textos para você enviar.
- **Publicar.** Nada é publicado sem autorização explícita.
- **Senhas.** Logins, senhas e o `sudo` são digitados por você nos próprios sites ou no terminal, nunca na conversa.

## 7. O que o agente garante

- **Simulação primeiro.** Toda alteração é mostrada antes de ser gravada.
- **Tudo tem histórico.** Cada gravação vira uma revisão e pode ser desfeita.
- **Fatos, relatos e hipóteses ficam separados.** Cada afirmação tem um estado (`documentado`, `relato`, `hipotese`) e aponta para a fonte que a sustenta. Sobrenome igual não é parentesco.
- **Documentos são preservados.** Os originais nunca são alterados; um mesmo documento pode sustentar afirmações sobre várias pessoas sem ser copiado.
- **Buscas sem resultado também contam.** O agente registra onde procurou, o que cobriu e o que não encontrou, para não repetir buscas.

## 8. Quando algo dá errado

Peça: "Rode o diagnóstico e me explique o que precisa de atenção." O agente verifica o ambiente, a árvore, o índice de busca, o último backup e as permissões, e propõe o próximo passo. Avisos sobre revisões pendentes ou alertas de datas são pistas de pesquisa, não erros. Se o diagnóstico disser que a árvore precisa de migração (depois de atualizar o repositório), peça "Migre a árvore para o formato atual"; o agente faz um backup antes.

Se um comando foi interrompido no meio de uma gravação, diga isso ao agente. Ele recupera o estado anterior pelo histórico.

## 9. Referência de comandos

Para conferência e uso avançado. No dia a dia, o agente escolhe e executa estes comandos por você.

<details>
<summary>Preparação</summary>

```sh
npm run setup -- --dry-run   # mostra o que será instalado
npm run setup                # PDF/OCR (poppler, tesseract por/osd, ocrmypdf) e Python dos relatórios (.venv/)
npm run site:install         # dependências do site (Astro e Three.js)
npm run setup:audio          # opcional: transcrição local de áudios
npm run setup:check          # conferir ferramentas e idiomas
npm run next-steps           # próximos passos conforme o estado do repositório
npm test && npm run site:test
```

Se o `setup` não puder usar o `sudo`, instale `poppler-utils`, `tesseract-ocr`, `tesseract-ocr-por`, `tesseract-ocr-osd` e `ocrmypdf` e rode `npm run setup:check`.

</details>

<details>
<summary>Rotina de uma árvore</summary>

```sh
npm run documentos -- --arvore trees/<id> importar [--gravar]   # catalogar a pasta inbox/
npm run genealogia -- --arvore trees/<id> validar               # consistência dos dados
npm run propostas -- --arvore trees/<id> listar                 # propostas da página Aprovar hipóteses
npm run doctor -- --arvore trees/<id>                           # diagnóstico
npm run backup -- criar --arvore trees/<id> --gravar            # backup em .backups/
npm run backup -- verificar --arquivo .backups/<arquivo>.tar.gz
npm run acervo -- --arvore trees/<id> preparar --gravar         # índice de busca nos documentos
npm run acervo -- --arvore trees/<id> buscar "nome ou termo"
npm run genealogia -- --arvore trees/<id> desfazer --revisao <revisao> [--gravar]
npm run genealogia -- --arvore trees/<id> recuperar             # após uma gravação interrompida
npm run site:dev                                                # site local
```

Sem `--gravar`, os comandos só simulam. A referência completa está em [comandos](commands.md).

</details>

## 10. Para ir além

- [AGENTS.md](../AGENTS.md): as regras que o agente segue.
- [Investigação genealógica brasileira](../references/genealogia-brasileira.md): fontes, cronologias e cuidados por época e território.
- [Protocolo documental](../references/leitura-documental.md): PDFs, OCR, manuscritos e recortes.
- [Fluxo de investigação](../references/fluxo-investigacao.md): tarefas, buscas e revisão por afirmação.
- [README](../README.md): referência completa dos comandos.
