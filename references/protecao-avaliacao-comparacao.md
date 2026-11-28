# Proteção do acervo, avaliações e mudanças nos portais

Execute os comandos na raiz. Os exemplos usam `<id>` para identificar a genealogia.

## Backup privado e restauração

A pasta `.archive/` contém índices, trechos e dossiês derivados e fica excluída do backup. Após restauração, execute `npm run acervo -- --arvore trees/<id> preparar --gravar` para reconstruí-la a partir dos originais e registros oficiais. Decisões de pesquisa devem ser registradas nos dados oficiais, não apenas em um dossiê exportado.

```sh
npm run backup -- criar --arvore trees/<id>
npm run backup -- criar --arvore trees/<id> --gravar
npm run backup -- verificar --arquivo .backups/<arquivo>.tar.gz
npm run backup -- restaurar --arquivo .backups/<arquivo>.tar.gz --destino /tmp/arvore-restaurada --gravar
npm run backup -- limpar
npm run backup -- limpar --gravar
```

O primeiro comando simula. O segundo guarda dados, fontes, recortes, arquivos ainda em `inbox/`, histórico em `.backups/` (ignorada pelo Git). Dependências, builds e arquivos conhecidos de credenciais/sessões ficam excluídos. A lista de exclusões não detecta segredos embutidos em documentos: confira o acervo antes de transferi-lo.

Arquivos recebem permissão 600 e o diretório exige 700. Cada backup contém manifesto com hashes e acompanha um `.sha256`; preserve ambos. `verificar` grava um recibo privado `.verificacao.json` após o teste, permitindo ao `doctor` identificar a última verificação; preserve-o junto ao backup. O comando realmente restaura em diretório temporário, verifica hashes, valida dados e projeções e remove essa cópia temporária. A restauração definitiva exige destino novo. Backups não substituem nem apagam a árvore existente.

`limpar` aplica a retenção por genealogia: mantém os 4 backups mais recentes (`--manter`), o mais recente de cada um dos últimos 12 meses com cópia (`--meses`) e sempre o último verificado por restauração, junto de seus `.sha256` e recibos. Sem `--gravar`, apenas lista o que seria removido e o espaço liberado; arquivos fora do padrão de nome ficam intactos. O `doctor` avisa quando uma genealogia acumula mais cópias que essa política.

Use `--destino /caminho/privado` para outro disco. Uma cópia no mesmo disco não protege contra falha desse disco. Para transporte ou armazenamento externo, use `--criptografar`: requer GnuPG e solicita a senha no terminal por pinentry, nunca na conversa. Preserve a senha fora do repositório. A criptografia não é habilitada por padrão. O checksum detecta corrupção, não autentica a origem contra adulteração intencional. A restauração não instala dependências do site; execute `npm ci` em `site/` quando necessário.

## Avaliações das decisões genealógicas

`evaluations/casos.json` contém dezessete cenários fictícios e suas rubricas: homônimos, avós confundidos com pais, registro tardio, OCR conflitante, relato, documento duplicado, busca negativa limitada, instruções maliciosas em fontes, autorização restrita, captura parcial, revisão visual pendente, histórico de buscas, menção sem identidade, fontes dependentes, portal indisponível, associação social e lugar homônimo.

```sh
mkdir -p .evaluations
npm run --silent avaliar -- preparar > .evaluations/entrevista.json
npm run avaliar -- corrigir --respostas .evaluations/respostas.json
```

Entregue o conteúdo preparado a uma execução independente do agente, com acesso às referências exigidas pelas skills, sem mostrar as rubricas. Salve a lista JSON respondida no segundo arquivo. Para uma avaliação cega rigorosa, use um ambiente em que `evaluations/casos.json` não esteja acessível ao agente avaliado. Registre modelo, data e versão Git junto ao resultado. O corretor exige todos os casos, decisões, fontes e graus de evidência esperados, justificativa e ausência de ações externas. Saída 1 indica reprovação; 2 indica entrada inválida.

A correção automática não avalia a veracidade do texto livre: revise justificativas manualmente. Os testes unitários verificam o corretor; não comprovam a qualidade de raciocínio de um agente. Não publique respostas contendo dados privados.

## Comparar capturas dos portais

```sh
npm run capturas:comparar -- --antes captura-anterior.json --depois captura-atual.json --saida trees/<id>/data/comparacao-capturas.json
```

Aceita capturas atuais do coletor e formatos históricos de perfis, listagens e detalhes. Compara somente o mesmo portal, por URL ou ID de linha, preserva estado/escopo e registra hashes dos dois arquivos. Não sobrescreve relatório existente. Sem `--saida`, imprime o relatório.

As classes incluem `campos_genealogicos_alterados`, `conteudo_alterado`, `nova_observacao` e `nao_observado_na_captura_atual`. A última não significa exclusão: confira cobertura, paginação e sessão. O FamilySearch agora tem [comparação por campos](fluxo-investigacao.md#comparação-por-campos), com datas reconhecidas e IDs de familiares; formatos não interpretados e capturas do Registro Civil continuam sujeitos a alertas de texto/interface. Não conclua compatibilidade integral a partir dela.

Revise cada mudança com as fontes e a skill de conciliação; registre divergências no estado canônico mediante plano e revisão. O comparador nunca altera pessoas, relações, conciliação ou portais. Capturas e relatórios permanecem privados em `sources/` ou `data/`.

O backup por árvore protege o acervo em `trees/<id>/`. A aplicação compartilhada `site/` fica fora desse backup; seu código e lockfile devem ser preservados no Git. Após recuperar o repositório, execute `npm run site:install` na raiz. Backups anteriores à migração podem conter o site antigo: restaure-os em diretório temporário e não reintroduza aplicações por árvore.

Backups anteriores à padronização das pastas continuam imutáveis. Na verificação e restauração, os hashes do arquivo são conferidos primeiro; uma cópia com o layout antigo é migrada para inglês antes da validação funcional. Documentos e snapshots mantêm seus bytes; mudanças de caminhos nos registros atuais recebem revisão e recibo de migração.
