# Spec: cenários temáticos nas cartas Até Adão

Estado: proposta, para implementar
Área: `site/src/lib/person-card-art.mjs`, `site/src/lib/person-card.mjs`, exemplos em `examples/person-cards/`

## Resumo

Hoje toda carta ao ar livre usa o mesmo fundo: o sol e os morros de `hills()`. A ocupação muda só a pose (lavoura, costura, leitura) e o selo do canto (`emblem()`). Numa família que saiu da roça para a cidade, isso apaga a mudança mais visível entre as gerações: os bisavós lavradores e os netos metalúrgicos, eletricistas ou programadores aparecem no mesmo campo.

A proposta separa o **cenário** (o fundo atrás da figura) da **cena** (a pose). Quem viveu da lavoura continua com o campo. Quem tem ocupação urbana registrada ganha um fundo que mostra o lugar desse trabalho: a cidade, o comércio, a fábrica, o hospital, o instituto de pesquisa agrícola. A figura, o traje, o texto e o tamanho da carta não mudam.

Um protótipo privado, feito com cartas de uma família real a partir dos PNG renderizados, confirmou o efeito: o retrato fica igual e só o fundo muda. Esta spec descreve a versão do gerador SVG, sem dados de nenhuma família.

## Princípios

1. **O cenário vem só de registros**, como a figura. Valem a ocupação (`ocupacao` da ficha ou eventos `ocupacao`) e a residência (eventos `residencia_habitual`) com estado `documentado` ou `relato`. Hipótese ou sem avaliação não muda o fundo. É a mesma regra de `reliable` usada hoje para a ocupação.
2. **Sem registro, o fundo é o de hoje.** `hills()` continua sendo o padrão. Nenhuma carta existente muda se a ficha não tiver ocupação urbana registrada.
3. **A lavoura mantém o campo.** `farming` usa sempre `hills()`, em qualquer época, mesmo que a pessoa tenha morado numa cidade.
4. **O cenário ilustra o tipo de lugar, não o lugar exato.** Não há marcos de cidades específicas no gerador (veja "Fora do escopo").
5. **A ilustração continua sendo interpretação de época.** A paleta segue `periods[era]`. Uma fábrica de 1950 e uma de 2010 usam a mesma silhueta com cores de período diferentes.
6. **Nada no texto da carta muda.** O cenário não acrescenta palavras, rótulos nem fatos. A profissão continua aparecendo só pela linha do martelo, vinda da ficha.

## Cenários

Cada cenário é uma função pura `(palette) => string SVG`, desenhada na janela 300 × 300 de `renderCardArt`, no mesmo traço de gravura: preenchimentos chapados, contorno `ink` de 1,2 a 1,7, cortes claros com `cuts(..., paper)`. A figura ocupa o centro e a metade de baixo, então o desenho importante fica nos terços laterais e no céu.

| Cenário (`setting`) | Quando | O que desenha | Selo (`emblem`) |
| --- | --- | --- | --- |
| `fields` (atual) | lavoura, sem ocupação, ocupação desconhecida | sol, morros, folhagem | nenhum |
| `city` | ocupação urbana sem cenário próprio, ou residência urbana registrada com ocupação não rural | prédios de alturas variadas com janelas em grade, chão gramado | conforme a ocupação |
| `city-night` | tecnologia da informação, programação, dados, telecomunicações | o mesmo `city`, com céu escuro, lua no lugar do sol, janelas acesas e estrelas em cruz | tela de computador |
| `commerce` | vendas, comércio, balconista, representante comercial, comerciante | sobrados com toldos listrados e portas de loja | etiqueta de preço |
| `industry` | metalúrgico, operário, torneiro, soldador, mecânico industrial, fábrica | galpões com telhado em dente de serra, chaminés de tijolo com fumaça | engrenagem |
| `power-lines` | eletricista, instalador, técnico em eletricidade | `city` com dois postes de madeira e fios em catenária cruzando o céu | raio |
| `hospital` | enfermagem, banco de sangue, hemocentro, laboratório clínico, técnico de saúde, médico, hospital | prédio baixo e largo com faixas de janelas, placa com gota ou cruz, duas árvores | gota (banco de sangue) ou cruz |
| `research-farm` | técnico agrícola, agrônomo, pesquisador agrícola, instituto agronômico | casarão de fazenda ao fundo, estufa, canteiros experimentais em faixas com estacas e plaquinhas | broto com lupa |
| `domestic` | diarista, doméstica, empregada doméstica, faxineira, cuidadora | `city` com prédios residenciais mais baixos e um varal entre eles | balde ou vassoura |
| `coffee-hills` | residência registrada em município cafeeiro sem ocupação urbana, aposentado(a) em cidade do interior | morros com fileiras de pés de café (bolinhas com frutos vermelhos), igreja matriz pequena num lado | xícara |

