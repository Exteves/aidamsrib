# Artefatos de genealogia

O artefato abre em um diagrama de ascendência com cartões por geração e linhas de evidência. Cada cartão abre o perfil correspondente, com fatos, vínculos e referências às fontes. Todas as exportações usam o mesmo modelo do projeto e funcionam offline em um HTML. A aplicação Astro em `site/` serve à pesquisa local.

## Preparar o recorte

1. Identifique a genealogia. Se o escopo ainda estiver aberto, pergunte se o usuário prefere **a árvore inteira ou a ascendência de uma pessoa escolhida**. Para um ramo, confirme a pessoa de partida pelo nome e, se houver homônimos, pelos vínculos ou fatos registrados. Em seguida, pergunte se ele quer toda a ascendência registrada desse ramo ou um limite de gerações. Faça uma pergunta por vez e aproveite as respostas já dadas.
2. Simule com `npm run artefato -- gerar --arvore trees/<id>` e acrescente `--toda-arvore` para a árvore inteira ou `--ramo <id>` para um ramo ascendente. No ramo, `--geracoes <n>` limita as gerações exportadas, contando a pessoa de partida como primeira. A seleção manual usa `--pessoa <id>` repetido na ordem desejada, começando pela pessoa de partida. Use `--titulo` se o usuário indicar um título.
3. Apresente a pessoa inicial, a cobertura simulada e o resumo, e obtenha confirmação para gravar. Rode o mesmo comando com `--gravar`. O arquivo fica em `research/exports/artifact-<versão>/dist/index.html`, dentro da genealogia. Confira o diagrama, os perfis e os títulos e localizadores das fontes, que também podem identificar pessoas. Use o HTML gerado como o artefato em qualquer assistente.
4. O exportador preserva o estado da evidência e apresenta filiações e uniões entre pessoas selecionadas. As referências mostram títulos e localizadores. Originais, recortes, caminhos locais, URLs de fontes, notas de pesquisa e sessões ficam no acervo. Obtenha autorização para a audiência pretendida antes de publicar dados de pessoas vivas.

## Resumo da história

O artefato da árvore abre com o título e um resumo de dois a quatro parágrafos curtos sobre o recorte.

- **Conteúdo:** use só registros das pessoas incluídas: nascimentos, casamentos, óbitos, residências e propriedades, com ano e lugar como foram escritos. Siga as gerações, da mais antiga à pessoa de partida.
- **Evidência:** escreva relatos como relatos ("segundo o relato de…", "segundo um questionário atribuído a…") e diga quais uniões ou filiações ainda são hipóteses. Nunca transforme uma hipótese em fato nem ligue pessoas por sobrenome.
- **Privacidade e delicadeza:** não inclua dados de pessoas de fora do recorte, códigos locais, caminhos, notas de pesquisa ou alegações delicadas sobre a família. Pessoas vivas aparecem só com o que a audiência autorizada já vai ver no artefato.
- **Revisão:** o texto aparece na simulação. Mostre-o ao usuário e só grave depois da confirmação.

## Cartas, casal e filho

Cada pessoa aparece na árvore com o retrato da sua carta Até Adão, o nome e os anos. O casal fica lado a lado, ligado por uma barra, e uma linha desce até o filho na geração de baixo. As linhas seguem o estado da evidência da filiação.

Ao tocar numa pessoa, a carta dela entra no painel, a pessoa com quem teve o filho e o próprio filho se destacam, e as linhas do casal até o filho se desenham. O painel repete a família em miniatura: a pessoa e o parceiro em cima, o filho embaixo. Logo abaixo vem a união registrada com o seu estado, ou o aviso de que não há registro de união no recorte. Os links de pessoas da página e da linha do tempo abrem a mesma carta.

## Linha do tempo com mapa

A página **Linha do tempo** do site (`/trees/<id>/timeline/`) e o artefato usam o mesmo gerador, `scripts/timeline_map.py`. Para cada década com eventos datados, o mapa marca os lugares e a lista mostra pessoa, evento, data, local citado, estado da evidência e fontes. O botão **Reproduzir** avança uma década a cada 3,2 segundos, ou mais quando a década tem mudanças, óbitos ou saídas para animar. Também dá para escolher a década na régua ou com os botões de década anterior e próxima. Sem JavaScript, todas as décadas aparecem de uma vez.

