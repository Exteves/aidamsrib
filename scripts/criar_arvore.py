#!/usr/bin/env python3
"""Cria uma genealogia nova em trees/<id>/, já válida, com histórico e permissões privadas.

Gera a estrutura padrão (data, sources, inbox, research), a pessoa raiz como relato da entrevista
(fonte f001 = entrevista.md), a conciliação inicial e os modelos de entrevista.md e pesquisa.md.
Simula por padrão; --gravar cria. Nunca sobrescreve um caminho existente.
"""
import argparse
from datetime import date
from pathlib import Path
import re
import sys

import genealogia as g
from migracoes import FORMAT

SLUG = re.compile(r'^[a-z0-9]+(?:-[a-z0-9]+)*$')
FOLDERS = ('data', 'sources', 'inbox', 'research/plans', 'research/config', 'research/captures', 'research/reports')
ROOT_SECTION = 'entrevista.md, Pessoa raiz e objetivo'


def interview(title, root_name, informant, today):
  return f"""# Entrevista inicial — {title}

Relatos colhidos na entrevista, com informante e data. Registre o que foi dito, sem deduções;
"não sei" também é resposta. Este arquivo é a fonte f001 e continua sendo complementado.

## Quem fala
- Informante: {informant or 'a registrar'}
- Data da entrevista: {today}
- Relação com a pessoa raiz: a registrar

## Pessoa raiz e objetivo
- Pessoa raiz: {root_name}
- Objetivo e alcance (linha direta, colaterais, ascendência, descendência): a registrar

## Pais e avós

## Origens e migrações (relato)

## Documentos disponíveis

## Contas nos portais
- FamilySearch: a registrar
- Registro Civil: a registrar

## Testes de DNA para genealogia
- Já houve testes na família? A registrar.
- Quantidade de pessoas e de testes, titular, laboratório e ramo a investigar por teste (relato): a registrar.

## Perguntas pendentes
"""


def research(title):
  return f"""# Plano de pesquisa — {title}

Buscas por ramo e evento: país/região, localidade histórica, período, pergunta, tipo de registro e
acervo candidato. Registre cobertura, resultados negativos e próximos passos.
"""


def build(tree_id, title, root_name, informant=None, scope=None, today=None):
  today = today or date.today().isoformat()
  g.require(SLUG.fullmatch(tree_id or ''), f'Identificador inválido: {tree_id!r} (use minúsculas, números e hífens)')
  g.require(title and title.strip(), 'Informe o título da genealogia')
  g.require(root_name and root_name.strip(), 'Informe o nome da pessoa raiz')
  source = {'id': 'f001', 'tipo': 'entrevista', 'titulo': 'Entrevista inicial',
    'procedencia': f'Relato de {informant.strip()}' if informant else 'Relato colhido na entrevista inicial', 'caminho': 'entrevista.md',
    'observacao': 'Registro vivo da entrevista, complementado ao longo da pesquisa; por isso não tem hash.'}
  person = {'id': 'p001', 'nome': {'valor': root_name.strip(), 'estado': 'relato', 'fontes': [{'id': 'f001', 'localizador': ROOT_SECTION}]}, 'eventos': []}
  data = g.migrate({'pessoas': [person], 'relacoes': [], 'fontes': [source]}, [])
  data['conciliacao']['cobertura']['descricao'] = 'Genealogia recém-criada; nenhuma consulta ao FamilySearch registrada.'
  data['arvore'] = {'id': tree_id, 'raiz': 'p001', 'titulo': title.strip(), **({'escopo': scope.strip()} if scope else {}),
    'publicacao_autorizada': False, 'formato_dados': FORMAT, 'atualizado_em': today}
  texts = {'entrevista.md': interview(title.strip(), root_name.strip(), informant and informant.strip(), today).encode(),
    'pesquisa.md': research(title.strip()).encode()}
  return data, texts


def create(root, title, root_name, informant=None, scope=None, write=False):
  root = root.absolute()
  g.require(not root.exists() and not root.is_symlink(), f'Caminho já existente: {root}; inspecione antes de criar ou alterar')
  data, texts = build(root.name, title, root_name, informant, scope)
  g.validate(data, root, check_files=False)
  files = g.outputs(data)
  if not write:
    return None, sorted([*texts, *files])
  # atomic_io sets umask 077: folders 0700 and files 0600, private like the rest of the tree.
  for folder in FOLDERS:
    (root / folder).mkdir(parents=True, exist_ok=True)
  for name, content in texts.items():
    g.atomic(root / name, content)
  g.validate(data, root)
  revision = g.commit(root, files, f'Criar a genealogia {root.name}', {name: None for name in files})
  return revision, sorted([*texts, *files])


def main(argv=None):
  parser = argparse.ArgumentParser(description=__doc__)
  parser.add_argument('--arvore', type=Path, required=True, help='trees/<identificador>')
  parser.add_argument('--titulo', required=True)
  parser.add_argument('--raiz', required=True, help='nome da pessoa raiz, como relatado')
  parser.add_argument('--informante', help='quem respondeu à entrevista')
  parser.add_argument('--escopo')
  parser.add_argument('--gravar', action='store_true')
  args = parser.parse_args(argv)
  try:
    revision, names = create(args.arvore, args.titulo, args.raiz, args.informante, args.escopo, args.gravar)
  except (ValueError, OSError) as exc:
    print(f'Erro: {exc}', file=sys.stderr)
    return 1
  print(f'Genealogia {args.arvore.name}: {len(names)} arquivos ({", ".join(names)}).')
  if revision:
    print(f'Criada; revisão {revision}. Registre os relatos em entrevista.md e transfira a caixa de entrada inicial, se houver.')
  else:
    print('Simulação validada; nada gravado. Use --gravar para criar.')
  return 0


if __name__ == '__main__':
  sys.exit(main())
