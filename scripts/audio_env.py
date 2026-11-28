#!/usr/bin/env python3
"""Instala dependências opcionais de áudio na .venv e baixa um modelo local."""
import argparse
import os
import subprocess
import sys
import python_env


def main():
  parser = argparse.ArgumentParser(description=__doc__)
  parser.add_argument('--modelo', choices=['tiny', 'base', 'small', 'medium', 'large-v3'], default='base')
  parser.add_argument('--check', action='store_true')
  args = parser.parse_args()
  if not args.check:
    if not python_env.PYTHON.is_file():
      python_env.setup()
    subprocess.run([str(python_env.PYTHON), '-m', 'pip', 'install', '-r', str(python_env.ROOT / 'requirements-audio.txt')], check=True)
  code = 'from faster_whisper import WhisperModel; import sys; WhisperModel(sys.argv[1], device="cpu", compute_type="int8", local_files_only=sys.argv[2] == "check"); print("Áudio pronto: modelo", sys.argv[1])'
  env = {**os.environ, 'HF_HUB_DISABLE_TELEMETRY': '1', 'HF_HUB_DISABLE_IMPLICIT_TOKEN': '1'}
  return subprocess.run([str(python_env.PYTHON), '-c', code, args.modelo, 'check' if args.check else 'download'], env=env).returncode


if __name__ == '__main__':
  try:
    sys.exit(main())
  except (OSError, subprocess.SubprocessError) as exc:
    print('Falha ao preparar áudio: ' + str(exc), file=sys.stderr)
    sys.exit(1)
