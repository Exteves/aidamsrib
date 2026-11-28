# Caixa de entrada inicial

Coloque aqui **todos os documentos que você tem sobre a família**, do jeito que estiverem: certidões, fotos, PDFs, documentos escaneados, áudios de entrevistas, árvores exportadas (GEDCOM), cartas e anotações. Pode criar subpastas e manter os nomes originais.

Também dá para enviar pelo navegador: peça ao agente "Quero enviar meus documentos" e arraste os arquivos na página **Enviar documentos** do site local.

Depois, peça ao agente:

> Quero criar a árvore genealógica da minha família. Coloquei meus documentos na pasta inbox.

O agente começa com uma entrevista curta, uma pergunta por vez, sobre a família e o que você quer descobrir. Depois faz o inventário, lê os documentos (inclusive por OCR), propõe a pessoa raiz, as pessoas e os parentescos encontrados, com a evidência de cada um, e só grava depois da sua confirmação. Os arquivos são movidos para a pasta da nova árvore (`trees/<identificador>/inbox/`) com os bytes preservados.

Esta pasta (`inbox/`) é ignorada pelo Git: nada do que você colocar aqui vai para o GitHub.
