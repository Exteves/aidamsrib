# Relatórios de investigação com pandas

Cada genealogia possui `/trees/<id>/reports/`, com foco inicial na raiz e seus ascendentes aceitos, e `/trees/<id>/reports/all/`, com a árvore inteira. O menu **Relatórios** abre a nova página. A alternância de escopo e as listas expansíveis funcionam sem JavaScript; a busca nas listas é progressiva e mantém os totais referentes ao escopo.

## Preparação e comandos

`npm run setup` prepara ferramentas documentais e o ambiente analítico. Para instalar somente as dependências analíticas, use `npm run setup:analysis`. Os pacotes ficam em `.venv/`, ignorada pelo Git, sem modificar o Python do sistema. As versões resolvidas estão em `requirements-analysis.txt`, incluindo Pillow para a fixture de OCR dos testes; `setup:check` verifica ambos os ambientes. Quando `ensurepip` não está disponível, o preparador usa o bootstrap oficial do PyPA dentro da `.venv/`.

```sh
npm run reports -- --arvore trees/<id> gerar
npm run reports -- --arvore trees/<id> gerar --gravar
npm run reports -- --arvore trees/<id> gerar --stdout
```

Sem `--gravar`, o comando calcula e resume os resultados sem escrever no acervo. `--stdout` imprime o JSON completo. `--gravar` salva uma geração privada em `.archive/reports/<assinatura>.json` e atualiza `current.json`. A assinatura inclui entradas, implementação e versão do pandas. Artefatos alterados são recusados; os JSON oficiais e documentos permanecem preservados. Os relatórios são reconstruíveis e ficam fora do backup oficial, como o restante de `.archive/`.

A aplicação chama o mesmo gerador em desenvolvimento e no build, usando as entradas atuais; não consulta silenciosamente uma geração antiga. Python e pandas precisam estar preparados. O erro de geração interrompe o build com instruções de recuperação, em vez de publicar resultados vazios como análise concluída. Cada relatório identifica árvore, escopo, data e procedência. A página é local e não autoriza publicação.

## Critérios

- **Registros próprios:** separa pessoas com e sem nascimento/batismo, casamento e óbito próprios identificados no acervo. Usa atribuições explícitas em `fontes[].registros_vitais`, nunca deduz a posse pela quantidade de citações ou por um campo documentado no perfil. Exibe fragmentos, declaração médica de óbito, averbações/editais e identidades candidatas separadamente. A matriz liga documentos às fontes e alvos às tarefas; consulte [o inventário documental](cobertura-documental.md).
- **Lacunas:** filiação aceita ausente, papéis parentais ainda não identificados, vínculos por relato ou em hipótese, nascimento sem data/local e afirmações sem fonte ou com revisão documental pendente. A geração é a menor distância registrada até a raiz. Ancestrais compartilhados são contados uma vez. Os papéis não são deduzidos do gênero; natureza registral, adotiva ou não informada permanece explícita.
- **Cronologia e conflitos:** organiza eventos pelos intervalos já registrados e reutiliza as heurísticas de `alertas`. Distingue divergências ainda em investigação/sincronização de decisões encerradas. Anos e meses não viram dias exatos; datas aproximadas permanecem fora das comparações que exigem limites seguros. Um alerta pode envolver pessoa contextual fora da ascendência quando afeta alguém do escopo, sem incluir essa pessoa como ancestral.
- **Evidências:** conta afirmações estruturadas por coleção, ID e campo; não confunde quantidade de fontes, observações e pessoas. A revisão concluída depende do registro por afirmação e de seu hash atual. Materializações de eventos não duplicam as afirmações originais das pessoas. A ausência de revisão continua pendente mesmo quando o valor está classificado como documentado. Grupos de dependência juntam apenas cópias conhecidas/hashes idênticos; grupos diferentes não demonstram independência.
- **Geografia:** distribui eventos por topônimo literal, país reconhecido explicitamente no final do local e período. O reconhecimento inicial de países cobre Brasil/Brazil, Portugal, Itália, Espanha, Alemanha, França, Argentina, Uruguai e Paraguai; os demais ficam como país não identificado nesta análise. Não presume Brasil por UF. Agrupar grafias iguais não resolve localidades homônimas ou jurisdições históricas. Eventos com vários participantes são contados uma vez nos totais; a lista preserva as pessoas envolvidas. Intervalos entre décadas e datas não delimitadas permanecem separados.

Sequências geográficas exigem eventos pessoais em períodos sem sobreposição e locais citados diferentes. Elas oferecem perguntas para investigar; não comprovam migração, presença ou residência. Os relatórios não fazem geocodificação, consulta externa, correção automática nem criação de parentescos. A [linha do tempo com mapa](artifacts.md#linha-do-tempo-com-mapa) posiciona apenas o município atual escrito antes da UF, pela base offline do IBGE, e mostra a precisão de cada ponto. Ela não resolve topônimos históricos.

## Rastreabilidade e manutenção

Os itens ligam a perfis por ID e às fontes catalogadas. Quando existe uma revisão por afirmação, a página conserva transcrição, página/localizador e estado da conferência visual. Fonte ausente fica explícita. Nenhum PDF privado é copiado para arquivos públicos.

Para acrescentar análises, use o gerador compartilhado `scripts/relatorios.py` e testes sintéticos, preservando denominadores, precisão temporal e separação de identidades. O pandas organiza tabelas e cruzamentos; não reconhece automaticamente o conteúdo dos PDFs. Use os comandos de genealogia com revisão e histórico para incorporar conclusões posteriores. Não edite os derivados como decisões oficiais.
