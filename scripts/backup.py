#!/usr/bin/env python3
"""Backup privado do acervo de uma genealogia, com restauração verificada."""
import argparse
from contextlib import contextmanager
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile
import uuid

import genealogia as g

EXCLUDED_DIRS = {'.git', '.agents', '.codex', '.aws', '.backups', '.archive', 'node_modules', 'dist', '.astro', '__pycache__', '.playwright-mcp'}
EXCLUDED_FILES = {'LOCK', 'PENDENTE', 'cookies.json', 'storage-state.json', 'auth.json', 'credentials.json'}
MAX_FILES = 100000
MAX_BYTES = 50 * 1024 ** 3
KEEP_RECENT = 4
KEEP_MONTHS = 12
ARCHIVE_NAME = re.compile(r'^(?P<tree>.+)-(?P<stamp>\d{8}T\d{6})-[0-9a-f]{8}\.tar\.gz(?:\.gpg)?$')


def sha_file(path):
  h = hashlib.sha256()
  with path.open('rb') as f:
    for block in iter(lambda: f.read(1024 * 1024), b''):
      h.update(block)
  return h.hexdigest()


def scan(root):
  files = {}
  directories = []
  for current, dirs, names in os.walk(root, followlinks=False):
    directory = Path(current)
    kept = []
    for name in sorted(dirs):
      path = directory / name
      if name in EXCLUDED_DIRS:
        continue
      g.require(not path.is_symlink(), f'Link simbólico não incluído: {path.relative_to(root)}')
      kept.append(name)
      directories.append(path.relative_to(root).as_posix())
    dirs[:] = kept
    for name in sorted(names):
      if name in EXCLUDED_FILES or name.startswith('.env') or name.endswith(('.pem', '.key')):
        continue
      path = directory / name
      g.require(path.is_file() and not path.is_symlink(), f'Arquivo especial não incluído: {path.relative_to(root)}')
      files[path.relative_to(root).as_posix()] = {'sha256': sha_file(path), 'bytes': path.stat().st_size}
  g.require(len(files) <= MAX_FILES and sum(f['bytes'] for f in files.values()) <= MAX_BYTES, 'Acervo excede limites do backup')
  return files, sorted(directories)


