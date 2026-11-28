#!/usr/bin/env python3
"""Prepara ferramentas documentais no Ubuntu/Debian, incluindo WSL."""
import argparse
import os
from pathlib import Path
import shlex
import shutil
import subprocess
import sys

TOOLS = {
  'poppler-utils': ('pdftotext', 'pdftoppm', 'pdfinfo'),
  'tesseract-ocr': ('tesseract',),
  'ocrmypdf': ('ocrmypdf',),
}
LANGUAGES = {'por': 'tesseract-ocr-por', 'osd': 'tesseract-ocr-osd'}


def inventory():
  tools = {tool: shutil.which(tool) for commands in TOOLS.values() for tool in commands}
  langs = set()
  if tools['tesseract']:
    result = subprocess.run(['tesseract', '--list-langs'], capture_output=True, text=True)
    if result.returncode == 0:
      langs = set(result.stdout.splitlines())
  missing = [package for package, commands in TOOLS.items() if any(not tools[c] for c in commands)]
  missing += [package for lang, package in LANGUAGES.items() if lang not in langs]
  return tools, langs, missing


def supported_system():
  release = Path('/etc/os-release')
  if not release.is_file():
    return False
  values = dict(line.split('=', 1) for line in release.read_text().splitlines() if '=' in line)
  family = ' '.join(values.get(key, '').strip('"') for key in ('ID', 'ID_LIKE')).split()
  return any(name in ('ubuntu', 'debian') for name in family) and bool(shutil.which('apt-get'))


def verify():
  tools, langs, missing = inventory()
  for tool, path in tools.items():
    print(f'{tool}: {path or "não encontrado"}')
  print('Idiomas OCR:', ', '.join(sorted(langs)) or 'indisponíveis')
  if missing:
    print('Dependências ausentes:', ', '.join(missing))
    return False
  for command in (['pdftotext', '-v'], ['pdftoppm', '-v'], ['pdfinfo', '-v'], ['tesseract', '--version'], ['ocrmypdf', '--version']):
    result = subprocess.run(command, capture_output=True, text=True)
    if result.returncode:
      print(f'Falha ao executar {command[0]}: {(result.stderr or result.stdout).strip()}', file=sys.stderr)
      return False
    lines = (result.stdout or result.stderr).strip().splitlines()
    print(lines[0] if lines else command[0] + ': executado')
  return True


def main(argv=None):
  parser = argparse.ArgumentParser(description=__doc__)
  modes = parser.add_mutually_exclusive_group()
  modes.add_argument('--check', action='store_true', help='Somente verificar; não instala nem acessa a rede')
  modes.add_argument('--dry-run', action='store_true', help='Mostrar o plano sem instalar')
  args = parser.parse_args(argv)
  try:
    if args.check:
      ready = verify()
      if not ready:
        print('Execute npm run setup na raiz do repositório para preparar o ambiente.')
      return 0 if ready else 1
    _, _, missing = inventory()
    if not missing:
      return 0 if verify() else 1
    if not supported_system():
      print('Instalação automática disponível apenas em Ubuntu/Debian com apt-get. No Windows, execute dentro do WSL.', file=sys.stderr)
      return 1
    prefix = [] if os.geteuid() == 0 else ['sudo']
    if prefix and not shutil.which('sudo'):
      print('sudo não encontrado. Execute este script como administrador do sistema Linux.', file=sys.stderr)
      return 1
    commands = [prefix + ['apt-get', 'update'], prefix + ['apt-get', 'install', '-y', *missing]]
    for command in commands:
      print(shlex.join(command), flush=True)
    if args.dry_run:
      print('Simulação: nenhum pacote instalado e nenhuma alteração no sistema.')
      return 0
    print('O sudo poderá solicitar sua senha no terminal. Ela não é armazenada pelo harness.', flush=True)
    for command in commands:
      result = subprocess.run(command)
      if result.returncode:
        print('Preparação interrompida. Confira a mensagem do apt/sudo acima e execute novamente após resolver a causa.', file=sys.stderr)
        return 1
    if not verify():
      print('A instalação terminou, mas a verificação falhou; ambiente ainda não está pronto.', file=sys.stderr)
      return 1
    print('Ambiente documental pronto: PDFs, renderização e OCR em português.')
    return 0
  except (OSError, subprocess.SubprocessError) as exc:
    print(f'Erro na preparação: {exc}', file=sys.stderr)
    return 1
  except KeyboardInterrupt:
    print('\nPreparação interrompida pelo usuário; execute novamente para verificar o estado.', file=sys.stderr)
    return 130


if __name__ == '__main__':
  sys.exit(main())
