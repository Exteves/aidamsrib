#!/usr/bin/env python3
"""Leitura e gravação seguras dos arquivos oficiais: JSON canônico, hashes, caminhos confinados e gravação atômica."""
import hashlib
import json
import os
from pathlib import Path
import uuid

from directory_layout import historical_path

# Genealogy data is private: files and folders created by the harness are owner-only.
os.umask(0o077)


def encode(value):
  return (json.dumps(value, ensure_ascii=False, indent=2) + '\n').encode()


def digest(value):
  return hashlib.sha256(value).hexdigest()


def load(path):
  return json.loads(path.read_text())


def require(condition, message):
  if not condition:
    raise ValueError(message)


def safe_path(root, name):
  require(isinstance(name, str) and name and not Path(name).is_absolute(), 'Caminho deve ser relativo')
  target = historical_path(root, name).resolve()
  require(target.is_relative_to(root.resolve()), f'Caminho fora da árvore: {name}')
  return target


def fsync_directory(path):
  descriptor = os.open(path, os.O_RDONLY)
  try:
    os.fsync(descriptor)
  finally:
    os.close(descriptor)


def atomic(path, content):
  path.parent.mkdir(parents=True, exist_ok=True)
  temp = path.with_name(path.name + '.tmp-' + uuid.uuid4().hex)
  try:
    descriptor = os.open(temp, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    with os.fdopen(descriptor, 'wb') as stream:
      stream.write(content)
      stream.flush()
      # Durable before the rename: an abrupt shutdown cannot leave a truncated official file.
      os.fsync(stream.fileno())
    os.replace(temp, path)
    fsync_directory(path.parent)
  finally:
    temp.unlink(missing_ok=True)


def partial_upload(name):
  # Left by the site's upload page when a transfer is interrupted; never a document.
  return name.startswith('.upload-') and name.endswith('.part')
