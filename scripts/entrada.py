#!/usr/bin/env python3
"""Caixa de entrada inicial: inventaria inbox/ na raiz e transfere os arquivos para a genealogia criada a partir deles."""
import argparse
from collections import Counter
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import uuid

from documentos import file_type
import genealogia as g

ROOT = Path(__file__).resolve().parents[1]
KEEP = {'.gitkeep', 'LEIA-ME.md'}
TEXT_SUFFIXES = {'.txt', '.md', '.csv', '.json', '.html', '.htm'}


def sha_file(path):
  digest = hashlib.sha256()
  with path.open('rb') as stream:
    for block in iter(lambda: stream.read(1024 * 1024), b''):
      digest.update(block)
  return digest.hexdigest()


def inbox(root=ROOT):
  folder = root / 'inbox'
  g.require(not folder.is_symlink(), 'inbox/ na raiz é um link simbólico; confira sua localização')
  return folder


def entries(folder):
  # Zone.Identifier files are Windows download markers, not documents.
  return sorted(p for p in folder.rglob('*') if p.name not in KEEP and not p.name.endswith(':Zone.Identifier') and not g.partial_upload(p.name) and (p.is_file() or p.is_symlink()))


def pdf_text_pages(path):
  # Read-only probe: how many pages and whether the first ones already carry a text layer.
  try:
    info = subprocess.run(['pdfinfo', str(path)], capture_output=True, text=True, timeout=30)
    pages = next((int(line.split(':', 1)[1]) for line in info.stdout.splitlines() if line.startswith('Pages:')), None)
    sample = subprocess.run(['pdftotext', '-l', '3', '-layout', str(path), '-'], capture_output=True, text=True, timeout=60)
    return pages, len(sample.stdout.strip()) if sample.returncode == 0 else None
  except (OSError, subprocess.SubprocessError, ValueError):
    return None, None


def classify(path):
  head = path.read_bytes()[:65536] if path.stat().st_size else b''
  kind = file_type(path, head)
  if kind:
    return kind
  suffix = path.suffix.lower()
  if suffix == '.docx':
    return 'documento_docx'
  if suffix in TEXT_SUFFIXES:
    return 'texto'
  return 'nao_reconhecido'


def inventory(root=ROOT):
  folder = inbox(root)
  if not folder.is_dir():
    return {'acao': 'inventario', 'pasta': 'inbox/', 'arquivos': [], 'total': 0, 'orientacao': 'A pasta inbox/ na raiz não existe; crie-a e coloque os documentos nela.'}
  files, hashes = [], Counter()
  for path in entries(folder):
    name = path.relative_to(root).as_posix()
    if path.is_symlink():
      files.append({'entrada': name, 'tipo': 'link_simbolico', 'observacao': 'não será transferido'})
      continue
    sha = sha_file(path)
    hashes[sha] += 1
    row = {'entrada': name, 'tipo': classify(path), 'bytes': path.stat().st_size, 'sha256': sha}
    if row['tipo'] == 'documento_pdf':
      row['paginas'], chars = pdf_text_pages(path)
      row['camada_textual'] = None if chars is None else chars > 40
    files.append(row)
  for row in files:
    if row.get('sha256') and hashes[row['sha256']] > 1:
      row['duplicado'] = True
  kinds = Counter(row['tipo'] for row in files)
  needs_ocr = [row['entrada'] for row in files if row.get('camada_textual') is False]
  return {'acao': 'inventario', 'pasta': 'inbox/', 'total': len(files), 'por_tipo': dict(sorted(kinds.items())),
    'pdfs_sem_camada_textual': needs_ocr, 'duplicados': sorted(row['entrada'] for row in files if row.get('duplicado')),
    'arquivos': files,
    'limites': ['Inventário somente leitura: nenhum arquivo foi movido, lido por OCR ou catalogado.',
      'Tipos vêm da extensão e da assinatura do arquivo; o conteúdo genealógico ainda precisa ser lido.',
      'Nomes de arquivos são pistas, não identificam pessoas nem parentescos.']}


