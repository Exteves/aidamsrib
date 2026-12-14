#!/usr/bin/env python3
"""Propostas de confirmação de hipóteses: o agente prepara, o usuário aprova ou recusa.

Cada proposta fica em research/proposals/<id>.json e descreve alterações por campo,
com as evidências que as sustentam. Aprovar monta o plano a partir do estado atual,
confere que cada campo ainda tem o valor que a proposta viu, valida a árvore e grava
uma revisão com histórico. Recusar só registra a decisão; os dados não mudam.
"""
import argparse
import copy
from datetime import datetime, timezone
import json
from pathlib import Path
import re
import sys

import genealogia as g

FOLDER = 'research/proposals'
STATES = {'pendente', 'aprovada', 'recusada'}
ID = re.compile(r'^[a-z0-9]+(?:-[a-z0-9]+)*$')
SEGMENT = re.compile(r'^([A-Za-z_][A-Za-z0-9_]*)(?:\[([A-Za-z_][A-Za-z0-9_]*)=([^\]]+)\])?$')
COLLECTIONS = (*g.FILES, *g.OPTIONAL_FILES, 'divergencias', 'correspondencias')
MISSING = object()


def now():
  return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def parse_path(path):
  g.require(isinstance(path, str) and path, 'Campo da proposta inválido')
  segments = []
  for part in path.split('.'):
    match = SEGMENT.match(part)
    g.require(match, f'Campo da proposta inválido: {path}')
    segments.append(match.groups())
  return segments


def locate(record, segments):
  """Returns (container, key) for the last segment, creating parents on the way."""
  node = record
  for i, (name, key, value) in enumerate(segments):
    last = i == len(segments) - 1
    if key is None:
      if last:
        return node, name
      if not isinstance(node.get(name), dict):
        g.require(node.get(name) is None, f'Campo não é um objeto: {name}')
        node[name] = {}
      node = node[name]
      continue
    items = node.setdefault(name, [])
    g.require(isinstance(items, list), f'Campo não é uma lista: {name}')
    matches = [j for j, item in enumerate(items) if isinstance(item, dict) and str(item.get(key)) == value]
    g.require(len(matches) <= 1, f'Seletor ambíguo: {name}[{key}={value}]')
    g.require(last, f'Seletor só pode encerrar o campo: {name}[{key}={value}]')
    return items, (matches[0] if matches else None)
  raise ValueError('Campo vazio')


def read_field(record, path):
  node = record
  for name, key, value in parse_path(path):
    if not isinstance(node, dict) or name not in node or node[name] is None:
      return None
    node = node[name]
    if key is not None:
      matches = [item for item in node if isinstance(item, dict) and str(item.get(key)) == value] if isinstance(node, list) else []
      g.require(len(matches) <= 1, f'Seletor ambíguo: {name}[{key}={value}]')
      return matches[0] if matches else None
  return node


def write_field(record, path, value):
  container, slot = locate(record, parse_path(path))
  if isinstance(container, list):
    if value is None:
      if slot is not None:
        container.pop(slot)
    elif slot is None:
      container.append(copy.deepcopy(value))
    else:
      container[slot] = copy.deepcopy(value)
  elif value is None:
    container.pop(slot, None)
  else:
    container[slot] = copy.deepcopy(value)


def records_of(data, collection):
  return data['conciliacao'][collection] if collection in ('divergencias', 'correspondencias') else data.get(collection, [])


def folder(root):
  return root / FOLDER


def proposal_path(root, pid):
  g.require(isinstance(pid, str) and ID.match(pid), 'ID de proposta inválido')
  return folder(root) / f'{pid}.json'


def check_proposal(proposal, pid, sources):
  g.require(isinstance(proposal, dict) and proposal.get('id') == pid, f'{pid}: id diferente do nome do arquivo')
  g.require(proposal.get('estado') in STATES, f'{pid}: estado inválido')
  g.require(isinstance(proposal.get('titulo'), str) and proposal['titulo'].strip(), f'{pid}: título ausente')
  g.require(isinstance(proposal.get('resumo'), str) and proposal['resumo'].strip(), f'{pid}: resumo ausente')
  evidences = proposal.get('evidencias')
  g.require(isinstance(evidences, list) and evidences, f'{pid}: evidências ausentes')
  for evidence in evidences:
    g.require(isinstance(evidence, dict) and evidence.get('fonte') in sources, f'{pid}: evidência sem fonte catalogada')
  changes = proposal.get('alteracoes')
  g.require(isinstance(changes, list) and changes, f'{pid}: alterações ausentes')
  for change in changes:
    g.require(isinstance(change, dict) and change.get('colecao') in COLLECTIONS, f'{pid}: coleção inválida')
    g.require(isinstance(change.get('id'), str) and change['id'], f'{pid}: registro sem id')
    g.require('antes' in change and 'depois' in change, f'{pid}: alteração exige antes e depois')
    if change.get('campo') is not None:
      parse_path(change['campo'])
    else:
      g.require(isinstance(change['depois'], dict) and change['depois'].get('id') == change['id'], f'{pid}: registro inteiro exige depois com o mesmo id')
  for key in ('a_favor', 'contra'):
    g.require(isinstance(proposal.get('argumentos', {}).get(key, []), list), f'{pid}: argumentos inválidos')


