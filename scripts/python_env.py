#!/usr/bin/env python3
"""Ambiente Python privado para análise e execução dos comandos do harness."""
import os
from pathlib import Path
import subprocess
import sys
import urllib.request
import venv

ROOT = Path(__file__).resolve().parents[1]
ENV = ROOT / '.venv'
PYTHON = ENV / 'bin/python'


def ready():
  return PYTHON.is_file() and subprocess.run([str(PYTHON), '-c', 'import pandas'], capture_output=True).returncode == 0


def setup(check=False, dry_run=False):
  if check:
    ok = ready()
    print('Análise pandas: ' + ('pronta' if ok else 'ausente; execute npm run setup:analysis'))
    return 0 if ok else 1
  if dry_run:
    print('Simulação: preparar .venv/ e instalar requirements-analysis.txt, sem alterar o Python do sistema.')
    return 0
  if not PYTHON.is_file() or not (ENV / 'pyvenv.cfg').is_file():
    venv.EnvBuilder(with_pip=False, symlinks=True).create(ENV)
  env = {**os.environ, 'PIP_CACHE_DIR': str(ENV / '.cache')}
  if subprocess.run([str(PYTHON), '-m', 'pip', '--version'], capture_output=True).returncode:
    # Debian may lack ensurepip; use the official PyPA bootstrap in this venv only.
    bootstrap = ENV / 'get-pip.py'
    with urllib.request.urlopen('https://bootstrap.pypa.io/get-pip.py', timeout=60) as response:
      bootstrap.write_bytes(response.read())
    subprocess.run([str(PYTHON), str(bootstrap)], check=True, env=env)
    bootstrap.unlink()
  subprocess.run([str(PYTHON), '-m', 'pip', 'install', '-r', str(ROOT / 'requirements-analysis.txt')], check=True, env=env)
  return setup(check=True)


def main():
  args = sys.argv[1:]
  if args and args[0] in ('--setup', '--check', '--dry-run'):
    return setup(check=args[0] == '--check', dry_run=args[0] == '--dry-run')
  executable = str(PYTHON) if PYTHON.is_file() else sys.executable
  os.execv(executable, [executable, *args])


if __name__ == '__main__':
  try:
    sys.exit(main())
  except (OSError, subprocess.SubprocessError) as exc:
    print('Falha ao preparar análise: ' + str(exc), file=sys.stderr)
    sys.exit(1)
