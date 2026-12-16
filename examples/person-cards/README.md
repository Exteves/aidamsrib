# Exemplos fictícios do baralho Até Adão

Estas quatro pessoas foram inventadas para mostrar como a carta muda com a época, o ofício e os dados disponíveis. Rosa, Baltasar e Luz têm cabelo, olhos, pele, bigode e estatura registrados, e a figura acompanha esses traços. Sol não tem sexo nem traços registrados: aparece com cabelo neutro e nas cores da gravura. Rosa tem batismo registrado, por isso a cruz ao lado da data e do local do óbito, no rodapé. Os blocos do corpo são marcados por ícones, sem rótulo escrito: martelo para a profissão, olho para a aparência, broto para o resumo da vida e troféu para as conquistas; o sexo aparece pelo símbolo ♀ ou ♂. Os estados de evidência também são simulados. Rosa, Baltasar e Luz também têm resumo da vida e conquistas: os itens em relato ou hipótese mostram de onde vêm, e a conquista de Luz, em hipótese, leva “(?)”. Todas as cartas têm o mesmo tamanho, na proporção da carta padrão de 63 × 88 mm; nomes, lugares e resumos longos usam letra menor, sem passar do mínimo legível na impressão. A exportação com `--print` gera a versão para gráfica, com 3 mm de sangria.

Todas as cartas compartilham o [verso](back.svg):

![Verso do baralho Até Adão](back.svg)

| [Rosa dos Linhos](seamstress.svg) | [Baltasar do Vale](farmer.svg) | [Luz do Carmo](journalist.svg) | [Sol](sparse.svg) |
| --- | --- | --- | --- |
| ![Carta de Rosa, costureira do século XIX](seamstress.svg) | ![Carta de Baltasar, agricultor do século XX](farmer.svg) | ![Carta de Luz, jornalista contemporânea](journalist.svg) | ![Carta de Sol, pessoa sem época, profissão ou sexo registrados](sparse.svg) |

O [conjunto de fichas fictícias](people.json) alimenta o mesmo gerador usado nos perfis. O teste de exportação compara cada SVG com o resultado do gerador.
