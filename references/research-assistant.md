# Assistente de investigação

Escolha a genealogia antes de abrir a **Central de investigação**. As consultas usam o servidor local. Simule a alteração, leia o efeito e confirme apenas a decisão pretendida. As fichas operacionais ficam em `research/workbench.json`, com histórico privado. Uma árvore sem essas fichas começa com listas vazias. As coleções oficiais em `data/` mantêm o formato atual. Não é necessária migração para usar esses recursos.

## Planejar e retomar

**Oportunidades** e **Próximas ações** leem o mesmo cálculo da Central. **Início** e **Árvore** mostram o começo da fila. Ao gravar no site, outras abas da árvore recebem um aviso pelo BroadcastChannel do navegador. Se uma ficha estiver aberta, a Central preserva o formulário e oferece uma atualização. Recarregue após alterações externas ou em navegadores sem esse recurso. Se a lista estática ficou defasada, consulte a fila na Central e gere o site novamente. HTML sem o servidor não calcula prioridades.

Em **Planejar um documento para várias perguntas**, selecione tarefas, acervos e uma estimativa em reais. Use códigos locais iniciados por letra minúscula, com até 60 letras sem acentos, números e hífens. Preço vazio significa desconhecido. O sistema também agrupa registros vitais por ato e titulares, ou alvos textuais coincidentes por pessoas, período e acervo. Confira homônimos e atos repetidos antes de contratar uma busca.

A fila considera ascendência local, prioridade, ganho previsto, cobertura, filiação incompleta, conflitos, acesso e buscas anteriores. Cada pergunta ativa adicional no mesmo documento soma seis pontos, até 24. Um registro completo já catalogado com caminho local soma 12. Gratuidade soma três. Custos conhecidos acima de zero descontam de um a 12 pontos em faixas de R$ 25. Cada tarefa recebe os pontos de seu melhor documento. A sugestão conjunta compara esses ganhos, o número de perguntas e a prioridade da tarefa. Os pesos são heurísticos. Tarefas bloqueadas, sem cobertura, com acesso indisponível, prazo futuro ou pedido em espera não contam no ganho imediato. Confira o protocolo antes de repetir um contato.

O roteiro visual escolhe até cinco fontes, sempre a que acrescenta mais afirmações pendentes. A contagem integral exige todas as fontes citadas no conjunto. É uma estimativa de trabalho, sem aprovar uma leitura.

Em **Projetos e dossiês**, registre objetivo, pessoas, tarefas, fontes, descobertas e a próxima ação. Ao retomar, confira as hipóteses por pessoa, as sessões datadas, pedidos, respostas e bloqueios. O custo soma o último valor acumulado de cada pedido ligado às tarefas atuais. Não some projetos que compartilhem pedidos. Use o dossiê como resumo privado para outro agente.

## Encontrar e ler documentos

**Pistas documentais** agrupa nomes, variantes explícitas, participantes, endereços e observações sem decisão. Quando o [índice](acervo-pesquisavel.md) está atualizado, também procura expressões de papéis, nomes e endereços no texto dos trechos. A extração por padrões pode perder grafias e confundir papéis. Confira as fontes, inclusive cópias. Uma ficha mostra até 12 exemplos por grupo. Mudar a evidência reabre a triagem. Para incorporar uma leitura ou vínculo, siga o [fluxo de investigação](fluxo-investigacao.md) e apresente uma proposta separada para aprovação.

**Buscar** atende perguntas em português por padrões locais. Experimente “Quem nasceu em Minas Gerais antes de 1900?”, “Meus trisavós sem certidão de nascimento”, “Quem foi testemunha em mais de um casamento?”, “Divergências com o FamilySearch” ou “Origens biológicas de Ana”. Para documentos, inclua o nome pesquisado. Em um perfil, “essa família” usa o nome da pessoa como referência textual. A busca livre consulta registros estruturados e até 30 trechos indexados, com até 100 resultados na tela. O texto da consulta não vai para a URL. Ausência de resultado pode significar cobertura insuficiente.

No **Leitor documental**, escolha fonte e página física. Para revisar uma citação, abra **Revisão por fonte** e use **Ler e comparar com a árvore**. A prévia trabalha com texto existente ou imagem renderizada localmente. Usa Pillow, Poppler e Tesseract LSTM em português. O cabeçalho e as linhas recebem sugestões por palavras e nomes. Ausência de coincidência literal pede verificação, inclusive de formatos de data. Compare uma linha fixada com outras grafias. Manuscritos exigem leitura humana. A prévia mostra até 400 linhas de mil caracteres e limita arquivos a 150 MB, textos a 4 MB e imagens a 40 milhões de pixels. Coordenadas referem-se à prévia. Siga o [protocolo documental](leitura-documental.md) para produzir um recorte. Acrescentar texto provisório não confirma a citação.

## Confrontar e apresentar evidências

Em **DNA**, a matriz mostra pares registrados e os grupos conectados em cada teste. Compare testes pelas linhagens explicitamente conciliadas e pelas famílias em estudo. Repetições identificadas são excluídas da matriz. Sinais mistos, células vazias e caminhos indiretos exigem investigação. Observe o [consentimento por titular](dna.md).

O **Catálogo de acervos** pesquisa lugar, instituição, registro e ano. Registre a jurisdição da época e lacunas dentro do intervalo. Para reutilizar cobertura em outra árvore, revise todos os campos antes de salvar uma ficha pública JSON. A exportação omite código local e vínculos. O texto livre depende de revisão humana. A importação preenche um rascunho para conferir e simular.

**Preparar dossiê de comprovação** reúne as sessões, tarefas selecionadas, cobertura das buscas, fontes, citações relacionadas, dependências e conflitos das pessoas em estudo. Verifique a pertinência de cada item. Ao registrar uma conclusão, informe fontes e limites. Exporte HTML privado ou use a impressão para salvar PDF. O HTML incorpora os recortes revisados disponíveis e mantém as referências textuais sem endereços locais. Proteja a cópia e obtenha autorização para qualquer compartilhamento.
