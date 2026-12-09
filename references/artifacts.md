# Artefatos de genealogia

O artefato é uma árvore navegável em HTML com perfis, fatos, vínculos e referências às fontes do recorte. O arquivo funciona sozinho, inclusive offline. A aplicação Astro em `site/` continua disponível para a pesquisa local.

## Preparar o recorte

1. Identifique a genealogia e as pessoas que o usuário quer incluir. Simule com `npm run artefato -- gerar --arvore trees/<id> --pessoa <id>` e repita `--pessoa` conforme o recorte. Para exportar a genealogia inteira, use `--toda-arvore`. Use `--titulo` se o usuário indicar um título.
2. Apresente a cobertura e obtenha confirmação para gravar. Rode o mesmo comando com `--gravar`. O arquivo fica em `research/exports/artefato-<versão>/dist/index.html`, dentro da genealogia. Revise o HTML resultante, inclusive os títulos das fontes e os localizadores, pois também podem identificar pessoas.
3. O exportador preserva o estado da evidência e apresenta filiações e uniões entre pessoas selecionadas. As referências mostram títulos e localizadores. Originais, recortes, caminhos locais, URLs de fontes, notas de pesquisa e sessões ficam no acervo. Obtenha autorização para a audiência pretendida antes de publicar dados de pessoas vivas.

## Hospedar no assistente em uso

- **Claude Code:** use a ferramenta nativa de artefatos quando estiver disponível. Use o HTML exportado como conteúdo do artefato e confira a prévia e a configuração de compartilhamento antes de entregar o link. [Artefatos no Claude](https://support.claude.com/en/articles/17153992-what-are-artifacts-and-how-do-i-use-them) · [Acesso a artefatos compartilhados](https://support.claude.com/en/articles/9547008-share-artifacts)
- **Codex:** quando ChatGPT Sites estiver disponível, prepare uma implantação estática em uma pasta de projeto exclusiva. Copie apenas o `dist/index.html` aprovado e deixe a ferramenta Sites criar a configuração de hospedagem nessa pasta. Use o endereço publicado da versão aprovada com a audiência escolhida pelo usuário. [Publicar e compartilhar Sites](https://learn.chatgpt.com/docs/sites/publishing-and-sharing)
- Se a ferramenta nativa estiver indisponível ou a audiência necessária não puder acessar o artefato, informe o que falta e apresente o HTML local para conferência. A URL de uma prévia do editor ou do servidor local serve apenas para revisão.

Antes de hospedar, confirme com o usuário a versão do HTML e o público autorizado. Após hospedar, confira o destino e o nível de acesso. Para um link privado, confirme que o destinatário recebeu acesso na própria plataforma. Ter um link e ter permissão de leitura são coisas distintas.

## Encaminhar pelo WhatsApp Web

1. Confirme com o usuário o contato ou grupo exato e mostre o texto com a URL final. A autorização para hospedar e a autorização para enviar a mensagem são decisões distintas.
2. Use a aba conectada do WhatsApp Web na sessão já ativa do navegador. Se houver QR code ou a sessão estiver desconectada, o login é feito pelo usuário. Use os controles visíveis da página para escolher o destinatário e preencher a mensagem. Para gerar um rascunho ou abrir uma conversa por número, use `npm run artefato -- whatsapp --url <link>`, com `--telefone <número internacional>` se disponível. O comando gera texto e um atalho. [Clique para conversa no WhatsApp](https://faq.whatsapp.com/5913398998672934/?locale=pt_BR)
3. Confira o cabeçalho da conversa e o link no campo de mensagem. Envie apenas quando houver autorização explícita para aquele destinatário e conteúdo. Confira a mensagem na conversa após o envio. Se o resultado for incerto, verifique a conversa antes de tentar de novo. Quando o navegador conectado não estiver disponível, apresente o rascunho e o atalho para o usuário abrir.
