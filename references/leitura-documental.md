# Leitura de documentos históricos em português

## Titulares e documentos que faltam

Mantenha [o inventário de registros próprios](cobertura-documental.md) ao catalogar ou revisar fontes. Atribua nascimento, casamento e óbito apenas aos titulares do registro, separando referências a familiares, fragmentos, declarações e identidades candidatas. Vincule os documentos seguintes às tarefas com `documentos_alvo`; a matriz em Relatórios deriva dessas classificações e não deve ser editada manualmente.

## Entrada e organização compartilhada
Para executar o fluxo com verificação de hashes, deduplicação e histórico, use `npm run documentos -- --arvore trees/<id> importar`, primeiro em simulação e depois com `--gravar`. O [procedimento automatizado](automacao-documental.md) descreve formatos aceitos, arquivos pendentes e reversão. A identificação automática do formato não identifica pessoas nem o teor genealógico.

Cada genealogia nasce com `trees/<identificador>/inbox/`, onde o usuário sempre deposita os arquivos. Ao processá-los:

1. Identifique os arquivos novos e registre nome e caminho de entrada, procedência informada e hash SHA-256. Compare com documentos já catalogados para reconhecer conteúdo idêntico; nomes iguais não bastam para identificar duplicatas.
2. Atribua um ID estável e registre em `data/fontes.json` o caminho relativo final, nome original, hash e metadados conhecidos. Mova o documento identificado para `sources/<id-fonte>/original.<extensao>`, sem alterar os bytes ou sobrescrever outro arquivo. Mantenha em `inbox/` os arquivos ainda pendentes de identificação e registre a pendência.
3. Guarde transcrições, OCR e imagens derivadas separadamente, vinculados ao original. Registre a reorganização em `pesquisa.md` e atualize referências de caminho existentes, preservando os IDs.
4. Reutilize uma única fonte para todos os membros e relações pertinentes. Por exemplo, uma certidão de casamento pode ser citada pelos dois cônjuges e por seus pais; cada afirmação aponta para o mesmo ID e para a página, termo ou trecho que a sustenta. A presença no documento não comprova, por si, a identidade de um membro.
5. Ao reencontrar o mesmo arquivo, reutilize o registro e anote a nova entrada. Não elimine automaticamente a cópia de entrada sem conferir sua integridade; documentos diferentes sobre o mesmo evento continuam sendo fontes distintas.

Informe ao usuário os arquivos reorganizados e os que continuam pendentes. `inbox/` e `sources/` são acervo de pesquisa; não as copie automaticamente para o site público nem trate seu recebimento como autorização de publicação.

