---
name: generate-family-artifact
description: Gerar, hospedar ou encaminhar pelo WhatsApp um artefato da árvore genealógica existente. Use quando o usuário pedir uma árvore interativa para familiares, um recorte de ramo, a linha do tempo da família com mapa ou a publicação de um HTML já exportado.
---

# Gerar artefato genealógico

## Gerar o HTML

1. Identifique a árvore e aproveite as preferências já registradas. Se faltar o escopo, pergunte se o usuário quer a árvore inteira ou um ramo ascendente. Para um ramo, confirme a pessoa de partida e se há limite de gerações. Faça uma pergunta por mensagem.
2. Leia [Preparar o recorte](../../references/artifacts.md#preparar-o-recorte). O artefato abre com o título e um resumo da história do recorte. Abaixo vêm a árvore com as cartas Até Adão, o casal ligado ao filho, e a linha do tempo com mapa do mesmo escopo.
   - Escreva o resumo só com os registros das pessoas do recorte, seguindo [Resumo da história](../../references/artifacts.md#resumo-da-história). Grave-o em `trees/<id>/research/artifacts/<nome>-resumo.txt` e passe com `--resumo`. Sem o arquivo, o gerador monta um resumo automático com os registros.
   - Simule com `npm run artefato -- gerar`. Mostre a pessoa de partida, a quantidade de pessoas e fontes e o resumo impresso na simulação, e confirme a gravação desse recorte e desse texto. Confira o HTML completo gravado antes de entregá-lo.
3. Para a **linha do tempo com mapa**, use `npm run artefato -- linha-do-tempo` com o mesmo escopo, conforme [Linha do tempo com mapa](../../references/artifacts.md#linha-do-tempo-com-mapa). Mostre na simulação as décadas, os lugares no mapa e os eventos que ficaram fora da animação. Explique que cada ponto é a sede atual do município citado e que um lugar sem posição exata aparece no estado ou no país. Não corrija nem resolva lugares para melhorar o mapa.
4. Use o HTML produzido pelo gerador como versão final em qualquer assistente. O modelo versionado já contém o diagrama, a busca, os perfis e as referências às fontes. Explique que este é um recorte do site local e que originais, recortes de evidência, tarefas e relatórios ficam no acervo. Para um pedido de geração local, entregue o caminho do arquivo verificado e a cobertura.

## Hospedar ou encaminhar

- **Hospedar.** Identifique a versão exata já aprovada e confirme a audiência autorizada. Reutilize o HTML existente quando ele corresponder ao pedido. Siga [Hospedar no assistente em uso](../../references/artifacts.md#hospedar-no-assistente-em-uso) e entregue o link somente depois de verificar a publicação e o acesso. Na ausência de hospedagem compatível, entregue o HTML local.
- **WhatsApp.** Reutilize um link hospedado aprovado e confira se o destinatário pode abri-lo. Siga [Encaminhar pelo WhatsApp Web](../../references/artifacts.md#encaminhar-pelo-whatsapp-web). Mostre a mensagem e obtenha autorização de envio para o contato ou grupo exato. Se só for possível preparar a mensagem, entregue o rascunho e indique o que falta para enviá-la.