- **Posições:** o ponto fica na sede atual do município citado imediatamente antes da UF, pela base do IBGE em `geodata/`. Distritos, fazendas e bairros permanecem no texto do local. O nome é comparado sem acentos e maiúsculas, mas sem outras correções. Um nome que não corresponde a um município atual daquela UF (por exemplo, "Barra do Rio Grande") aparece no centro do estado, com contorno tracejado, assim como um local que cita só a UF. Um país estrangeiro aparece no centro do país. O país precisa estar escrito no fim do local, e a UF sozinha não implica Brasil. Uma trajetória relatada com `→` marca cada lugar, em ordem.
- **Décadas:** um evento entra na década que contém todo o seu intervalo de datas. Datas ausentes ou que atravessam décadas ficam na lista recolhida "Eventos sem década delimitada". Eventos sem data nem local são apenas contados.
- **Setas:** vão de um registro da pessoa ao registro seguinte dela em outro lugar, e o retrato da pessoa percorre a seta quando a década chega. Mostram a ordem dos registros. Não comprovam o caminho, a data da mudança, a residência nem a migração. A lista "Mudanças de lugar entre registros" repete cada seta em texto, com os dois registros.
- **Pessoas ao longo das décadas:** cada pessoa aparece a partir do primeiro registro com lugar e fica no último lugar registrado até o óbito registrado. Na década do óbito, aparece com † e se apaga. Sem óbito registrado, sai 90 anos depois do nascimento ou depois do último registro, sem †. Numa década sem registro, o anel fica tracejado: é uma presunção, não um registro. O nascimento de um filho conta como registro da mãe no lugar do nascimento, e um casamento com data e lugar conta para os dois cônjuges.
- **Retratos:** são a ilustração da carta Até Adão de cada pessoa (`site/scripts/portraits.mjs`, a partir do mesmo gerador das cartas). Seguem as regras da carta: a figura usa só registros documentados ou relatados e é uma interpretação gráfica de época. Sem Node disponível, o mapa mostra as iniciais.
- **Escopo do artefato:** simule com `npm run artefato -- linha-do-tempo --arvore trees/<id>` e acrescente `--toda-arvore`, `--ramo <id>` (com `--geracoes <n>` opcional) ou `--pessoa <id>` repetido. Use `--titulo` se o usuário indicar um título. Após a confirmação, grave com `--gravar`. O arquivo fica em `research/exports/timeline-<versão>/dist/index.html`, é um HTML único com fonte, mapa e script embutidos e funciona offline.
- **Privacidade:** datas e lugares de pessoas vivas identificam a família. Siga as mesmas regras de audiência do artefato da árvore.

## Hospedar no assistente em uso

- **Claude Code:** use a ferramenta nativa de artefatos quando estiver disponível. Use o HTML exportado como conteúdo do artefato e confira a prévia e a configuração de compartilhamento antes de entregar o link. [Artefatos no Claude](https://support.claude.com/en/articles/17153992-what-are-artifacts-and-how-do-i-use-them) · [Acesso a artefatos compartilhados](https://support.claude.com/en/articles/9547008-share-artifacts)
- **Codex:** quando ChatGPT Sites estiver disponível, prepare uma implantação estática em uma pasta de projeto exclusiva. Copie apenas o `dist/index.html` aprovado e deixe a ferramenta Sites criar a configuração de hospedagem nessa pasta. Use o endereço publicado da versão aprovada com a audiência escolhida pelo usuário. [Publicar e compartilhar Sites](https://learn.chatgpt.com/docs/sites/publishing-and-sharing)
- Se a ferramenta nativa estiver indisponível ou a audiência necessária não puder acessar o artefato, informe o que falta e apresente o HTML local para conferência. A URL de uma prévia do editor ou do servidor local serve apenas para revisão.

Antes de hospedar, confirme com o usuário a versão do HTML e o público autorizado. Após hospedar, confira o destino e o nível de acesso. Para um link privado, confirme que o destinatário recebeu acesso na própria plataforma. Ter um link e ter permissão de leitura são coisas distintas.

## Encaminhar pelo WhatsApp Web

1. Confirme com o usuário o contato ou grupo exato e mostre o texto com a URL final. A autorização para hospedar e a autorização para enviar a mensagem são decisões distintas.
2. Use a aba conectada do WhatsApp Web na sessão já ativa do navegador. Se houver QR code ou a sessão estiver desconectada, o login é feito pelo usuário. Use os controles visíveis da página para escolher o destinatário e preencher a mensagem. Para gerar um rascunho ou abrir uma conversa por número, use `npm run artefato -- whatsapp --url <link>`, com `--telefone <número internacional>` se disponível. O comando gera texto e um atalho. [Clique para conversa no WhatsApp](https://faq.whatsapp.com/5913398998672934/?locale=pt_BR)
3. Confira o cabeçalho da conversa e o link no campo de mensagem. Envie apenas quando houver autorização explícita para aquele destinatário e conteúdo. Confira a mensagem na conversa após o envio. Se o resultado for incerto, verifique a conversa antes de tentar de novo. Quando o navegador conectado não estiver disponível, apresente o rascunho e o atalho para o usuário abrir.
