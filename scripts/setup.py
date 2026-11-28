#!/usr/bin/env python3
"""Prepara ferramentas documentais e análise em um comando."""
import os
from pathlib import Path
import sys
import subprocess
import preparar_ambiente
import guarda_privacidade
import onboarding
import python_env


def private_folders():
  # trees/ and the initial inbox hold family documents: owner-only from the start.
  root = Path(__file__).resolve().parents[1]
  for name in ('trees', 'inbox'):
    path = root / name
    if not path.is_symlink():
      path.mkdir(mode=0o700, exist_ok=True)
      os.chmod(path, 0o700)
  # The pre-commit guard keeps family data out of commits in this clone.
  if (root / '.git').exists():
    try:
      guarda_privacidade.install_hook()
    except (OSError, subprocess.SubprocessError) as exc:
      print('Hook de privacidade não instalado: ' + str(exc), file=sys.stderr)


def audio_status():
  # Transcription is optional (npm run setup:audio); --check only reports it, never fails on it.
  if not python_env.PYTHON.is_file():
    return False
  script = Path(__file__).with_name('audio_env.py')
  try:
    return subprocess.run([sys.executable, str(script), '--check'], capture_output=True, timeout=120).returncode == 0
  except (OSError, subprocess.SubprocessError):
    return False


if __name__ == '__main__':
  try:
    if '--dry-run' not in sys.argv and '--check' not in sys.argv:
      private_folders()
    result = preparar_ambiente.main()
    if not result:
      result = python_env.setup(check='--check' in sys.argv, dry_run='--dry-run' in sys.argv)
  except (OSError, subprocess.SubprocessError) as exc:
    print('Falha na preparação analítica: ' + str(exc), file=sys.stderr)
    result = 1
  if '--check' in sys.argv:
    print('Transcrição de áudio (opcional): ' + ('pronta.' if audio_status() else 'não preparada; antes de transcrever gravações, execute npm run setup:audio.'))
  # After a successful setup, point to the first genealogy instead of ending on tool versions.
  if not result and '--dry-run' not in sys.argv:
    print(onboarding.next_steps())
  sys.exit(result)
