#!/usr/bin/env python3
"""Simulate or migrate a genealogy's directories to English without changing evidence bytes."""
import argparse
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import sys
import uuid
import genealogia as g
from directory_layout import HISTORICAL_KEYS, directory_name, translate_references, translated_path


def migrate(root, write=False):
  g.require(root.is_dir() and not root.is_symlink(), 'Genealogia inexistente ou simbólica')
  root = root.resolve()
  for history in ['.historico', '.history']:
    g.require(not any((root / history / name).exists() for name in ['LOCK', 'PENDENTE']), 'Há revisão em andamento; recupere antes de migrar')
  directories, evidence = [], {}
  for current, dirs, files in os.walk(root, followlinks=False):
    for name in dirs:
      path = Path(current) / name
      g.require(not path.is_symlink(), 'Pasta simbólica não suportada na migração')
      new = directory_name(name)
      if new != name:
        g.require(not path.with_name(new).exists(), 'Destino já existe: ' + str(path.with_name(new)))
        directories.append(path)
    for name in files:
      path = Path(current) / name
      g.require(not path.is_symlink(), 'Arquivo simbólico não suportado na migração')
      relative = path.relative_to(root)
      if relative.parts[0] in ['fontes', 'sources', 'source', 'inbox', '.historico', '.history']:
        evidence[str(relative)] = g.digest(path.read_bytes())
  data_folder = 'data' if (root / 'data').is_dir() else 'dados'
  canonical = [*g.FILES, *g.OPTIONAL_FILES, 'capturas', 'conciliacao', 'hipoteses', 'recortes', 'arvore', 'registro-civil', 'importacoes', 'lotes-documentais']
  updates = {}
  for name in canonical:
    path = root / data_folder / (name + '.json')
    if path.exists():
      value = g.load(path)
      updated = translate_references(value, HISTORICAL_KEYS)
      if updated != value:
        updates['data/' + path.name] = g.encode(updated)
  summary = {'diretorios': [str(p.relative_to(root)) for p in sorted(directories)], 'registros': sorted(updates), 'arquivos_preservados': len(evidence)}
  if not write or not (directories or updates):
    return {**summary, 'acao': 'simulacao' if not write else 'nenhuma'}
  renamed = []
  try:
    for path in sorted(directories, key=lambda p: len(p.parts), reverse=True):
      target = path.with_name(directory_name(path.name))
      path.rename(target)
      renamed.append((path, target))
    for name, digest in evidence.items():
      g.require(g.digest((root / translated_path(name)).read_bytes()) == digest, 'Conteúdo alterado durante a migração: ' + name)
    state = g.read_tree(root)
    for name, content in updates.items():
      key = Path(name).stem
      if key in state:
        state[key] = json.loads(content)
    g.validate(state, root)
    if 'conciliacao' in state:
      updates.update(g.report_files(state['conciliacao']))
    updates = {name: content for name, content in updates.items() if not (root / name).exists() or (root / name).read_bytes() != content}
    if updates:
      revision = g.commit(root, updates, 'Migração de diretórios para inglês; IDs e evidências preservados', {name: (root / name).read_bytes() if (root / name).exists() else None for name in updates})
    else:
      revision = None
  except Exception:
    for old, new in reversed(renamed):
      new.rename(old)
    raise
  receipt = root / '.history/directory-migrations' / (datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S') + '-' + uuid.uuid4().hex[:8] + '.json')
  receipt.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
  receipt.write_bytes(g.encode({**summary, 'revisao': revision, 'evidencias_sha256': evidence, 'limitacoes': ['Documentos e snapshots preservam referências históricas; resolução compatível traduz seus caminhos.', 'Reconstrua o índice derivado após a migração.']}))
  receipt.chmod(0o600)
  return {**summary, 'acao': 'migrada', 'recibo': str(receipt)}


def main():
  parser = argparse.ArgumentParser(description=__doc__)
  parser.add_argument('--arvore', required=True, type=Path)
  parser.add_argument('--gravar', action='store_true')
  args = parser.parse_args()
  try:
    print(json.dumps(migrate(args.arvore, args.gravar), ensure_ascii=False, indent=2))
    return 0
  except (ValueError, OSError, KeyError) as error:
    print('Erro:', error, file=sys.stderr)
    return 1


if __name__ == '__main__':
  sys.exit(main())
