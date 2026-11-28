#!/usr/bin/env python3
"""Converte revisões antigas (before/ e after/ completos) para o repositório de objetos do histórico."""
import argparse
from datetime import datetime, timezone
import os
from pathlib import Path
import shutil
import sys
import uuid
import zlib

from directory_layout import historical_path
import genealogia as g


def revisions(history):
  # Folder names start with a UTC timestamp; revisão.json distinguishes revisions from receipts.
  return sorted(p for p in history.iterdir() if p.is_dir() and not p.is_symlink() and (p / 'revisao.json').is_file()) if history.is_dir() else []


def created_at(name):
  try:
    return datetime.strptime(name.split('-', 1)[0], '%Y%m%dT%H%M%S').replace(tzinfo=timezone.utc).isoformat()
  except ValueError:
    return None


def legacy_files(tx):
  return sorted(p for side in ('before', 'after') if (tx / side).is_dir() for p in (tx / side).rglob('*') if p.is_file() or p.is_symlink())


def inspect(history):
  report = {'revisoes': 0, 'ja_migradas': 0, 'arquivos_legados': 0, 'bytes_legados': 0, 'objetos_novos': 0, 'bytes_objetos_estimados': 0, 'problemas': []}
  plan, seen = [], set()
  for tx in revisions(history):
    report['revisoes'] += 1
    manifest = g.load(tx / 'revisao.json')
    if manifest.get('armazenamento') == g.HISTORY_STORAGE and not legacy_files(tx):
      report['ja_migradas'] += 1
      continue
    referenced, blobs = set(), []
    for name, entry in manifest.get('arquivos', {}).items():
      for side, key in (('before', 'antes'), ('after', 'depois')):
        sha = entry.get(key)
        if not sha:
          continue
        path = historical_path(tx / side, name)
        if path.is_file() and not path.is_symlink():
          referenced.add(path)
          content = path.read_bytes()
          if g.digest(content) != sha:
            report['problemas'].append(f'{tx.name}: {side}/{name} diverge do hash registrado')
            continue
          blobs.append((sha, content))
        elif not g.object_path(history, sha).exists():
          report['problemas'].append(f'{tx.name}: {side}/{name} ausente')
    extra = [str(p.relative_to(tx)) for p in legacy_files(tx) if p not in referenced]
    if extra:
      report['problemas'].append(f'{tx.name}: arquivos não registrados no manifesto: {", ".join(extra[:5])}')
    for path in referenced:
      report['arquivos_legados'] += 1
      report['bytes_legados'] += path.stat().st_size
    for sha, content in blobs:
      if sha not in seen and not g.object_path(history, sha).exists():
        seen.add(sha)
        report['objetos_novos'] += 1
        report['bytes_objetos_estimados'] += len(zlib.compress(content, 6))
    plan.append((tx, manifest, blobs))
  return report, plan


def migrate(root, write=False):
  root = root.resolve()
  history = root / '.history'
  g.require(history.is_dir() and not history.is_symlink(), 'Genealogia sem .history/')
  g.require(not (history / 'LOCK').exists() and not (history / 'PENDENTE').exists(), 'Há revisão em andamento; recupere antes de migrar')
  report, plan = inspect(history)
  report['acao'] = 'gravar' if write else 'simulacao'
  if not write:
    return report
  g.require(not report['problemas'], 'Migração recusada; resolva os problemas listados antes de gravar')
  lock = os.open(history / 'LOCK', os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
  os.close(lock)
  try:
    for _tx, _manifest, blobs in plan:
      for sha, content in blobs:
        g.store_object(history, content)
        g.require(g.load_object(history, sha) == content, 'Objeto gravado não confere: ' + sha)
    # Chain every revision in order; previous manifests are final before each link is computed.
    previous = None
    for tx in revisions(history):
      manifest = g.load(tx / 'revisao.json')
      if manifest.get('armazenamento') != g.HISTORY_STORAGE:
        manifest['armazenamento'] = g.HISTORY_STORAGE
        manifest.setdefault('criado_em', created_at(tx.name))
        manifest.setdefault('ferramenta', None)
        manifest['migracao_historico'] = {'migrado_em': datetime.now(timezone.utc).isoformat(), 'origem': 'before/after completos'}
      manifest['anterior'] = {'revisao': previous.name, 'sha256': g.digest((previous / 'revisao.json').read_bytes())} if previous else None
      g.atomic(tx / 'revisao.json', g.encode(manifest))
      for side in ('before', 'after'):
        if (tx / side).is_dir():
          shutil.rmtree(tx / side)
      previous = tx
    if previous:
      g.atomic(history / 'HEAD', previous.name.encode())
    receipt = history / 'history-migrations' / (datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S') + '-' + uuid.uuid4().hex[:8] + '.json')
    g.atomic(receipt, g.encode({**report, 'concluido_em': datetime.now(timezone.utc).isoformat()}))
    report['recibo'] = str(receipt.relative_to(root))
  finally:
    (history / 'LOCK').unlink(missing_ok=True)
  return report


def main():
  parser = argparse.ArgumentParser(description=__doc__)
  parser.add_argument('--arvore', type=Path, required=True)
  parser.add_argument('--gravar', action='store_true')
  args = parser.parse_args()
  try:
    print(g.encode(migrate(args.arvore, args.gravar)).decode(), end='')
    return 0
  except (ValueError, OSError, KeyError, TypeError) as exc:
    print('Erro: ' + str(exc), file=sys.stderr)
    return 1


if __name__ == '__main__':
  sys.exit(main())
