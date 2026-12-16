"""Inventário privado de testes e pistas de contato, com revisão no histórico da árvore."""
import argparse
from datetime import date
import json
from pathlib import Path
import re
import sys

import genealogia as g

REGISTER = 'research/dna/register.json'
TASKS = 'data/tarefas.json'
PORTALS = {'Genera': 'https://www.genera.com.br/', 'GEDmatch': 'https://www.gedmatch.com/'}


def field(record, key):
  value = record.get(key)
  g.require(isinstance(value, str) and value.strip(), f'Campo obrigatório: {key}')
  return value.strip()


def identifier(record, key):
  value = field(record, key)
  g.require(re.fullmatch('[a-z][a-z0-9-]{0,39}', value), f'Identificador local inválido: {key}')
  return value


def contact_task(kit, match, task_id):
  portal = match['portal']
  return {
    'id': task_id, 'pessoas': [kit['pessoa']], 'fontes': [], 'buscas': [],
    'estado': 'aberta', 'prioridade': 'media', 'periodo': 'A delimitar',
    'pergunta': f"Qual ramo explica a correspondência de DNA {match['id']} no teste {kit['id']}?",
    'acervo': portal,
    'proximo_passo': f"Revisar o contato privado e pedir autorização para perguntar por avós, lugares e datas. Ramo a investigar: {kit['ramo']}.",
    'destinos': [{'canal': 'online', 'plataforma': portal, 'url': PORTALS[portal],
      'caminho': f"Correspondências do teste {kit['id']} · pista {match['id']}",
      'objetivo': 'Comparar histórias familiares e procurar documentos do possível ramo comum.'}],
  }


def update(root, plan, write=False):
  root = root.resolve()
  g.require((root / 'data/arvore.json').is_file(), 'Informe uma árvore existente.')
  expected = g.snapshots(root)
  path = g.safe_path(root, REGISTER)
  g.require(path == root / REGISTER, 'O registro de DNA não aceita links simbólicos.')
  expected[REGISTER] = path.read_bytes() if path.exists() else None
  g.require(g.safe_path(root, TASKS) == root / TASKS, 'Destino de tarefas inválido.')
  kits = json.loads(expected[REGISTER]) if expected[REGISTER] is not None else {}
  data = g.read_tree(root)
  people = g.index(data['pessoas'], 'pessoas')
  tasks = g.index(data.get('tarefas', []), 'tarefas')
  changes = []
  g.require(isinstance(plan, list) and plan, 'Use uma lista de testes.')
  for row in plan:
    key = identifier(row, 'id')
    person = field(row, 'pessoa')
    g.require(person in people, 'Titular inexistente na árvore.')
    info = {'id': key, 'pessoa': person, 'ramo': field(row, 'ramo'), 'laboratorio': field(row, 'laboratorio')}
    kit = kits.setdefault(key, {**info, 'pistas': {}})
    g.require(all(kit[k] == v for k, v in info.items()), 'Teste já cadastrado com outros dados. Confira o identificador.')
    if 'csv' in row:
      csv = g.safe_path(root, field(row, 'csv'))
      g.require(csv.is_relative_to(root / 'research/dna') and csv.suffix.lower() == '.csv'
        and csv.is_file() and csv.stat().st_size, 'CSV privado ausente, vazio ou fora de research/dna/.')
      fingerprint = g.digest(csv.read_bytes())
      g.require(all(other == key or previous.get('sha256') != fingerprint for other, previous in kits.items()),
        'Esse arquivo já pertence a outro teste.')
      g.require(kit.get('sha256', fingerprint) == fingerprint, 'CSV diferente do registrado para este teste.')
      kit.update(csv=str(csv.relative_to(root)), sha256=fingerprint)
    if 'gedmatch' in row:
      number = field(row, 'gedmatch')
      g.require(kit.get('gedmatch', number) == number and all(other == key or
        previous.get('gedmatch', '').casefold() != number.casefold() for other, previous in kits.items()),
        'Número de kit incompatível ou já vinculado.')
      kit['gedmatch'] = number
    for candidate in row.get('pistas', []):
      ref = identifier(candidate, 'id')
      portal = field(candidate, 'portal')
      g.require(portal in PORTALS, 'Portal de correspondência desconhecido.')
      match = {'id': ref, 'portal': portal, 'data': date.fromisoformat(field(candidate, 'data')).isoformat()}
      for name in ('nome', 'email'):
        if name in candidate:
          match[name] = field(candidate, name)
      g.require('nome' in match or 'email' in match, 'Informe o nome ou e-mail disponível.')
      previous = kit['pistas'].get(ref, {})
      g.require(all(previous.get(k, v) == v for k, v in match.items() if k != 'data'),
        'Pista já vinculada a outro contato. Confira a identidade.')
      kit['pistas'][ref] = {**match, **previous}
      task_id = 'dna-' + g.digest(g.encode([key, ref]))[:16]
      if task_id not in tasks:
        task = contact_task(kit, match, task_id)
        changes.append({'colecao': 'tarefas', 'id': task_id, 'antes': None, 'depois': task})
        tasks[task_id] = task
  reason = 'Registrar testes de DNA e pistas de contato'
  files = {REGISTER: g.encode(kits)}
  if changes:
    data = g.apply_plan(data, {'motivo': reason, 'alteracoes': changes})
    files[TASKS] = g.encode(data['tarefas'])
  g.validate(data, root)
  print(f"{len({k['pessoa'] for k in kits.values()})} titular(es), {len(kits)} teste(s), {len(changes)} nova(s) tarefa(s).")
  if not write:
    print('Simulação. Nenhum arquivo gravado.')
  elif any(expected[name] != content for name, content in files.items()):
    guard = {name: content for name, content in expected.items() if content is not None}
    print('Revisão:', g.commit(root, {**guard, **files}, reason, expected))
  else:
    print('Nenhuma alteração.')


if __name__ == '__main__':
  parser = argparse.ArgumentParser(description=__doc__)
  parser.add_argument('--arvore', type=Path, required=True)
  parser.add_argument('--plano', type=Path, required=True)
  parser.add_argument('--gravar', action='store_true')
  args = parser.parse_args()
  try:
    update(args.arvore, g.load(args.plano), args.gravar)
  except (ValueError, OSError, TypeError, AttributeError, KeyError) as exc:
    sys.exit(f'Erro no plano de DNA: {exc}')
