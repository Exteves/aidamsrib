# Site compartilhado — AIdam’s Rib

Aplicação única Astro com Three.js para todas as genealogias brasileiras do repositório. Astro instalado: **7.4.13**, com versão resolvida em `package-lock.json`.

## Executar

Na raiz do repositório:

```sh
npm run site:install
npm run site:dev
npm run site:test
npm run site:build
npm run site:preview
```

O build valida todas as genealogias antes de gerar as páginas. Use a versão de Node compatível com o Astro instalado.

## Dados e rotas

`lib/genealogies.js` descobre `../trees/<id>/data/arvore.json`. Os campos obrigatórios são `id` (igual à pasta), `titulo` e `raiz` existente em `pessoas.json`; `pessoas.json`, `relacoes.json` e `fontes.json` são obrigatórios. Tarefas, hipóteses, conciliação e histórico do Registro Civil ausentes têm estados vazios explícitos. Reinicie o desenvolvimento após adicionar árvores.

- `/`: catálogo.
- `/trees/<id>/`: Landscape e Fan Chart.
- `/trees/<id>/people/<pessoa>/`: perfil individual.
- `/trees/<id>/research/`: ações e buscas.
- `/trees/<id>/civil-registry/`: histórico do portal.
- `/trees/<id>/documents/<fonte>` e `/trees/<id>/excerpts/<recorte>`: acervo local.

O contexto é explícito; IDs iguais em árvores diferentes não se confundem. `AIDAMS_TREES_DIR` permite selecionar outro diretório privado de árvores, inclusive fixtures de teste. Nunca coloque originais em `public/`. O middleware de documentos funciona em desenvolvimento e prévia; um host estático isolado não serve o acervo privado. O build contém informações familiares e não está autorizado para publicação.

## Organização

`src/pages/` contém as rotas; `src/components/`, componentes compartilhados; `src/lib/`, modelos e URLs; `plugins/local-documents.js`, acesso confinado ao acervo; `tests/`, verificações sintéticas e locais. Os dados canônicos continuam em `trees/`, gerenciados pelos comandos do harness.

Para reproduzir recortes já revisados, selecione explicitamente a genealogia: `npm --prefix site run evidence:generate -- --arvore <id>`. Siga o [protocolo documental](../references/leitura-documental.md); esse comando não substitui conferência visual.

Endereços anteriores de perfis e pesquisas redirecionam quando há uma única árvore. Com várias, conduzem ao catálogo. Links antigos de documentos só redirecionam quando a árvore é inequívoca; do contrário solicitam seleção. Não há associação automática entre pessoas de árvores diferentes.

## Catálogo documental

`/trees/<id>/sources/` lista fontes compartilhadas e contagens de pessoas vinculadas e menções sem identidade confirmada. `/sources/<fonte>/` apresenta o original, transcrições registradas nas citações de `afirmacoes.json`, textos por página do manifesto documental e arquivos textuais `.txt`/`.md`. Ausência e cobertura parcial ficam explícitas; OCR não recebe revisão automática. O conteúdo é renderizado como texto, nunca HTML fornecido pelo documento.

As contagens deduplicam IDs de pessoas citadas diretamente, nas relações, participantes dos eventos, pessoas referenciadas em observações importadas e candidatos confirmados das menções. São vínculos catalogados, não um censo completo de nomes no original. Nomes não identificados têm páginas `/mentions/<mencao>/`, preservando trecho, localizador e candidaturas; não criam membros na árvore. Menções repetidas não são fundidas por grafia.

Para completar a catalogação, registre menções e transcrições pelos planos e comandos de investigação existentes, com revisão e histórico. O site apenas apresenta esses registros. Esta implementação não transcreve automaticamente o acervo nem altera identidades existentes.
