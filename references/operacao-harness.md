# Diagnóstico, revisão guiada, alertas e lotes retomáveis

Os comandos usam somente arquivos locais. Execute na raiz; `<id>` é a pasta da genealogia. Não instalam dependências, acessam portais, corrigem fatos ou concluem leituras automaticamente.

## Diagnosticar em um comando

```sh
npm run doctor
npm run doctor -- --arvore trees/<id>
npm run --silent doctor -- --arvore trees/<id> --json
```

Sem `--arvore`, examina todas as genealogias com `data/`. Confere ferramentas e idiomas OCR, dados e projeções, fontes locais, hashes e metadados de recortes, manifestos/derivados de PDF, checkpoints, revisões interrompidas, entrada `inbox/`, pendências documentais e alertas genealógicos. Links externos e sessões não são consultados; limites geométricos são conferidos contra as dimensões catalogadas, sem interpretação visual.

Cada resultado tem nível e próximo passo quando pertinente. Saída 1 indica erro técnico; avisos e pendências de pesquisa não tornam fatos falsos e retornam 0. O diagnóstico não remove `LOCK`, não recupera revisões nem instala ferramentas. Um bloqueio pode pertencer a um processo ativo: investigue antes de recuperar ou remover.

`backup verificar` passa a registrar `<arquivo>.verificacao.json` depois de restaurar temporariamente e validar o acervo. O doctor lê esse recibo e confere o hash do arquivo de backup; não descriptografa nem restaura durante o diagnóstico. Backups antigos precisam ser verificados novamente para obter recibo. Use `--backups /pasta/privada` quando estiverem fora de `.backups/`. O recibo é um registro local, sem assinatura criptográfica.

O diagnóstico compara os arquivos atuais de `data/` com a cópia verificada e aponta diferenças. Isso não é uma comparação completa do acervo: documentos novos ou modificados também exigem novo backup. Preserve arquivo, checksum e recibo juntos. Não versioná-los.

## Revisão documental guiada

```sh
npm run revisar -- --arvore trees/<id> listar
npm run revisar -- --arvore trees/<id> preparar --afirmacao <id-afirmacao> --saida trees/<id>/data/revisoes-documentais/ficha.json
npm run revisar -- --arvore trees/<id> guiar --afirmacao <id-afirmacao> --saida trees/<id>/data/revisoes-documentais/plano.json
```

`listar` mostra revisões ainda não concluídas. `preparar` cria ficha privada com alvo, valor, originais, renderizações do processamento atual e recortes disponíveis. Para relações, pode sugerir recortes já vinculados ao ID; isso não confirma sua leitura. Para nomes ou eventos de uma pessoa, a coincidência da fonte não prova que qualquer recorte a sustenta.

`guiar` faz uma pergunta por vez no terminal: página física, localizador, recortes, transcrição, imagem quando necessária e confirmação explícita da inspeção visual. Ao confirmar, pede responsável e método. Não abre um navegador nem declara que viu uma imagem: o revisor precisa abri-la e conferir o conteúdo. Responder “não” preserva a pendência. Interromper não aplica alterações.

Para transcrição multilinha ou trabalho por etapas, edite a ficha gerada, preservando IDs e `base`. Cada citação tem `conferido_visualmente: false` inicialmente. Informe `responsavel`, `data` ISO e `metodo` apenas quando conferir; selecione páginas/recortes reais. `concluir: false` prepara estado `em_revisao`; `true` exige todas as condições documentadas no [fluxo de investigação](fluxo-investigacao.md). Fontes sem suporte visual apropriado continuam pendentes; não invente imagens para concluir a revisão.

```sh
npm run revisar -- --arvore trees/<id> planejar --ficha trees/<id>/data/revisoes-documentais/ficha.json --saida trees/<id>/data/revisoes-documentais/plano.json
npm run genealogia -- --arvore trees/<id> aplicar --plano trees/<id>/data/revisoes-documentais/plano.json
npm run genealogia -- --arvore trees/<id> aplicar --plano trees/<id>/data/revisoes-documentais/plano.json --gravar
```

