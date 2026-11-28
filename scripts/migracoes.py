#!/usr/bin/env python3
"""Versão do formato dos dados de uma genealogia e migrações aplicadas em ordem.

`data/arvore.json` registra `formato_dados`. Cada etapa sabe detectar se ainda é necessária,
então árvores antigas sem o campo também são diagnosticadas. Sem --gravar, apenas simula.
"""
import argparse
import contextlib
import io
import json
from pathlib import Path
import sys

import genealogia as g
import migrate_directories
import migrate_history


def directories_needed(root):
  plan = migrate_directories.migrate(root, write=False)
  return bool(plan['diretorios'] or plan['registros'])


def directories_apply(root):
  return migrate_directories.migrate(root, write=True)


def history_needed(root):
  history = root / '.history'
  if not history.is_dir():
    return False
  report, _plan = migrate_history.inspect(history)
  return report['revisoes'] > report['ja_migradas']


def history_apply(root):
  return migrate_history.migrate(root, write=True)


def storage_changes(root):
  data = g.read_tree(root)
  if 'conciliacao' not in data:
    return {}
  current = g.snapshots(root)
  return {name: content for name, content in g.outputs(data).items() if current.get(name) != content}


def storage_needed(root):
  return bool(storage_changes(root))


def storage_apply(root):
  expected = g.snapshots(root)
  changes = storage_changes(root)
  g.validate(g.read_tree(root), root)
  return {'revisao': g.commit(root, changes, 'Regravar dados no formato atual de armazenamento', expected), 'arquivos': sorted(changes)}


# Order matters: folders first (later steps read data/), then history, then the official JSON.
STEPS = [
  {'id': 'diretorios', 'formato': 1, 'descricao': 'Pastas em inglês (data/, sources/, inbox/) e referências atualizadas', 'necessaria': directories_needed, 'aplicar': directories_apply},
  {'id': 'historico', 'formato': 2, 'descricao': 'Histórico em objetos compactados, endereçados por hash e encadeados', 'necessaria': history_needed, 'aplicar': history_apply},
  {'id': 'armazenamento', 'formato': 3, 'descricao': 'JSON oficiais no formato atual (capturas.json separado, projeções regeneradas)', 'necessaria': storage_needed, 'aplicar': storage_apply},
]
FORMAT = STEPS[-1]['formato']


def tree_file(root):
  for folder in ('data', 'dados'):
    if (root / folder / 'arvore.json').is_file():
      return root / folder / 'arvore.json'
  return None


def recorded(root):
  path = tree_file(root)
  value = g.load(path).get('formato_dados') if path else None
  g.require(value is None or (type(value) is int and value >= 0), 'formato_dados inválido em arvore.json')
  return value


def status(root):
  root = root.resolve()
  version = recorded(root)
  g.require(version is None or version <= FORMAT, f'Dados no formato {version}, mais novo que este harness ({FORMAT}); atualize o repositório antes de editar')
  with contextlib.redirect_stdout(io.StringIO()):
    pending = [step['id'] for step in STEPS if step['necessaria'](root)]
  return {'formato_registrado': version, 'formato_atual': FORMAT, 'pendentes': pending,
    'registro_pendente': not pending and version != FORMAT}


def migrate(root, write=False):
  root = root.resolve()
  g.require(not (root / '.history/LOCK').exists() and not (root / '.history/PENDENTE').exists(), 'Há revisão em andamento; recupere antes de migrar')
  state = status(root)
  report = {'acao': 'gravar' if write else 'simulacao', **state, 'etapas': [{'id': s['id'], 'descricao': s['descricao']} for s in STEPS if s['id'] in state['pendentes']],
    'limites': ['Crie e verifique um backup antes de gravar (npm run backup -- criar --arvore <pasta> --gravar).',
      'Cada etapa preserva documentos e registra recibo ou revisão no histórico.']}
  if not write:
    return report
  for step in STEPS:
    if step['id'] in state['pendentes']:
      with contextlib.redirect_stdout(io.StringIO()):
        result = step['aplicar'](root)
      next(e for e in report['etapas'] if e['id'] == step['id'])['resultado'] = result
  path = tree_file(root)
  if path and g.load(path).get('formato_dados') != FORMAT:
    tree = {**g.load(path), 'formato_dados': FORMAT}
    report['revisao_formato'] = g.commit(root, {path.relative_to(root).as_posix(): g.encode(tree)}, f'Registrar formato dos dados {FORMAT}')
  report.update(status(root))
  return report


def main(argv=None):
  parser = argparse.ArgumentParser(description=__doc__)
  parser.add_argument('--arvore', type=Path, required=True)
  parser.add_argument('--gravar', action='store_true')
  args = parser.parse_args(argv)
  try:
    print(json.dumps(migrate(args.arvore, args.gravar), ensure_ascii=False, indent=2, default=str))
    return 0
  except (ValueError, OSError, KeyError) as exc:
    print('Erro: ' + str(exc), file=sys.stderr)
    return 1


if __name__ == '__main__':
  sys.exit(main())