def load_all(root, data):
  sources = {s['id'] for s in data.get('fontes', [])}
  proposals = []
  if folder(root).is_dir():
    for path in sorted(folder(root).glob('*.json')):
      proposal = g.load(path)
      check_proposal(proposal, path.stem, sources)
      proposals.append(proposal)
  return proposals


def build_plan(data, proposal):
  """Field changes become whole-record changes against the current state."""
  touched = {}
  for change in proposal['alteracoes']:
    collection, rid = change['colecao'], change['id']
    key = (collection, rid)
    if key not in touched:
      current = next((r for r in records_of(data, collection) if r['id'] == rid), None)
      touched[key] = (current, copy.deepcopy(current))
    current, working = touched[key]
    if change.get('campo') is None:
      g.require(current == change['antes'], f'Proposta desatualizada: {collection}/{rid} mudou desde que foi preparada')
      touched[key] = (current, copy.deepcopy(change['depois']))
      continue
    g.require(working is not None, f'Registro inexistente: {collection}/{rid}')
    g.require(read_field(working, change['campo']) == change['antes'], f'Proposta desatualizada: {collection}/{rid} {change["campo"]} mudou desde que foi preparada')
    write_field(working, change['campo'], change['depois'])
  return {'motivo': f'Proposta aprovada pelo usuário: {proposal["titulo"]} ({proposal["id"]})',
    'alteracoes': [{'colecao': c, 'id': i, 'antes': before, 'depois': after} for (c, i), (before, after) in touched.items()]}


def status(root, data, proposal):
  if proposal['estado'] != 'pendente':
    return proposal['estado']
  try:
    g.validate(g.apply_plan(data, build_plan(data, proposal)), root)
  except (ValueError, KeyError, TypeError) as exc:
    return f'desatualizada: {exc}'
  return 'pronta'


def decide(root, pid, verdict, note, write):
  path = proposal_path(root, pid)
  g.require(path.exists(), f'Proposta inexistente: {pid}')
  g.require(not (root / '.history/PENDENTE').exists(), 'Revisão interrompida: execute recuperar')
  data = g.read_tree(root)
  proposal = g.load(path)
  check_proposal(proposal, pid, {s['id'] for s in data.get('fontes', [])})
  g.require(proposal['estado'] == 'pendente', f'Proposta já {proposal["estado"]}')
  decision = {'data': now(), 'comentario': note} if note else {'data': now()}
  if verdict == 'recusar':
    if not write:
      print('Simulação: a proposta seria recusada; os dados da árvore não mudam.')
      return None
    proposal.update(estado='recusada', decisao=decision)
    g.atomic(path, g.encode(proposal))
    print('Proposta recusada; os dados da árvore não mudaram.')
    return None
  expected = g.snapshots(root)
  plan = build_plan(data, proposal)
  result = g.apply_plan(data, plan)
  g.validate(result, root)
  files = g.outputs(result)
  changed = [name for name, content in files.items() if content != expected[name]]
  print('Arquivos a atualizar:', ', '.join(changed) or 'nenhum')
  if not write:
    print('Simulação validada; nada gravado. Use --gravar para aprovar.')
    return None
  revision = g.commit(root, files, plan['motivo'], expected) if changed else None
  proposal.update(estado='aprovada', decisao={**decision, 'revisao': revision})
  g.atomic(path, g.encode(proposal))
  print('Revisão:', revision or 'nenhuma alteração necessária')
  return revision


def run(args):
  root = args.arvore.resolve()
  g.require((root / 'data').is_dir(), 'Pasta da genealogia sem data/')
  if args.command in ('aprovar', 'recusar'):
    decide(root, args.id, args.command, (args.comentario or '').strip(), args.gravar)
    return
  data = g.read_tree(root)
  proposals = load_all(root, data)
  if args.command == 'validar':
    print(f'{len(proposals)} propostas válidas.')
    return
  rows = [{'id': p['id'], 'titulo': p['titulo'], 'estado': p['estado'], 'situacao': status(root, data, p)} for p in proposals]
  if args.json:
    print(json.dumps(rows, ensure_ascii=False, indent=2))
    return
  for row in rows:
    print(f'{row["id"]} — {row["titulo"]}: {row["situacao"]}')
  print(f'{sum(r["estado"] == "pendente" for r in rows)} pendentes de {len(rows)}.')


def main(argv=None):
  parser = argparse.ArgumentParser(description=__doc__)
  parser.add_argument('--arvore', type=Path, required=True)
  sub = parser.add_subparsers(dest='command', required=True)
  listing = sub.add_parser('listar')
  listing.add_argument('--json', action='store_true')
  sub.add_parser('validar')
  for command in ('aprovar', 'recusar'):
    p = sub.add_parser(command)
    p.add_argument('--id', required=True)
    p.add_argument('--comentario')
    p.add_argument('--gravar', action='store_true')
  try:
    run(parser.parse_args(argv))
  except (ValueError, KeyError, OSError, TypeError) as exc:
    print(f'Erro: {exc}', file=sys.stderr)
    return 1
  return 0


if __name__ == '__main__':
  sys.exit(main())
