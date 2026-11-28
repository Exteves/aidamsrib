#!/usr/bin/env python3
"""Organiza artefatos operacionais sem mover originais citados nem alterar seus bytes."""
import argparse
import json
from pathlib import Path
import re
import sys

import genealogia as g

CANONICAL = {f'{name}.json' for name in (*g.FILES, *g.OPTIONAL_FILES, 'arvore', 'capturas', 'conciliacao', 'divergencias', 'hipoteses', 'recortes', 'registro-civil', 'documentos', 'importacoes', 'revisoes')}
CANONICAL.update(('conciliacao-atual.md', 'conciliacao-atual.csv'))
MANIFEST = 'research/organization.json'


def category(name):
  if name.startswith('coleta-config'):
    return 'config'
  if name.startswith('plano-') or name.endswith('-plano.json'):
    return 'plans'
  if name.startswith('coleta-'):
    return 'captures'
  if name.endswith(('.json', '.md', '.csv')):
    return 'reports'
  return None


def organize(root, write=False):
  g.require(not (root / '.history/LOCK').exists() and not (root / '.history/PENDENTE').exists(), 'Há revisão em andamento')
  expected = g.snapshots(root)
  data = g.read_tree(root)
  g.validate(data, root)
  # Protect all paths currently cited by official records, including excerpt metadata.
  protected = set()
  for filename in CANONICAL:
    path = g.safe_path(root, 'data/' + filename)
    if not path.is_file():
      continue
    content = path.read_bytes()
    expected['data/' + filename] = content
    for match in re.findall(r'(?:data|sources|source|inbox)/[^\s"<>`]+', content.decode('utf-8')):
      protected.add(match.rstrip('.,;:)'))
    if path.suffix == '.json':
      def paths(value):
        if isinstance(value, str) and value.startswith(('data/', 'sources/', 'source/', 'inbox/')):
          protected.add(value)
        elif isinstance(value, dict):
          for child in value.values():
            paths(child)
        elif isinstance(value, list):
          for child in value:
            paths(child)
      paths(json.loads(content))
  current = root / MANIFEST
  g.safe_path(root, MANIFEST)
  previous = current.read_bytes() if current.exists() else None
  manifest = json.loads(previous) if previous else {'versao': 1, 'movimentos': []}
  files, moves, retained = {}, [], []
  for path in sorted((root / 'data').iterdir()):
    if path.name in CANONICAL or not path.is_file():
      continue
    g.require(not path.is_symlink(), 'Link simbólico não permitido')
    name = path.relative_to(root).as_posix()
    group = category(path.name)
    if name in protected or not group:
      retained.append({'caminho': name, 'motivo': 'Referenciado por registro vigente ou formato não classificado; preservado.'})
      continue
    target = f'research/{group}/{path.name}'
    destination = g.safe_path(root, target)
    g.require(not destination.exists(), 'Destino já existe: ' + target)
    raw = path.read_bytes()
    expected[name], expected[target] = raw, None
    files[target], files[name] = raw, None
    moves.append({'antes': name, 'depois': target, 'sha256': g.digest(raw)})
  report = {'versao': 1, 'acao': 'gravar' if write else 'simulacao', 'movimentos': moves, 'preservados': retained,
    'limite': 'Registros oficiais, originais citados, snapshots e projeções de compatibilidade permanecem em seus caminhos. Histórico de movimentos permite localizar caminhos antigos.'}
  if moves and write:
    (root / 'research').mkdir(mode=0o700, exist_ok=True)
    for group in ('config', 'plans', 'captures', 'reports'):
      g.safe_path(root, 'research/' + group).mkdir(mode=0o700, exist_ok=True)
    manifest['movimentos'].extend(moves)
    expected[MANIFEST] = previous
    files[MANIFEST] = g.encode(manifest)
    # Guard all canonical input files against a competing edit during the move.
    guard = {name: content for name, content in expected.items() if content is not None and name not in files}
    report['revisao'] = g.commit(root, {**guard, **files}, 'Separar artefatos operacionais dos registros vigentes', expected)
  return report


def locate(root, name):
  path = g.safe_path(root, name)
  if path.exists():
    return {'caminho': name, 'estado': 'existente'}
  manifest = root / MANIFEST
  mapping = g.load(manifest) if manifest.exists() else {'movimentos': []}
  for move in mapping['movimentos']:
    if move['antes'] == name:
      target = g.safe_path(root, move['depois'])
      g.require(target.is_file() and g.digest(target.read_bytes()) == move['sha256'], 'Artefato movido ausente ou alterado')
      return {'caminho': move['depois'], 'estado': 'reorganizado', 'sha256': move['sha256']}
  raise ValueError('Caminho não localizado no histórico de organização')


def main():
  parser = argparse.ArgumentParser(description=__doc__)
  parser.add_argument('--arvore', type=Path, required=True)
  sub = parser.add_subparsers(dest='command', required=True)
  organize_parser = sub.add_parser('organizar'); organize_parser.add_argument('--gravar', action='store_true')
  locate_parser = sub.add_parser('localizar'); locate_parser.add_argument('--caminho', required=True)
  args = parser.parse_args()
  try:
    root = args.arvore.resolve()
    result = organize(root, args.gravar) if args.command == 'organizar' else locate(root, args.caminho)
    print(g.encode(result).decode(), end='')
    return 0
  except (ValueError, OSError, KeyError, TypeError) as exc:
    print('Erro: ' + str(exc), file=sys.stderr)
    return 2


if __name__ == '__main__':
  raise SystemExit(main())
