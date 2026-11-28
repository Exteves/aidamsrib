#!/usr/bin/env python3
"""Compara observações dos portais sem modificar a genealogia."""
import argparse
import hashlib
import json
from pathlib import Path
import os
import sys
import unicodedata

import semantica_capturas as semantic


def normalized(value):
  return ' '.join(unicodedata.normalize('NFC', str(value)).split())


def records(capture, semantic_mode=False):
  result = {}
  def add(key, value):
    value = value if semantic_mode and isinstance(value, dict) else normalized(value)
    if key in result and result[key] != value:
      raise ValueError('Observações conflitantes da mesma chave na captura: ' + key)
    result[key] = value
  if isinstance(capture, dict) and capture.get('versao') == 1 and 'portal' in capture:
    portal = capture['portal']
    if portal not in ('familysearch', 'civil-registry'):
      raise ValueError('Portal desconhecido')
    pages = capture.get('paginas', []) + capture.get('detalhes', [])
  elif isinstance(capture, list):
    portal, pages = 'familysearch', capture
  elif isinstance(capture, dict) and set(capture) <= {'pedidos', 'buscas'}:
    portal, pages = 'civil-registry', capture.get('pedidos', []) + capture.get('buscas', [])
  elif isinstance(capture, dict) and capture and all(isinstance(v, dict) and 'url' in v for v in capture.values()):
    pages = list(capture.values())
    portal = 'familysearch' if all('familysearch.org/' in p['url'] for p in pages) else 'civil-registry'
  else:
    raise ValueError('Formato de captura não reconhecido; forneça observações brutas, não a comparação derivada')
  for page in pages:
    if not isinstance(page, dict):
      raise ValueError('Página inválida')
    if page.get('estado') not in (None, 'lida'):
      continue
    url = page.get('url', '').split('?')[0].split('#')[0].rstrip('/')
    if not url:
      raise ValueError('Observação sem URL')
    rows = page.get('linhas', page.get('rows', []))
    if rows:
      for row in rows:
        cells = row.get('campos', row.get('cells', []))
        if not cells:
          raise ValueError('Linha sem campos')
        # The URL preserves section identity; sequence/page numbers are not record IDs.
        key = row.get('url') or url + '#registro=' + normalized(cells[0])
        key = key.split('?')[0] if row.get('url') else key
        add(key, json.dumps(cells, ensure_ascii=False))
    else:
      text = page.get('texto', page.get('text', ''))
      if text:
        parsed = semantic.profile(page) if semantic_mode and portal == 'familysearch' else None
        add(url, parsed if parsed is not None else text)
  if not result:
    raise ValueError('Captura sem observações utilizáveis')
  return portal, result


def compare(before, after):
  p1, old = records(before, semantic_mode=True)
  p2, new = records(after, semantic_mode=True)
  if p1 != p2:
    raise ValueError('Não é possível comparar portais diferentes')
  d1, d2 = (c.get('consultado_em') if isinstance(c, dict) else None for c in (before, after))
  if d1 and d2:
    from datetime import datetime
    if datetime.fromisoformat(d1.replace('Z', '+00:00')) > datetime.fromisoformat(d2.replace('Z', '+00:00')):
      raise ValueError('Capturas estão em ordem cronológica inversa')
  changes = []
  for key in sorted(old.keys() | new.keys()):
    if key not in old:
      status = 'nova_observacao'
    elif key not in new:
      status = 'nao_observado_na_captura_atual'
    elif isinstance(old[key], dict) and isinstance(new[key], dict):
      fields = semantic.differences(old[key]['campos'], new[key]['campos'])
      if fields:
        status = 'campos_genealogicos_alterados'
      elif not old[key]['campos'] and not new[key]['campos'] and old[key].get('texto_bruto') != new[key].get('texto_bruto'):
        status = 'conteudo_alterado'
      else:
        continue
    elif old[key] != new[key]:
      status = 'conteudo_alterado'
    else:
      continue
    change = {'chave': key, 'tipo': status, 'antes': old.get(key), 'depois': new.get(key), 'revisao': 'pendente'}
    if status == 'campos_genealogicos_alterados':
      change['campos'] = fields
    changes.append(change)
  return {'versao': 2, 'portal': p1, 'datas': {'antes': d1, 'depois': d2},
    'cobertura': [{'estado': c.get('estado', 'desconhecida'), 'escopo': c.get('escopo'), 'erros': c.get('erros', [])} if isinstance(c, dict) else {'estado': 'desconhecida'} for c in (before, after)],
    'limites': ['FamilySearch: campos reconhecidos por seção; Registro Civil: texto/linhas. Campos não interpretados não são avaliados.',
      'Ausência de observação não comprova exclusão. Capturas completas são completas apenas no escopo informado.',
      'Não avalia identidade, parentesco nem compatibilidade integral; nenhuma alteração genealógica é aplicada.'],
    'extracao': {'antes': {k: v['limites'] for k, v in old.items() if isinstance(v, dict)}, 'depois': {k: v['limites'] for k, v in new.items() if isinstance(v, dict)}},
    'observacoes_antes': len(old), 'observacoes_depois': len(new), 'alteracoes': changes}


def main():
  parser = argparse.ArgumentParser(description=__doc__)
  parser.add_argument('--antes', required=True, type=Path)
  parser.add_argument('--depois', required=True, type=Path)
  parser.add_argument('--saida', type=Path)
  args = parser.parse_args()
  try:
    raw = [p.read_bytes() for p in (args.antes, args.depois)]
    report = compare(*(json.loads(b) for b in raw))
    report['capturas'] = [{'arquivo': str(p), 'sha256': hashlib.sha256(b).hexdigest()} for p, b in zip((args.antes, args.depois), raw)]
    if args.saida:
      args.saida.parent.mkdir(parents=True, exist_ok=True)
      descriptor = os.open(args.saida, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
      with os.fdopen(descriptor, 'w', encoding='utf-8') as f:
        f.write(json.dumps(report, ensure_ascii=False, indent=2) + '\n')
      args.saida.chmod(0o600)
    print(f'{len(report["alteracoes"])} mudanças de observação; revisão humana pendente.')
    if not args.saida:
      print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0
  except (ValueError, OSError, KeyError, TypeError) as exc:
    print(f'Erro: {exc}', file=sys.stderr)
    return 1


if __name__ == '__main__': sys.exit(main())
