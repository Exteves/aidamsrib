# Testes de DNA na genealogia

A pergunta inicial é “Você ou alguém da família já fez um teste de DNA para genealogia?”. Aceite “não sei” e a opção de pular. Conte pessoas distintas e testes separadamente. Por teste, confirme a pessoa, o laboratório, o ramo a investigar (inclusive “por identificar”) e se já existe kit no GEDmatch. Um ramo desejado é uma pergunta de pesquisa. Reutilize respostas anteriores. Registre os relatos na entrevista e a pergunta no plano de pesquisa. Se o titular ainda não tiver perfil, aguarde a revisão da identidade antes de vincular o teste.

## Executar a transferência pelo navegador

1. Trabalhe com um titular por vez. Confira o registro privado, a conta e os kits existentes antes de baixar ou enviar. Peça autorização específica para acessar os resultados e baixar o arquivo. Para terceiros, confirme também a autorização do titular para cada uso. O usuário faz login e resolve verificações no navegador.
2. Na [Genera](https://www.genera.com.br/ajuda/como-eu-tenho-acesso-aos-dados-brutos-de-minha-analise/), confira o perfil selecionado. Em **Meu Perfil**, use **Baixar dados brutos em CSV**. Salve o original em `trees/<id>/research/dna/<teste>/` com acesso privado. Se vier compactado, preserve o original e extraia somente o CSV esperado. Confira titular e procedência com o usuário. Registre o arquivo pelo plano abaixo. O hash identifica o arquivo, não valida a identidade nem a compatibilidade.
3. Se já houver kit, registre o número verificado e prossiga para as correspondências. Caso contrário, abra [GEDmatch](https://www.gedmatch.com/), entre na opção de upload de DNA e confira se o formulário aceita a origem e o formato disponíveis. Se houver dúvida ou incompatibilidade, registre o bloqueio em pesquisa e consulte o suporte do portal. Preserve a origem real do exame.
4. Apresente ao usuário o titular, o arquivo exato, a conta de destino e as opções atuais de privacidade, inclusive de comparação com investigações policiais. O usuário escolhe a visibilidade, lê e aceita os termos. Confirme a autorização para enviar aquele arquivo ao GEDmatch antes de anexá-lo. Com a autorização e o formato aceito, selecione o CSV conferido, envie pelo formulário e acompanhe o resultado. Registre no plano o número atribuído após confirmação. Se a sessão cair, verifique a lista de kits antes de repetir. Se o navegador impedir a seleção local, acompanhe o usuário na seleção e confira o resultado. Diferencie envio, processamento e resultados disponíveis. [Condições do GEDmatch](https://www.gedmatch.com/terms-of-service-november-22-2024/)
5. Com autorização para consultar as correspondências, revise o Busca Parentes da Genera e o One-to-Many do GEDmatch com o usuário. Use resultados que ele selecionar e puder guardar, respeitando as condições de cada portal. Evite coleta em massa. Registre nome ou alias e e-mail quando disponíveis, portal e data. Um contato pode administrar vários kits. Confira contatos já agendados ou respondidos, inclusive em outros testes, antes de criar uma nova abordagem.

## Registro local e próximas ações

Prepare uma lista em `trees/<id>/research/dna/plan.json`. Exemplo fictício com um teste e uma pista:

```json
[
  {
    "id": "d01",
    "pessoa": "p001",
    "laboratorio": "Genera",
    "ramo": "avó materna",
    "pistas": [
      {"id": "m01", "portal": "Genera", "data": "2026-04-01", "nome": "Exemplo", "email": "pista@example.org"}
    ]
  }
]
```

Use IDs locais opacos e estáveis por teste e pista. Cada teste pode ter zero ou mais pistas. Acrescente `csv` com o caminho relativo à árvore e `gedmatch` com o número confirmado quando disponíveis. Use `portal` igual a `Genera` ou `GEDmatch`. Reutilize a mesma identificação ao complementar o registro.

Simule com `npm run dna -- --arvore trees/<id> --plano trees/<id>/research/dna/plan.json`. Confira as contagens e apresente as ações propostas. Após confirmação, repita com `--gravar`. Confira `research/dna/register.json` e a fila de pesquisa. O comando registra dados locais com histórico. A transferência ocorre no navegador. Proteja também históricos e backups. Mantenha dados brutos, identificadores externos e contatos fora do Git, do site e dos artefatos.

Para investigar o ramo de uma correspondência, use [Investigar uma pessoa](../skills/investigate-person/SKILL.md) com os ancestrais identificados e as informações familiares autorizadas. Preserve a identidade do contato.

Antes de escrever, consulte a pista pelo teste e ID da tarefa. Proponha uma mensagem breve perguntando por nomes de avós, localidades e períodos conhecidos. Só envie com autorização explícita para o destinatário e texto. Registre o retorno pelo [fluxo de investigação](fluxo-investigacao.md). Compare ramos alternativos com fontes documentais. A correspondência sustenta uma hipótese de parentesco, sem estabelecer o grau nem criar filiação.

Veja a [central privada](research-center.md) para medidas por pista, grupos de correspondências, duplicatas e histórico de contato.