@contextmanager
def locked(root):
  history = g.safe_path(root, '.history')
  history.mkdir(exist_ok=True)
  g.require(not (history / 'PENDENTE').exists(), 'Revisão interrompida; recupere antes do backup')
  descriptor = os.open(history / 'LOCK', os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
  os.close(descriptor)
  try:
    yield
  finally:
    (history / 'LOCK').unlink(missing_ok=True)


def create(root, destination=None, write=False, encrypt=False):
  root = root.resolve()
  g.require((root / 'data').is_dir(), 'Genealogia sem data/')
  if encrypt:
    g.require(shutil.which('gpg'), 'GnuPG ausente; instale gnupg para criptografar')
  destination = destination or Path(__file__).resolve().parents[1] / '.backups'
  destination = destination.resolve()
  g.require(not destination.is_relative_to(root), 'Destino do backup deve ficar fora da genealogia')
  with locked(root):
    files, directories = scan(root)
    g.require(files, 'Acervo vazio')
    manifest = {'versao': 1, 'arvore': root.name, 'criado_em': datetime.now(timezone.utc).isoformat(), 'arquivos': files, 'diretorios': directories, 'exclusoes': sorted(EXCLUDED_DIRS | EXCLUDED_FILES) + ['.env*', '*.pem', '*.key']}
    print(f'{len(files)} arquivos; {sum(x["bytes"] for x in files.values())} bytes; criptografia: {encrypt}')
    if not write:
      print('Simulação: backup não criado. Use --gravar.')
      return None
    destination.mkdir(parents=True, exist_ok=True, mode=0o700)
    g.require(not (destination.stat().st_mode & 0o077), 'Pasta de backup deve ser privada (chmod 700)')
    stamp = datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S') + '-' + uuid.uuid4().hex[:8]
    output = destination / f'{root.name}-{stamp}.tar.gz{ ".gpg" if encrypt else ""}'
    with tempfile.TemporaryDirectory(prefix='.backup-', dir=destination) as temp:
      archive = Path(temp) / 'acervo.tar.gz'
      with tarfile.open(archive, 'w:gz') as tar:
        for name in sorted(files):
          tar.add(root / name, arcname='arvore/' + name, recursive=False)
        data = g.encode(manifest)
        import io
        info = tarfile.TarInfo('manifesto.json')
        info.size = len(data)
        info.mode = 0o600
        tar.addfile(info, io.BytesIO(data))
      after, after_dirs = scan(root)
      g.require(files == after and directories == after_dirs, 'Acervo mudou durante backup; arquivo descartado')
      verify_archive(archive)
      if encrypt:
        encrypted = Path(temp) / 'acervo.tar.gz.gpg'
        result = subprocess.run(['gpg', '--output', str(encrypted), '--symmetric', '--cipher-algo', 'AES256', str(archive)])
        g.require(result.returncode == 0, 'Criptografia falhou; backup não publicado')
        archive = encrypted
      os.chmod(archive, 0o600)
      # Unique name; never overwrite an existing archive.
      os.link(archive, output)  # Atomic publication, fails if name exists.
      checksum = sha_file(output)
      sidecar = output.with_name(output.name + '.sha256')
      descriptor = os.open(sidecar, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
      with os.fdopen(descriptor, 'w') as f:
        f.write(checksum + '  ' + output.name + '\n')
    print('Backup:', output)
    print('SHA-256:', checksum)
    return output


def safe_name(name):
  path = PurePosixPath(name)
  g.require(name and not path.is_absolute() and '..' not in path.parts and '\\' not in name and path.as_posix() == name, 'Caminho inseguro no backup')
  return path


def verify_archive(archive, restore=None):
  with tarfile.open(archive, 'r:gz') as tar:
    members = tar.getmembers()
    g.require(len(members) <= MAX_FILES + 1, 'Backup excede quantidade máxima de arquivos')
    index = {}
    for member in members:
      safe_name(member.name)
      g.require(member.isfile() and member.name not in index, 'Backup contém link, arquivo especial ou entrada duplicada')
      g.require(member.size >= 0, 'Tamanho inválido')
      index[member.name] = member
    g.require(sum(m.size for m in members) <= MAX_BYTES and 'manifesto.json' in index, 'Limites/manifesto inválidos')
    g.require(index['manifesto.json'].size < 50 * 1024 * 1024, 'Manifesto grande demais')
    manifest = json.load(tar.extractfile(index['manifesto.json']))
    g.require(manifest.get('versao') == 1 and isinstance(manifest.get('arquivos'), dict), 'Manifesto inválido')
    expected = {'manifesto.json'} | {'arvore/' + name for name in manifest['arquivos']}
    g.require(set(index) == expected, 'Arquivos não coincidem com manifesto')
    for directory in manifest.get('diretorios', []):
      safe_name(directory)
      if restore:
        (restore / directory).mkdir(parents=True, exist_ok=True, mode=0o700)
    for name, info in manifest['arquivos'].items():
      safe_name(name)
      member = index['arvore/' + name]
      g.require(member.size == info['bytes'], f'Tamanho divergente: {name}')
      stream = tar.extractfile(member)
      target = restore / name if restore else None
      if target:
        target.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
      h = hashlib.sha256()
      output = target.open('xb') if target else None
      try:
        if output:
          os.chmod(target, 0o600)
        for block in iter(lambda: stream.read(1024 * 1024), b''):
          h.update(block)
          if output:
            output.write(block)
      finally:
        if output:
          output.close()
      g.require(h.hexdigest() == info['sha256'], f'Hash divergente: {name}')
    return manifest


@contextmanager
def readable(archive):
  checksum_file = archive.with_name(archive.name + '.sha256')
  g.require(checksum_file.is_file(), 'Arquivo .sha256 ausente')
  expected = checksum_file.read_text().split()[0]
  g.require(sha_file(archive) == expected, 'Backup corrompido: hash externo divergente')
  if archive.suffix == '.gpg':
    g.require(shutil.which('gpg'), 'GnuPG não encontrado')
    with tempfile.TemporaryDirectory(prefix='aidams-decrypt-') as temp:
      path = Path(temp) / 'acervo.tar.gz'
      result = subprocess.run(['gpg', '--output', str(path), '--decrypt', str(archive)])
      g.require(result.returncode == 0, 'Não foi possível descriptografar')
      os.chmod(path, 0o600)
      yield path
  else:
    yield archive


def verify(archive, registrar=False):
  with readable(archive) as path:
    with tempfile.TemporaryDirectory(prefix='aidams-restore-check-') as temp:
      root = Path(temp) / 'restaurado'
      root.mkdir(mode=0o700)
      manifest = verify_archive(path, root)
      if (root / 'dados').is_dir() and not (root / 'data').exists():
        from migrate_directories import migrate
        migrate(root, write=True)
      g.validate(g.read_tree(root), root)
      legacy = not (root / 'data').is_dir()
      folder = 'dados' if legacy else 'data'
      if (root / folder / 'conciliacao.json').exists():
        state = g.load(root / folder / 'conciliacao.json')
        for name, content in g.report_files(state).items():
          if legacy:
            name = name.replace('data/', 'dados/', 1)
            if name.endswith('.md'):
              content = content.replace(b'data/', b'dados/')
          g.require((root / name).read_bytes() == content, 'Projeção restaurada incoerente')
      if registrar:
        receipt = {'versao': 1, 'arquivo': archive.name, 'sha256_backup': sha_file(archive), 'arvore': manifest['arvore'],
          'verificado_em': datetime.now(timezone.utc).isoformat(), 'metodo': 'restauracao_temporaria_hashes_dados_projecoes', 'arquivos': len(manifest['arquivos']),
          'dados_sha256': {name: info['sha256'] for name, info in manifest['arquivos'].items() if name.startswith(('data/', 'dados/')) or name in ('research/center.json', 'research/workbench.json')}}
        path = archive.with_name(archive.name + '.verificacao.json')
        temp_receipt = path.with_name(path.name + '.tmp-' + uuid.uuid4().hex)
        try:
          fd = os.open(temp_receipt, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
          with os.fdopen(fd, 'wb') as stream:
            stream.write(g.encode(receipt))
          os.replace(temp_receipt, path)
        finally:
          temp_receipt.unlink(missing_ok=True)
      print(f'Restauração temporária verificada: {len(manifest["arquivos"])} arquivos; hashes e dados válidos.')
      return manifest


def restore(archive, destination, write=False):
  g.require(not destination.exists(), 'Restauração exige destino novo; não sobrescreve uma árvore')
  with readable(archive) as path:
    manifest = verify_archive(path)
    if not write:
      print(f'Simulação: {len(manifest["arquivos"])} arquivos seriam restaurados em {destination}.')
      return
    destination.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='.restauracao-', dir=destination.parent) as temp:
      staged = Path(temp) / 'arvore'
      staged.mkdir(mode=0o700)
      verify_archive(path, staged)
      if (staged / 'dados').is_dir() and not (staged / 'data').exists():
        from migrate_directories import migrate
        migrate(staged, write=True)
      g.validate(g.read_tree(staged), staged)
      g.require(not destination.exists(), 'Destino foi criado durante restauração')
      staged.rename(destination)
    print('Restaurado:', destination)


def archives(destination):
  # Groups backups by tree; the timestamp in the name is UTC and sortable.
  groups = {}
  for path in sorted(destination.iterdir()) if destination.is_dir() else []:
    match = ARCHIVE_NAME.match(path.name)
    if match and path.is_file() and not path.is_symlink():
      groups.setdefault(match['tree'], []).append({'arquivo': path, 'momento': datetime.strptime(match['stamp'], '%Y%m%dT%H%M%S').replace(tzinfo=timezone.utc)})
  for items in groups.values():
    items.sort(key=lambda item: item['momento'], reverse=True)
  return groups


def latest_verified(destination, tree):
  best = None
  for path in destination.glob('*.verificacao.json'):
    try:
      receipt = g.load(path)
      if receipt.get('arvore') == tree and (best is None or receipt['verificado_em'] > best['verificado_em']):
        best = receipt
    except (ValueError, OSError, KeyError, TypeError):
      continue
  return best and best.get('arquivo')


def retention(items, verified=None, keep=KEEP_RECENT, months=KEEP_MONTHS):
  # Keeps the newest copies, the newest copy of each recent month and the last verified copy.
  keep_names, seen_months = {}, set()
  for index, item in enumerate(items):
    name, month = item['arquivo'].name, item['momento'].strftime('%Y-%m')
    if index < keep:
      keep_names[name] = 'recente'
    elif month not in seen_months and len(seen_months) < months:
      keep_names.setdefault(name, 'mensal')
    seen_months.add(month)
    if name == verified:
      keep_names[name] = 'ultimo_verificado'
  return keep_names


def companions(path):
  return [path.with_name(path.name + suffix) for suffix in ('.sha256', '.verificacao.json')]


def prune(destination=None, keep=KEEP_RECENT, months=KEEP_MONTHS, write=False):
  g.require(keep >= 1, 'Mantenha ao menos um backup por genealogia')
  destination = (destination or Path(__file__).resolve().parents[1] / '.backups').resolve()
  report = {'acao': 'gravar' if write else 'simulacao', 'pasta': str(destination), 'genealogias': []}
  freed = 0
  for tree, items in sorted(archives(destination).items()):
    kept = retention(items, latest_verified(destination, tree), keep, months)
    removed = [item['arquivo'] for item in items if item['arquivo'].name not in kept]
    size = sum(p.stat().st_size for path in removed for p in [path, *companions(path)] if p.is_file())
    freed += size
    report['genealogias'].append({'arvore': tree, 'total': len(items), 'mantidos': [{'arquivo': name, 'motivo': reason} for name, reason in kept.items()],
      'removidos': [path.name for path in removed], 'bytes_liberados': size})
    if write:
      for path in removed:
        for file in [*companions(path), path]:
          file.unlink(missing_ok=True)
  report['bytes_liberados'] = freed
  report['limites'] = ['Somente arquivos com o nome padrão do backup são considerados; outros arquivos da pasta ficam intactos.',
    'O backup mais recente verificado por restauração é sempre mantido.']
  if not write:
    report['proximo_passo'] = 'Repita com --gravar para remover os backups listados.'
  return report


def main():
  parser = argparse.ArgumentParser(description=__doc__)
  sub = parser.add_subparsers(dest='command', required=True)
  create_cmd = sub.add_parser('criar')
  create_cmd.add_argument('--arvore', type=Path, required=True)
  create_cmd.add_argument('--destino', type=Path)
  create_cmd.add_argument('--criptografar', action='store_true')
  create_cmd.add_argument('--gravar', action='store_true')
  check = sub.add_parser('verificar'); check.add_argument('--arquivo', required=True, type=Path)
  restore_cmd = sub.add_parser('restaurar')
  restore_cmd.add_argument('--arquivo', required=True, type=Path)
  restore_cmd.add_argument('--destino', required=True, type=Path)
  restore_cmd.add_argument('--gravar', action='store_true')
  prune_cmd = sub.add_parser('limpar', help='Remover backups antigos, mantendo os recentes, um por mês e o último verificado')
  prune_cmd.add_argument('--destino', type=Path)
  prune_cmd.add_argument('--manter', type=int, default=KEEP_RECENT)
  prune_cmd.add_argument('--meses', type=int, default=KEEP_MONTHS)
  prune_cmd.add_argument('--gravar', action='store_true')
  args = parser.parse_args()
  try:
    if args.command == 'criar': create(args.arvore, args.destino, args.gravar, args.criptografar)
    elif args.command == 'verificar': verify(args.arquivo, registrar=True)
    elif args.command == 'limpar': print(json.dumps(prune(args.destino, args.manter, args.meses, args.gravar), ensure_ascii=False, indent=2))
    else: restore(args.arquivo, args.destino, args.gravar)
    return 0
  except (ValueError, KeyError, OSError, tarfile.TarError, EOFError) as exc:
    print(f'Erro: {exc}', file=sys.stderr)
    return 1


if __name__ == '__main__': sys.exit(main())