`coffee-hills` depende de uma lista pública de municípios, por isso entra numa segunda etapa (veja "Etapas").

### Regras de escolha

Implementar `settingFor({ scene, occupations, residences, era })`, chamada em `artFor()`:

1. Se `scene === 'farming'`, retorna `fields`.
2. Percorre as ocupações confiáveis na ordem da ficha. A primeira que casar com a tabela de padrões define o cenário. A tabela fica ao lado de `occupationScene()`, com os textos normalizados (sem acentos, minúsculas, `\b` no início), como hoje.
3. Sem ocupação urbana, mas com `residencia_habitual` confiável: se a ocupação registrada não for rural e a residência tiver um município, retorna `city`. Se não houver ocupação nenhuma, retorna `fields`. Morar numa cidade sem trabalho registrado não basta para tirar alguém do campo.
4. Com `era === 'early'` ou `'nineteenth'`, `city`, `city-night`, `power-lines` e `industry` caem para `commerce`, `commerce`, `commerce` e `industry`, respectivamente. Não desenhar prédios altos antes de 1900. `city-night` só existe para `contemporary` e cai para `city` em `mid-century`.
5. `child === true` mantém o fundo atual, como hoje.

A pose continua vindo de `occupationScene()`. Cenário e pose são independentes: um metalúrgico de braços cruzados na frente da fábrica é o caso comum.

### Espelhamento e variantes

`renderCardArt` espelha o fundo pela variante (`plate >= 2`). Os cenários novos precisam funcionar espelhados: nenhum texto, número ou letra no desenho (as placas usam só a gota, a cruz ou riscos). A lua e o sol ficam no mesmo ponto do sol atual (`cx 231, cy 74`), para que a composição com a cabeça não mude.

### Folhagem

A `foliage` do primeiro plano é rural. Ela fica em `fields`, `research-farm` e `coffee-hills` e sai dos cenários urbanos. Nos urbanos, o primeiro plano é uma faixa de chão (grama, calçada ou asfalto, conforme o cenário), com dois ou três cortes claros.

## Mudanças no código

1. **`person-card-art.mjs`**
   - Novas funções de cenário: `city(p, { night })`, `commerce(p)`, `industry(p)`, `powerLines(p)`, `hospital(p, { mark })`, `researchFarm(p)`, `domestic(p)` e, na etapa 2, `coffeeHills(p)`.
   - Nova `settingFor()` com a tabela de padrões. Exportar para teste.
   - `renderCardArt` recebe `setting` (padrão `''`, que significa o comportamento atual). Se `setting` for vazio, a função se comporta exatamente como hoje.
   - `emblem()` ganha os desenhos: tela, etiqueta, engrenagem, raio, gota, cruz, broto com lupa, balde, xícara. O selo de cenário só aparece quando `occupationScene()` não tiver selo próprio (livros, desenho, música têm prioridade).
   - Uma paleta noturna derivada de `contemporary` para `city-night` (céu `#2e3a4e`, janelas acesas `#f0c86e`, lua `paper`).
