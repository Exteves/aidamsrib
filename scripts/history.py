#!/usr/bin/env python3
"""Histórico de revisões de uma genealogia: objetos endereçados por conteúdo, cadeia de revisões, recuperação e desfazer."""
from datetime import datetime, timezone
import os
from pathlib import Path
import re
import subprocess
import uuid
import zlib

from atomic_io import atomic, digest, encode, load, require, safe_path
from directory_layout import historical_path

HISTORY_STORAGE = 'objetos-zlib-sha256'


def object_path(history, sha):
  require(re.fullmatch('[a-f0-9]{64}', sha or ''), 'Hash de objeto inválido')
  return history / 'objects' / sha[:2] / (sha + '.z')


def store_object(history, content):
  # Content-addressed: identical snapshots across revisions are stored once, compressed.
  sha = digest(content)
  path = object_path(history, sha)
  if not path.exists():
    atomic(path, zlib.compress(content, 6))
  return sha


def load_object(history, sha):
  try:
    content = zlib.decompress(object_path(history, sha).read_bytes())
  except zlib.error:
    raise ValueError('Objeto do histórico ilegível: ' + sha) from None
  require(digest(content) == sha, 'Objeto do histórico corrompido: ' + sha)
  return content


def snapshot_before(tx, name, sha):
  # Revisions written before the object store keep full copies under before/.
  if object_path(tx.parent, sha).exists():
    return load_object(tx.parent, sha)
  content = historical_path(tx / 'before', name).read_bytes()
  require(digest(content) == sha, 'Snapshot anterior corrompido')
  return content


def tool_version():
  try:
    process = subprocess.run(['git', 'rev-parse', 'HEAD'], cwd=Path(__file__).resolve().parent, capture_output=True, text=True, timeout=5)
    return process.stdout.strip() or None if process.returncode == 0 else None
  except (OSError, subprocess.SubprocessError):
    return None


def history_head(history):
  # Links each revision to the previous one, so gaps or edited manifests become detectable.
  head = history / 'HEAD'
  if not head.exists():
    return None
  name = head.read_text().strip()
  require(Path(name).name == name and (history / name / 'revisao.json').is_file(), 'HEAD do histórico inválido')
  return {'revisao': name, 'sha256': digest((history / name / 'revisao.json').read_bytes())}


def commit(root, files, reason, expected=None):
  history = root / '.history'
  require(history.resolve().is_relative_to(root.resolve()), 'Histórico fora da árvore')
  history.mkdir(exist_ok=True)
  require(not (history / 'LOCK').exists(), 'Há revisão em andamento; use recuperar se o processo foi interrompido')
  lock = os.open(history / 'LOCK', os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
  os.close(lock)
  tx = history / (datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S') + '-' + uuid.uuid4().hex[:8])
  manifest = {'motivo': reason, 'estado': 'preparada', 'criado_em': datetime.now(timezone.utc).isoformat(), 'armazenamento': HISTORY_STORAGE,
    'ferramenta': {'git': tool_version()}, 'anterior': history_head(history), 'arquivos': {}}
  try:
    tx.mkdir()
    for name, content in files.items():
      path = safe_path(root, name)
      previous = path.read_bytes() if path.exists() else None
      if expected is not None:
        require(previous == expected.get(name), f'Conflito concorrente em {name}; refaça o plano')
      if previous == content:
        continue
      entry = {'antes': digest(previous) if previous is not None else None, 'depois': digest(content) if content is not None else None}
      manifest['arquivos'][name] = entry
      if previous is not None:
        store_object(history, previous)
      if content is not None:
        store_object(history, content)
    require(manifest['arquivos'], 'Nenhuma alteração para gravar')
    atomic(tx / 'revisao.json', encode(manifest))
    atomic(history / 'PENDENTE', tx.name.encode())
    for name in manifest['arquivos']:
      if files[name] is None:
        safe_path(root, name).unlink(missing_ok=True)
      else:
        atomic(safe_path(root, name), files[name])
    manifest['estado'] = 'concluida'
    atomic(tx / 'revisao.json', encode(manifest))
    atomic(history / 'HEAD', tx.name.encode())
    (history / 'PENDENTE').unlink()
    return tx.name
  except Exception:
    if (history / 'PENDENTE').exists():
      restore_before(root, tx, manifest)
      (history / 'PENDENTE').unlink()
    raise
  finally:
    (history / 'LOCK').unlink(missing_ok=True)


def restore_before(root, tx, manifest):
  for name, entry in manifest['arquivos'].items():
    if entry['antes'] is None:
      safe_path(root, name).unlink(missing_ok=True)
    else:
      atomic(safe_path(root, name), snapshot_before(tx, name, entry['antes']))
  manifest['estado'] = 'revertida_por_recuperacao'
  atomic(tx / 'revisao.json', encode(manifest))


def recover(root):
  # Finishes or reverts a revision interrupted between PENDENTE and its conclusion.
  history = root / '.history'
  require((history / 'PENDENTE').exists(), 'Nenhuma revisão interrompida')
  name = (history / 'PENDENTE').read_text()
  require(Path(name).name == name, 'ID de revisão inválido')
  tx = history / name
  manifest = load(tx / 'revisao.json')
  state = manifest['estado']
  if state == 'concluida':
    atomic(history / 'HEAD', tx.name.encode())
  else:
    restore_before(root, tx, manifest)
  (history / 'PENDENTE').unlink()
  (history / 'LOCK').unlink(missing_ok=True)
  return state


def undo_files(root, revision, expected):
  # Files that restore the state before a concluded revision; refuses if they changed since.
  require(Path(revision).name == revision, 'ID de revisão inválido')
  tx = root / '.history' / revision
  manifest = load(tx / 'revisao.json')
  require(manifest['estado'] == 'concluida', 'Revisão não concluída')
  files = {}
  for name, entry in manifest['arquivos'].items():
    current = safe_path(root, name)
    current_bytes = current.read_bytes() if current.exists() else None
    require((digest(current_bytes) if current_bytes is not None else None) == entry['depois'], f'Arquivo alterado após revisão: {name}')
    expected[name] = current_bytes
    files[name] = snapshot_before(tx, name, entry['antes']) if entry['antes'] else None
  return files
