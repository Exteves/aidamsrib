# Mesa de pesquisa

Abra uma genealogia no catálogo local. **Início** mostra a primeira pergunta disponível, a fila, as pendências documentais, as respostas aguardadas e as últimas oito revisões. A cobertura de cada ramo conta ascendentes com pelo menos dois progenitores registrados por documento ou relato. Um ancestral pode pertencer a mais de um ramo. Para ver o que mudou desde uma data de referência, configure a [revisão periódica](research-center.md#revisões-periódicas).

## Filiação e famílias em estudo

Em **Árvore**, o seletor de filiação vale para Landscape, Fan Chart e a lista de familiares. O endereço preserva a escolha em `vinculos`. A perspectiva investigativa inclui hipóteses e filiações sem natureza identificada. Havendo alternativas para o mesmo papel, o gráfico deixa o espaço em aberto e a lista mostra as opções.

As outras três perspectivas usam vínculos documentados ou relatados com natureza explícita. A biológica aceita biológica ou genética, a registral aceita registral, civil ou legal e a afetiva aceita afetiva, socioafetiva ou de criação. Um vínculo pode trazer mais de uma natureza, como “biológica e registral”. Não deduza a natureza pelo sobrenome, pela adoção, por uma lacuna no gráfico ou pela presença de uma certidão.

Em **Investigação → Famílias em estudo**, use um código por família e códigos locais para as pessoas e seus pais. Indique uma fonte catalogada e um localizador para cada perfil. Confirme a autorização antes de guardar os dados. Se houver teste, associe a pista do titular correto conforme o [fluxo privado](dna.md). Para atualizar uma família, use sua versão mais recente. Preserve os códigos já atribuídos.

A comparação destaca grafias, lugares, casamentos, fontes e códigos de ancestrais em comum. Repita um código de ancestral entre famílias só depois de conciliar a identidade. Distingua duas pistas do mesmo teste de um compartilhamento registrado entre elas. Nenhuma coincidência incorpora pessoas ou vínculos. Use o [fluxo de propostas](ferramentas-genealogia.md) e a [conciliação](../skills/reconcile-familysearch/SKILL.md) ao estabelecer uma conexão.

## Revisar um documento e suas informações

Em **Revisão por fonte**, escolha o original e percorra as afirmações das pessoas e relações associadas. A lista prioriza as fontes com mais pendências. Uma afirmação com várias citações pode aparecer em mais de uma fonte. Confira o original, a página física, o localizador, a transcrição literal e os recortes revisados que sustentam aquela afirmação. A prévia de um recorte não marca a conferência.

Registre separadamente quem informou cada fato, conhecimento direto, indireto ou desconhecido, intervalo até a declaração e limitações. Por exemplo, o declarante pode ter presenciado o óbito e conhecido o local de nascimento só por relato. Proponha correções nas notas e prepare uma decisão por divergência. A ficha atualiza a revisão e preserva o valor genealógico. Avaliações concluídas continuam no histórico de informantes da seção.

Guarde uma leitura parcial quando faltar evidência. Para concluir, confira todas as citações visualmente e informe o responsável. PDFs e imagens exigem os recortes previstos pelo [protocolo documental](leitura-documental.md). Uma transcrição em texto sem imagem não basta. Se o original ou a ficha mudar, reabra a ficha.

## Retomar pesquisas e decisões

- **Livros** guarda intervalos inclusivos por imagem digital, alvo e livro. Identifique acervo, coleção, cota ou DGS e anote folha, termo, grafias e famílias na nota. Consulte a primeira imagem pendente, todas as lacunas e a lista de ilegíveis antes de continuar. Uma releitura substitui a classificação do intervalo e preserva as leituras anteriores. Siga a [skill de livros](../skills/investigate-historical-registers/SKILL.md).
- **Hipóteses** e **Identidades** guardam conclusão, data e justificativa por alternativa ou par. O par recebe a mesma decisão nas duas seções. Questões inconclusivas ficam abertas. Uma mudança nas pessoas, nos vínculos, nos eventos, nas revisões ou nas fontes relacionadas sinaliza reavaliação. Consulte as decisões preservadas antes de repetir uma busca. A decisão não mescla perfis.
- **Mapa histórico** filtra referências pelo ano de vigência e mostra eventos datados até o ano escolhido. Os limites e sedes municipais são atuais. Registre o nome histórico e o município atual separadamente, com intervalo, fonte e localizador. Informe a freguesia, comarca, cartório, vizinhos e emancipação apenas quando sustentados pela fonte. A cobertura é local e incompleta. Compare com **Lugares** e **Linha do tempo** antes de concluir que houve migração.
- **Correspondência** acompanha uma tarefa por pedido. Registre protocolo, prazo, custo acumulado, anexos conferidos e exigências. Um retorno pode ter fonte catalogada. Confira o histórico antes de repetir um pedido. O envio informado não comprova entrega. Use **Imprimir requerimento** ou **Imprimir lembrete** e a opção de salvar em PDF. Confira titular, instituição, livro, folha, termo e nomes dos anexos. Omita identificadores internos e caminhos locais. O aplicativo não envia mensagens.

## Simulação e manutenção

O site pede confirmação depois da simulação e recusa uma confirmação se os dados mudarem. As notas privadas ficam em `research/workbench.json`. Protocolos atualizam também a central e a tarefa correspondente. Revisões individuais passam pelo validador de afirmações. Cada gravação usa o histórico privado. Não edite os JSON à mão.

Para o agente, use os comandos abaixo na raiz, substituindo os identificadores. O primeiro consulta a central. O segundo diagnostica sem gravar. O terceiro compara instalações locais. O último simula uma operação.

```sh
npm run --silent research-center -- --arvore trees/<id>
npm run --silent workbench -- --arvore trees/<id>
npm run --silent workbench -- --arvore trees/<id> --comparar /caminho/do/outro/checkout
npm run --silent workbench -- --arvore trees/<id> --plano trees/<id>/research/workbench-plan.json
```

Exemplo fictício de plano para retomar um livro, com um único intervalo de leitura.

```json
{
  "tipo": "livro",
  "id": "batismos-1890",
  "titulo": "Paróquia de exemplo, Batismos 2, imagens 1 a 90",
  "alvo": "Família de exemplo, 1890",
  "total": 90,
  "inicio": 12,
  "fim": 12,
  "estado": "ilegivel",
  "nota": "Folha 6 verso, margem cortada. Reexaminar."
}
```

Use `legivel` para intervalos efetivamente lidos. Mostre a simulação, obtenha confirmação e só então repita o plano com `--gravar`. Confira a nova cobertura na central e registre a busca na [fila](fluxo-investigacao.md).

O diagnóstico usa o [doctor](operacao-harness.md), o estado do índice, os hashes da entrada e as referências às fontes. Arquivos de entrada maiores que 100 MiB ficam contados à parte. Verifica caminhos locais, sem consultar URLs externas. Em **Início**, compara também os dados usados para gerar o site com os arquivos atuais. Os novos recibos de backup conferem os JSON da central e da mesa junto com os dados. Consulte o [protocolo de proteção](protecao-avaliacao-comparacao.md) antes de intervir.

A comparação entre instalações informa arquivos diferentes do harness, esquemas, skills, interface e dependências. Desconsidera a licença própria de cada distribuição. Diferença de arquivo requer análise de compatibilidade. Nenhum acervo é enviado. O monitor da central inclui o diagnóstico quando a revisão vence e o processo está em execução. Não instala serviço, remove duplicatas ou corrige registros. Use a [skill de manutenção](../skills/maintain-family-archive/SKILL.md) para a triagem.
