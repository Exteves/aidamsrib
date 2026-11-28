#!/usr/bin/env python3
"""Impede que dados genealógicos privados, sessões ou credenciais entrem no Git.

Sem opções confere os arquivos preparados para o commit (uso como hook pre-commit);
`--todos` confere todos os arquivos versionados (uso no CI).
"""
import argparse
from pathlib import Path, PurePosixPath
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
ALLOWED = {'inbox/.gitkeep', 'inbox/LEIA-ME.md'}
PRIVATE_PREFIXES = ('trees/', 'inbox/', '.backups/', '.evaluations/', '.exports/', '.playwright-mcp/')
PRIVATE_PARTS = {'.history', '.archive'}
SECRET_NAMES = {'cookies.json', 'storage-state.json', 'auth.json', 'credentials.json', 'id_rsa', 'id_ed25519'}
SECRET_SUFFIXES = ('.pem', '.key', '.p12', '.pfx')
HOOK = '#!/bin/sh\n# Instalado por scripts/guarda_privacidade.py\nexec python3 scripts/guarda_privacidade.py\n'


def problem(name):
  path = PurePosixPath(name)
  if name in ALLOWED:
    return None
  if name.startswith(PRIVATE_PREFIXES):
    return 'dados privados (genealogias, caixa de entrada, backups ou avaliações)'
  if PRIVATE_PARTS & set(path.parts):
    return 'histórico ou índice privado de uma genealogia'
  if path.name in SECRET_NAMES or path.name.startswith('.env') or path.suffix in SECRET_SUFFIXES:
    return 'possível credencial ou sessão'
  return None


def files(all_files=False):
  command = ['git', 'ls-files', '-z'] if all_files else ['git', 'diff', '--cached', '--name-only', '--diff-filter=ACMR', '-z']
  output = subprocess.run(command, cwd=ROOT, capture_output=True, check=True).stdout.decode()
  return [name for name in output.split('\0') if name]


def install_hook():
  hooks = Path(subprocess.run(['git', 'rev-parse', '--git-path', 'hooks'], cwd=ROOT, capture_output=True, text=True, check=True).stdout.strip())
  hook = (ROOT / hooks / 'pre-commit') if not hooks.is_absolute() else hooks / 'pre-commit'
  if hook.exists() and hook.read_text() != HOOK:
    print(f'Já existe um hook em {hook}; acrescente a ele: python3 scripts/guarda_privacidade.py', file=sys.stderr)
    return 1
  hook.parent.mkdir(parents=True, exist_ok=True)
  hook.write_text(HOOK)
  hook.chmod(0o755)
  print(f'Hook pre-commit instalado: {hook}')
  return 0


def main(argv=None):
  parser = argparse.ArgumentParser(description=__doc__)
  parser.add_argument('--todos', action='store_true', help='Conferir todos os arquivos versionados')
  parser.add_argument('--instalar-hook', action='store_true', help='Instalar como hook pre-commit deste clone')
  args = parser.parse_args(argv)
  if args.instalar_hook:
    return install_hook()
  found = [(name, reason) for name in files(args.todos) if (reason := problem(name))]
  for name, reason in found:
    print(f'Bloqueado: {name} — {reason}', file=sys.stderr)
  if found:
    print('Remova esses arquivos do commit (git restore --staged <arquivo>) e confira o .gitignore.', file=sys.stderr)
    return 1
  print('Nenhum dado privado entre os arquivos conferidos.')
  return 0


if __name__ == '__main__':
  sys.exit(main())
