"""Cópias privadas protegidas por GnuPG. A senha fica no pinentry do sistema."""
import argparse
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

from atomic_io import safe_path, require


def vault(root, source, restore=False, write=False):
  root = root.resolve()
  require((root / 'data/arvore.json').is_file(), 'Árvore inválida.')
  path = safe_path(root, source)
  require(path == root / source and path.is_file(), 'Arquivo inexistente ou simbólico.')
  area = 'research/restored' if restore else 'research/vault'
  dest = safe_path(root, area)
  require(dest == root / area, 'Destino inválido.')
  if restore:
    require(path.parent == root / 'research/vault' and path.suffix == '.gpg', 'Selecione uma cópia do cofre.')
  else:
    require(path.relative_to(root).parts[0] in ('sources', 'research', 'inbox') and path.suffix != '.gpg', 'Escolha documento ou arquivo de pesquisa.')
  target = dest / (path.stem if restore else path.name + '.gpg')
  require(not target.exists() and not target.is_symlink(), 'Destino já existe.')
  require(shutil.which('gpg'), 'GnuPG indisponível.')
  if not write: return target
  dest.mkdir(parents=True, exist_ok=True, mode=0o700)
  with tempfile.TemporaryDirectory(dir=dest) as folder:
    output = Path(folder) / 'copy'
    action = ['--decrypt'] if restore else ['--symmetric', '--cipher-algo', 'AES256', '--no-symkey-cache']
    subprocess.run(['gpg', '--output', str(output), *action, '--', str(path)], check=True)
    output.chmod(0o600)
    os.link(output, target)
  return target


if __name__ == '__main__':
  parser = argparse.ArgumentParser(description=__doc__)
  parser.add_argument('--arvore', type=Path, required=True)
  parser.add_argument('--arquivo', required=True)
  parser.add_argument('--restaurar', action='store_true')
  parser.add_argument('--gravar', action='store_true')
  args = parser.parse_args()
  try:
    print('Destino:' if args.gravar else 'Simulação:', vault(args.arvore, args.arquivo, args.restaurar, args.gravar))
  except (OSError, ValueError, subprocess.CalledProcessError) as error:
    sys.exit(f'Erro no cofre: {error}')