def transfer(tree, root=ROOT, write=False):
  folder = inbox(root)
  g.require(folder.is_dir(), 'A pasta inbox/ na raiz não existe')
  tree = tree.resolve()
  g.require(tree.parent == (root / 'trees').resolve() and (tree / 'data/arvore.json').is_file(), 'Informe uma genealogia existente em trees/<id>/ (com data/arvore.json)')
  g.require(not (tree / '.history/LOCK').exists() and not (tree / '.history/PENDENTE').exists(), 'Há revisão em andamento na genealogia')
  target_root = tree / 'inbox'
  g.require(not target_root.is_symlink(), 'inbox/ da genealogia é um link simbólico')
  moves, skipped = [], []
  for path in entries(folder):
    relative = path.relative_to(folder)
    if path.is_symlink():
      skipped.append({'entrada': f'inbox/{relative.as_posix()}', 'motivo': 'link simbólico não transferido'})
      continue
    destination = target_root / relative
    if destination.exists():
      skipped.append({'entrada': f'inbox/{relative.as_posix()}', 'motivo': 'já existe um arquivo com esse caminho na genealogia; mantido na raiz'})
      continue
    moves.append({'entrada': f'inbox/{relative.as_posix()}', 'destino': destination.relative_to(tree).as_posix(), 'sha256': sha_file(path), 'bytes': path.stat().st_size})
  report = {'acao': 'gravar' if write else 'simulacao', 'genealogia': tree.name, 'transferencias': moves, 'mantidos_na_raiz': skipped,
    'proximo_passo': f'npm run documentos -- --arvore trees/{tree.name} importar',
    'limites': ['Os bytes são preservados e conferidos pelo SHA-256; nada é catalogado nem interpretado nesta etapa.']}
  if not write or not moves:
    return report
  target_root.mkdir(mode=0o700, parents=True, exist_ok=True)
  for move in moves:
    source_path = folder / Path(move['entrada']).relative_to('inbox')
    destination = tree / move['destino']
    destination.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    g.require(not destination.exists(), 'Destino criado durante a transferência: ' + move['destino'])
    temp = destination.with_name(destination.name + '.tmp-' + uuid.uuid4().hex)
    try:
      # Copy, verify and only then remove the original, so an interruption never loses a document.
      shutil.copyfile(source_path, temp)
      os.chmod(temp, 0o600)
      g.require(sha_file(temp) == move['sha256'], 'Cópia divergente: ' + move['entrada'])
      os.replace(temp, destination)
    finally:
      temp.unlink(missing_ok=True)
    source_path.unlink()
  for directory in sorted((p for p in folder.rglob('*') if p.is_dir() and not p.is_symlink()), key=lambda p: len(p.parts), reverse=True):
    if not any(directory.iterdir()):
      directory.rmdir()
  receipt = tree / 'research/reports' / ('entrada-inicial-' + datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S') + '-' + uuid.uuid4().hex[:8] + '.json')
  g.atomic(receipt, g.encode({**report, 'concluido_em': datetime.now(timezone.utc).isoformat()}))
  report['recibo'] = receipt.relative_to(tree).as_posix()
  return report


def main(argv=None):
  parser = argparse.ArgumentParser(description=__doc__)
  sub = parser.add_subparsers(dest='command', required=True)
  sub.add_parser('inventario', help='Listar os arquivos de inbox/ na raiz, sem alterar nada')
  move = sub.add_parser('transferir', help='Mover os arquivos de inbox/ na raiz para trees/<id>/inbox/')
  move.add_argument('--arvore', type=Path, required=True)
  move.add_argument('--gravar', action='store_true')
  args = parser.parse_args(argv)
  try:
    value = inventory() if args.command == 'inventario' else transfer(args.arvore, write=args.gravar)
    print(json.dumps(value, ensure_ascii=False, indent=2))
    return 0
  except (ValueError, OSError) as exc:
    print('Erro: ' + str(exc), file=sys.stderr)
    return 1


if __name__ == '__main__':
  sys.exit(main())