## Ferramentas
Para preparar todas as ferramentas documentais locais no Ubuntu/Debian ou WSL, execute `npm run setup` na raiz do repositório. O comando instala os pacotes ausentes por APT, incluindo português (`por`) e orientação (`osd`), e verifica o resultado. Use `npm run setup:check` somente para diagnóstico ou `npm run setup -- --dry-run` para simular. A instalação real pode pedir senha do `sudo` no terminal; não solicite a senha na conversa. Veja [a preparação do ambiente](../README.md#preparar-o-ambiente-documental).

Preserve o original em `sources/` e dê nomes diferentes aos derivados. Registre origem, acervo, identificador, URL e data de consulta; identifique arquivos fornecidos pelo usuário como tal.

Verifique ferramentas com `command -v pdftotext pdftoppm tesseract ocrmypdf` e idiomas com `tesseract --list-langs`. Se faltar uma dependência, informe a limitação e use alternativas disponíveis. Instalações devem respeitar as permissões do ambiente.

- Texto selecionável: use `pdftotext -layout original.pdf extraido.txt` e confira a correspondência com as páginas.
- Digitalização impressa: com o idioma `por` instalado, use `ocrmypdf -l por --rotate-pages --deskew original.pdf pesquisavel.pdf`. Extraia o texto do derivado e revise os trechos relevantes na imagem.
- Inspeção visual local: renderize páginas com `pdftoppm -f 1 -l 1 -r 200 -png original.pdf pagina` e abra a imagem na ferramenta de visualização. Trabalhe em lotes pequenos e amplie regiões quando necessário. PDFs públicos acessíveis pela ferramenta web também podem ser inspecionados por capturas de página.
- Manuscritos: faça leitura visual e considere HTR com [Transkribus](https://www.transkribus.org/model/general-portuguese), que possui modelo de português histórico. O serviço não está configurado; verifique acesso e condições. Não envie documentos privados a serviços externos sem autorização.

## Transcrição e evidência
`npm run documentos -- --arvore trees/<id> pdf --fonte <id-fonte> --paginas 1-3 --gravar` extrai texto, avalia OCR e renderiza páginas do original. O manifesto mantém método, seleção, versões, erros e hashes. Os resultados permanecem não revisados; siga as regras de conferência abaixo antes de citar afirmações. Veja [seleção de páginas, manuscritos e limites](automacao-documental.md#processar-pdfs-e-imagens).

Guarde transcrição literal separada da interpretação e da grafia normalizada. Preserve grafias antigas; marque `[ilegível]`, `[leitura incerta: ...]` e expansões de abreviaturas. Não complete lacunas com parentescos esperados.

Cada trecho usado deve apontar para arquivo, página do PDF, folha original quando disponível e região ou linha relevante. Registre ferramenta/modelo e se houve revisão visual. Confira nomes, datas, localidades e expressões de parentesco na imagem original. Se persistir ambiguidade, mantenha a dúvida e busque fontes independentes.

## Paleografia aplicada a registros brasileiros
Estas orientações se aplicam a registros brasileiros. Para outras tradições documentais, confirme convenções próprias.

Leia em camadas: primeiro tipo de assento, datas e nomes claros; depois filiação e localidades; por fim os demais detalhes. Compare palavras recorrentes e assentos próximos do **mesmo escrivão**, construindo um gabarito de letras e fórmulas. Use transcrições conhecidas como apoio, conferindo-as no original. Uma fórmula esperada ajuda a localizar um campo, mas não autoriza completar um nome ilegível.

Quando houver recursos disponíveis, amplie, recorte, ajuste contraste ou visualize em negativo em uma cópia derivada. Preserve a imagem sem alterações para comparação e não confunda detalhe produzido por tratamento de imagem com traço presente no documento.

| Forma encontrada | Leitura a considerar, sempre conforme contexto |
| --- | --- |
| `7bro`, `8bro`, `9bro`, `10bro` / `Xbro` | Setembro, outubro, novembro e dezembro; não converter mecanicamente os números em julho–outubro. |
| `f.`, `p.`, `m.`, `c.` | Podem ter várias funções: filho/folha, pai/padrinho/padre, mãe/mulher, com/circa, entre outras. |
| `escr.`, `cap.`, `Lº` | Podem indicar escravizado/escrivão/escritura, capela/capitão, livro ou outras palavras. |
| `Fr.co`, `Antº`, `M.ª` | Possíveis abreviações de Francisco, Antônio e Maria; conferir a caligrafia e a frase. |

Expoentes e sinais sobre letras podem indicar letras omitidas. Registre a forma vista e a expansão proposta separadamente; nenhuma tabela substitui o contexto. Não converta `natural de` em residência, `morador em` em nascimento, ou `filho natural` em pai identificado.

## PDFs usados como manuais
Identifique autor, título, edição/ano quando disponíveis, total de páginas, arquivo de origem e hash. Use numeração física do PDF e indique divergência em relação à impressa. Distinga extração textual de revisão visual; registre páginas sem texto e limitações. Sintetize métodos em referências próprias, com páginas de origem, e confira afirmações normativas, institucionais ou técnicas antes de incorporá-las como regras. Não confunda o manual com evidência dos parentescos pesquisados.

## Recortes de evidências nos perfis
Esta regra vale para todas as genealogias novas e existentes. Ao usar um PDF para sustentar um parentesco, gere um recorte da região que contém os nomes e a expressão de vínculo, mantendo contexto suficiente para identificar a afirmação. Confira a página e o recorte visualmente antes de exibi-lo como evidência. Também podem ser recortadas imagens documentais. Recorte não substitui análise, citação ou acesso ao original.

- Preserve o original. Guarde o derivado em `sources/<id-fonte>/excerpts/<id-recorte>.png` e catalogue em `data/recortes.json`: ID estável, fonte, página física do PDF (base 1), folha/termo, relações sustentadas por ID, descrição, caminho, estado e data de revisão.
- Registre a imagem de origem e suas dimensões, coordenadas do retângulo em pixels `[x, y, largura, altura]` a partir do canto superior esquerdo, método de renderização/extração e hashes SHA-256 do original, da imagem-base e do recorte. Não misture coordenadas de imagem extraída com coordenadas da página renderizada. Ao usar imagem extraída, confira sua correspondência à página.
- Reutilize o mesmo recorte entre os perfis e vínculos pertinentes. Cada relação precisa citar a fonte que o recorte representa. Não associe imagens apenas por nome ou por proximidade no documento; preserve vínculos registrais, leituras incertas e hipóteses.
- Exiba miniatura legível, ampliação acessível, descrição alternativa, fonte, página/termo, vínculo e respectivo estado, além de link para o PDF completo na página correta. Apresente transcrição somente se realizada, distinguindo-a de descrição e interpretação.
- Prefira renderização fiel com `pdftoppm` e corte convencional. Imagens já extraídas de digitalizações podem ser aproveitadas após conferência. Não use geração de imagens, reconstrução de texto, remoção de marcas ou retoques para fabricar screenshots documentais.
- Quando faltar imagem, renderizador, legibilidade ou revisão, registre a pendência e mantenha o link do original. Não apresente placeholders como capturas reais nem prometa recortes para relatos sem documento. Derivados privados seguem a proteção dos originais: servir localmente por ID, sem copiá-los para `public/` ou publicação estática.
- Confira arquivos, limites do recorte, hashes, página, associação a relações e carregamento no perfil. Alteração do original exige nova conferência antes de reutilizar o derivado.
