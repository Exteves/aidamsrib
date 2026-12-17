"""Conferência e extração de contribuições. Nenhuma resposta vira fato automaticamente."""
import argparse
import base64
import json
from pathlib import Path
import re
import sys
from uuid import UUID

from atomic_io import require, safe_path


def review(root, filename, write=False):
  root = root.resolve()
  path = safe_path(root, filename)
  require(path == root / filename and path.parent == root / 'inbox' and path.suffix == '.json' and path.stat().st_size <= 18000000, 'Selecione a resposta na caixa de entrada.')
  reply = json.loads(path.read_text())
  require(reply['autorizacao'] is True, 'Falta autorização.')
  ref = str(UUID(reply['referencia']))
  for field, limit in [('pergunta', 500), ('resposta', 10000)]:
    require(isinstance(reply[field], str) and 0 < len(reply[field].strip()) <= limit, 'Texto inválido.')
  dest = 'inbox/reply-' + ref
  folder = safe_path(root, dest)
  require(folder == root / dest and not folder.exists(), 'Resposta já extraída ou destino inválido.')
  files = {}
  for item in reply['anexos']:
    name = item['nome']
    require(isinstance(name, str) and re.fullmatch(r'[\w .()-]+\.(?:jpg|jpeg|png|webp|pdf|mp3|wav|m4a|ogg|flac|webm)', name, re.I) and name not in files, 'Anexo inválido ou repetido.')
    header, payload = item['dados'].split(',', 1)
    require(header.startswith('data:') and header.endswith(';base64'), 'Formato de anexo inválido.')
    files[name] = base64.b64decode(payload, validate=True)
  require(sum(map(len, files.values())) <= 12000000, 'Anexos excedem 12 MB.')
  if write and files:
    folder.mkdir(mode=0o700)
    try:
      for name, content in files.items():
        with (folder / name).open('xb') as stream: stream.write(content)
    except OSError:
      for name in files: (folder / name).unlink(missing_ok=True)
      folder.rmdir()
      raise
  return {'referencia': ref, 'pergunta': reply['pergunta'], 'relato': reply['resposta'], 'anexos': list(files), 'extraidos': len(files) if write else 0}


if __name__ == '__main__':
  parser = argparse.ArgumentParser(description=__doc__)
  parser.add_argument('--arvore', type=Path, required=True)
  parser.add_argument('--arquivo', required=True)
  parser.add_argument('--gravar', action='store_true')
  args = parser.parse_args()
  try: print(json.dumps(review(args.arvore, args.arquivo, args.gravar), ensure_ascii=False))
  except (ValueError, KeyError, AttributeError, TypeError, OSError) as error: sys.exit(f'Erro na contribuição: {error}')
