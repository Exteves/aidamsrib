---
name: investigate-person
description: Investigar nomes, biografias e parentescos na internet por pessoa, ramo ou árvore brasileira. Use para procurar nomes de solteira e de casada, testar hipóteses, retomar pesquisas periódicas e investigar pistas novas de documentos, entrevistas ou DNA.
---

# Investigar uma pessoa

## Escolher a pergunta

Ao concluir a entrevista com a árvore criada, comece pela pergunta prioritária da família. Ao adicionar alguém, receber um documento ou descobrir sobrenome, profissão, endereço ou localidade, retome as pessoas afetadas e o que a pista permite testar. Para DNA, siga o [fluxo privado](../../references/dna.md) e pesquise a conexão documental com o ramo sugerido. Respeite o escopo solicitado e a privacidade de pessoas vivas. Não envie a buscadores dados genéticos, contatos, identificadores privados ou dados de pessoas vivas sem autorização específica.

1. Confirme árvore e IDs. Consulte `npm run pesquisa -- --arvore trees/<id> fila` e `npm run pesquisa -- --arvore trees/<id> cobertura`. Use `--pessoa p001` em ambos para um perfil. A cobertura lista também pessoas sem tarefa. Uma busca associada a uma tarefa familiar pode ter consultado apenas um dos nomes. Leia a consulta e o alcance antes de contar a pessoa como pesquisada.
2. Para a árvore inteira, percorra a fila e depois os demais IDs, inclusive pessoas desconectadas, uma vez por ID. Para um ramo, delimite as relações que o definem. Em revisões periódicas, retome lacunas, acervos atualizados, variantes novas ou cobertura incompleta. Registre o motivo da repetição. Combine a frequência com o usuário antes de agendar. Uma data planejada não executa a busca.
3. Confira o [índice local e o dossiê](../../references/acervo-pesquisavel.md) antes de buscar fora. Leia o contexto da pessoa, fontes e histórico completo das tarefas relevantes. Delimite uma pergunta verificável, por exemplo “Quem eram os pais da noiva no casamento de 1912 em Itu?”. Escolha o documento capaz de distinguir candidatos.

## Reconstruir os nomes usados ao longo da vida

Anote cada grafia literal, período, lugar, fonte e grau de evidência. Diferencie nome documentado, relato familiar e combinação criada só para buscar. Considere apelidos, iniciais, omissões, acentos e grafias antigas.

**Ao investigar uma mulher, verifique sempre o possível nome de solteira**, mesmo quando só o nome de casada aparece na ficha. Procure o nascimento ou batismo, a habilitação e o assento de casamento, averbações e registros dos filhos. Compare com óbito, inventários e jornais. Confira a filiação e a redação que indica o nome adotado. Para cada união, divórcio ou viuvez, investigue manutenção, acréscimo, substituição ou retomada de sobrenomes. Aplique a mesma análise a qualquer pessoa com indícios de mudança de nome.

- Pesquise as formas anteriores e posteriores nas respectivas épocas e também fora delas, pois um registro tardio pode usar o nome de nascimento.
- Quando faltar o nome anterior, combine prenomes com localidade, pais ou cônjuge conhecidos. Teste sobrenomes parentais com apoio nas fontes. Não deduza o nome de solteira removendo o último sobrenome ou o do cônjuge. Guarde combinações conjecturais nas consultas, fora de `nomes_alternativos`.
- Exemplo fictício. Se um jornal cita “Ana de Sousa Lima” e o marido “João Lima”, tente `"Ana de Sousa Lima" "Itu"`, `"Ana" "João Lima" "Itu"` e a variante Souza. Verifique no casamento se Lima já fazia parte do nome anterior. Mesmo uma grafia idêntica pode pertencer a outra pessoa.

## Pesquisar, confrontar e registrar

Execute as buscas no navegador ou ferramenta de pesquisa disponível. Use Google com nomes entre aspas e depois filtros mais amplos, FamilySearch com registros indexados, catálogo, imagens e texto integral conforme a cobertura. Consulte registros civis e paroquiais, Hemeroteca, diários oficiais, livros e arquivos profissionais segundo o [lugar, época e pergunta](../../references/genealogia-brasileira.md). Em migrações, confira as duas localidades. Quando a linha direta travar, procure cônjuges, irmãos e testemunhas.

Abra a fonte encontrada. Confronte cronologia, lugares, filiação, profissão e relações. Separe homônimos, reproduções da mesma fonte e evidências contrárias. Uma ocorrência sem identificação fica como [menção](../../references/modelo-investigacao.md). Um trecho do buscador é uma pista. Se o acesso falhar, registre o bloqueio e retome o mesmo destino.

Reutilize a tarefa pertinente ou proponha uma nova, com pessoas, destinos, pergunta e próximo passo. Para cada consulta efetiva, acrescente data, acervo, período, consulta literal, URL ou localizador, cobertura, resultado e fontes disponíveis conforme o [fluxo de investigação](../../references/fluxo-investigacao.md). Distinga resultado negativo, acesso limitado e busca ainda não feita. Preserve o histórico. Simule o plano e peça confirmação antes de gravar.

Entregue cobertura por pessoa, variantes testadas, pistas com links, conflitos, lacunas e a próxima verificação. Para hipóteses com evidência nova, prepare uma decisão por proposta conforme [Adicionar membros](../add-family-members/SKILL.md#investigar-e-confrontar). Submeta pessoas novas ou possivelmente vivas à validação na conversa. Após atualização aprovada, [concilie os perfis afetados](../reconcile-familysearch/SKILL.md).