2. **`person-card.mjs`**
   - `artRecords()` passa a devolver `residences`: eventos `residencia_habitual` com local e estado.
   - `artFor()` calcula o cenário e o passa a `renderCardArt`.
   - A `<desc>` do SVG passa a dizer qual cenário foi usado e por quê ("cenário: fábrica, pela ocupação registrada"), junto do grau de evidência que já vai ali.
3. **`renderPortrait()`** usa o mesmo cenário, para que o avatar da linha do tempo e a carta combinem.
4. **Sem mudança de esquema.** `ocupacao` e `residencia_habitual` já existem. Não há migração.

## Exemplos fictícios

Acrescentar a `examples/person-cards/people.json` quatro pessoas inventadas, com SVG em `examples/person-cards/` e linha no README da pasta:

- uma metalúrgica de meados do século XX (cenário `industry`, selo engrenagem);
- um eletricista contemporâneo (`power-lines`, raio);
- uma programadora contemporânea (`city-night`, tela);
- um técnico agrícola de instituto de pesquisa, nascido em 1950 (`research-farm`, broto com lupa).

Manter Baltasar do Vale (agricultor) no campo, como contraste. Nenhum nome, lugar ou dado de família real entra nos exemplos.

## Testes

Em `site/tests/person-card.test.js`:

- ocupação urbana documentada muda o fundo e o selo, e o texto da carta fica byte a byte igual ao de antes;
- ocupação em hipótese ou sem avaliação não muda o fundo;
- `farming` fica em `fields` mesmo com residência urbana registrada;
- residência urbana sem ocupação não muda o fundo;
- `era` `nineteenth` nunca desenha prédios altos nem a cidade à noite;
- `child` mantém o fundo atual;
- a carta continua com 360 × 503 e o SVG continua válido com variante espelhada;
- `settingFor()` cobre cada linha da tabela, com e sem acentos.

O teste de exportação (`person-card-export.test.js`) volta a comparar os SVG dos exemplos com o gerador, incluindo os quatro novos.

Rodar `npm test` e `npm run lint` na raiz e os testes do `site/`.

## Critérios de aceite

- Uma árvore sem ocupação urbana registrada gera exatamente as mesmas cartas de antes.
- Numa árvore com avós lavradores e netos com profissões urbanas, os avós ficam no campo e os netos aparecem nos cenários da tabela.
- A figura, o traje, a posição do rosto, o texto e o tamanho não mudam por causa do cenário.
- A versão de gráfica (`--print`) continua com sangria correta e sem elementos cortados no fundo.
- O perfil e o avatar mostram o mesmo cenário.

## Etapas

1. Cenários por ocupação: `city`, `city-night`, `commerce`, `industry`, `power-lines`, `hospital`, `research-farm`, `domestic`, com testes e exemplos.
2. `coffee-hills` e outros cenários regionais a partir de `geodata/`: uma lista pública de municípios por vocação agrícola (por exemplo café, cana, gado), com fonte e licença registradas no `geodata/README.md`. Sem essa lista, o cenário não entra.

## Fora do escopo

- **Marcos de cidades** (torres, catedrais, pontes). Seriam reconhecíveis, mas exigem um cadastro público por município, revisão de cada desenho e cuidado para não sugerir onde uma pessoa viva mora. Pode virar uma spec própria, sempre como escolha explícita do usuário na árvore.
- **Profissão ou cidade de pessoas vivas.** O gerador já imprime o que está na ficha. Esta spec não muda isso, mas o fundo urbano torna a profissão mais visível. A orientação da skill `generate-person-card` deve lembrar que dados de vivos só entram na ficha com autorização, e que a carta de uma pessoa viva pode ficar sem ocupação para continuar discreta.
- Fotografias, rostos reais ou qualquer semelhança física além dos traços registrados.

## Documentação a atualizar

- `skills/generate-person-card/SKILL.md`, seção "Interpretar a ilustração": acrescentar o item **Cenário**, com as regras acima, e o lembrete sobre pessoas vivas.
- `examples/person-cards/README.md`: os quatro exemplos novos.