Fichas e planos são criados com permissão 600, dentro de `data/`, sem sobrescrever arquivos. Ficha desatualizada é recusada se mudar a afirmação, seu valor, um original ou o catálogo de recortes. O plano mantém as citações da afirmação, é validado antes de salvar e ainda exige aplicação pelo mecanismo com histórico. Nenhum desses comandos modifica pessoas ou relações por conta própria.

## Alertas genealógicos

```sh
npm run alertas -- --arvore trees/<id>
npm run alertas -- --arvore trees/<id> --idade-minima 12 --idade-maxima 70
```

Detecta cronologias incompatíveis (óbito, batismo e sepultamento), registro anterior ao evento, registro tardio, datas de nascimento conflitantes, idade parental incomum, óbito parental muito anterior ao nascimento e possíveis duplicatas com contexto. Cada alerta tem ID estável, envolvidos, campos, fontes disponíveis, justificativa e próximo passo.

Aceita datas ISO de dia, mês e ano como intervalos. Datas aproximadas, ilegíveis ou em outros formatos ficam sem comparação cronológica. Eventos usam `tipo` e `data`; registros explícitos usam `registro_nascimento`, `registro_obito` ou `nascimento.data_registro`. Batismo e lavratura não substituem nascimento. Importações que só contenham texto literal não são silenciosamente interpretadas como datas exatas.

A faixa etária padrão de 12–70 anos, o intervalo de 365 dias para destacar registro tardio e a margem de 370 dias para óbito parental são heurísticas operacionais, não limites biológicos ou jurídicos. Idades só geram alerta quando todo o intervalo fica fora da faixa. Filiações declaradas adotivas ou socioafetivas ficam fora dessa triagem parental. Um registro tardio é informação para investigar, não um erro.

Possível duplicata exige nome completo normalizado, nascimento sobreposto e local coincidente ou progenitor compartilhado. Ainda pode ser homonímia. Nenhum alerta une pessoas, altera fontes ou cria divergências automaticamente; use a fila e planos para registrar decisões fundamentadas.

## Retomar lotes documentais

```sh
npm run documentos -- --arvore trees/<id> lote --fontes f011,f012 --paginas todas --limite-paginas 10
npm run documentos -- --arvore trees/<id> lote --fontes f011,f012 --paginas todas --limite-paginas 10 --gravar
```

A simulação não escreve checkpoints nem derivados. Sem `--fontes`, seleciona todos os PDFs locais catalogados. A seleção pode ser `todas` ou `1,3-100`; o limite controla de 1 a 100 tentativas de páginas por chamada, somadas entre documentos (padrão 20). Ao atingir o limite, páginas restantes ficam pendentes. Repita o mesmo comando para continuar. PDFs continuam limitados a 100 MiB; lotes aceitam até 10000 páginas por arquivo.

`data/lotes-documentais.json` guarda trabalhos por fonte, hash do original e configuração de pipeline, com estados por página. Cada página é processada e catalogada separadamente; o índice recebe checkpoints com histórico. Uma interrupção pode perder o trabalho em andamento na página atual, mas não as páginas já catalogadas. Se houver diário `PENDENTE`, recupere a revisão antes de retomar.

A retomada confere manifesto e hashes dos derivados. Também reencontra manifestos após interrupção entre gravação da página e checkpoint, e pode reutilizar páginas concluídas por `documentos pdf`. Resultados incompatíveis, ausentes ou corrompidos são reprocessados com novos caminhos; os antigos são preservados. Falhas técnicas de leitura, OCR ou renderização de uma página/documento ficam registradas e não impedem tentar os demais. A validação global dos dados e originais precisa passar antes do lote; corrija conflitos de integridade ou recupere revisões interrompidas antes de prosseguir.

`--manuscrito` mantém a leitura visual/HTR pendente e evita OCR automático; `--refazer` ignora o reaproveitamento para as páginas solicitadas nesta execução, respeitando o limite. Não repita `--refazer` para continuar um lote comum: ele voltará a tentar as primeiras páginas. Alterações no original/configuração geram outro trabalho e impedem reaproveitamento indevido. Falhas retornam 1; interrupção por teclado retorna 130; páginas apenas adiadas pelo limite retornam 0. OCR e renderização continuam não revisados e nunca geram parentescos.
