"""Checkpoints por página; derivações válidas podem ser reencontradas após interrupção."""
import contextlib
import io
from pathlib import Path
import re
import subprocess

import genealogia as g
import documentos as d

STATE = 'data/lotes-documentais.json'


def valid_manifest(root, name, config, page):
  try:
    path = g.safe_path(root, name)
    manifest = g.load(path)
    if any(manifest.get(k) != v for k, v in config.items()):
      return None
    if not any(p.get('pagina_pdf') == page for p in manifest.get('paginas_processadas', [])):
      return None
    # A complete page requires text and original-page render, not just a log entry.
    suffix = f'pagina-{page:04d}'
    items = [a for a in manifest.get('arquivos', []) if Path(a['caminho']).name in (suffix + '.txt', suffix + '.original.txt', suffix + '.png', 'pesquisavel.pdf')]
    if not all(any(a['caminho'].endswith(suffix + extension) for a in items) for extension in ('.txt', '.original.txt', '.png')):
      return None
    for item in items:
      artifact = g.safe_path(root, item['caminho'])
      if not artifact.is_file() or g.digest(artifact.read_bytes()) != item['sha256']:
        return None
    return {'estado': 'processada_nao_revisada', 'manifesto': name, 'sha256_manifesto': g.digest(path.read_bytes()), 'arquivos': items}
  except (ValueError, OSError, KeyError, TypeError):
    return None


def candidates(root, source, job):
  names = []
  for entry in job.get('paginas', {}).values():
    if entry.get('manifesto'):
      names.append(entry['manifesto'])
  if source.get('processamento_documental', {}).get('manifesto'):
    names.append(source['processamento_documental']['manifesto'])
  directory = g.safe_path(root, f'sources/{source["id"]}/processamento')
  if directory.is_dir():
    names.extend(str(p.relative_to(root)) for p in sorted(directory.glob('*/manifesto.json'), reverse=True))
  return list(dict.fromkeys(names))



def page_candidates(root, names, config, job):
  result = {}
  pinned = {entry['manifesto']: entry['sha256_manifesto'] for entry in job.get('paginas', {}).values() if entry.get('manifesto') and entry.get('sha256_manifesto')}
  for name in names:
    try:
      path = g.safe_path(root, name)
      content = path.read_bytes()
      if name in pinned and g.digest(content) != pinned[name]:
        continue
      import json
      manifest = json.loads(content)
      if any(manifest.get(k) != v for k, v in config.items()):
        continue
      for page in manifest.get('paginas_processadas', []):
        result.setdefault(page['pagina_pdf'], []).append(name)
    except (ValueError, OSError, KeyError, TypeError):
      continue
  return result


def checkpoint(root, ledger, expected_before):
  g.require(not (root / '.history/PENDENTE').exists(), 'Revisão interrompida; execute recuperar')
  if g.encode(ledger) == expected_before:
    return expected_before
  expected = g.snapshots(root)
  expected[STATE] = expected_before
  files = {name: value for name, value in expected.items() if value is not None and name != STATE}
  files[STATE] = g.encode(ledger)
  g.commit(root, files, 'Checkpoint de lote documental por página', expected)
  return files[STATE]


def process_batch(root, ids=None, pages=None, manuscript=False, write=False, limit=20, redo=False):
  g.require(type(limit) is int and 1 <= limit <= 100, 'Limite deve ser de 1 a 100 tentativas de página')
  g.require(not (root / '.history/PENDENTE').exists(), 'Revisão interrompida; execute recuperar')
  data = g.read_tree(root)
  g.validate(data, root)
  sources = [s for s in data['fontes'] if s.get('caminho', '').lower().endswith('.pdf')]
  if ids is not None:
    g.require(ids and len(ids) == len(set(ids)), 'Informe fontes sem duplicatas')
    g.require(set(ids) <= {s['id'] for s in sources}, 'Fonte inexistente ou sem PDF local')
    sources = [s for s in sources if s['id'] in ids]
  g.require(sources, 'Nenhum PDF selecionado')
  ledger_path = g.safe_path(root, STATE)
  before = ledger_path.read_bytes() if ledger_path.exists() else None
  import json
  ledger = json.loads(before) if before else {'versao': 1, 'trabalhos': {}}
  g.require(ledger.get('versao') == 1 and isinstance(ledger.get('trabalhos'), dict), 'Índice de lotes inválido')
  summary = {'versao': 1, 'simulacao': not write, 'limite_tentativas': limit, 'tentativas': 0, 'fontes': [], 'limite': 'Processamento técnico; todas as páginas continuam aguardando revisão visual.'}
  for source in sources:
    item = {'fonte': source['id'], 'reaproveitadas': [], 'processadas': [], 'falhas': [], 'pendentes': []}
    summary['fontes'].append(item)
    config = None
    job = None
    key = None
    try:
      original = g.safe_path(root, source['caminho'])
      content = original.read_bytes()
      g.require(len(content) <= d.MAX_BYTES and d.file_type(original, content) == 'documento_pdf', 'PDF inválido ou maior que 100 MiB')
      config = {'original_sha256': g.digest(content), 'manuscrito': manuscript, 'dpi': 150, 'idioma': 'por', 'versao_pipeline': 1}
      key = source['id'] + '-' + g.digest(g.encode(config))[:20]
      job = ledger['trabalhos'].setdefault(key, {'fonte': source['id'], **config, 'paginas': {}})
      info = d.run_tool(['pdfinfo', str(original)]).decode(errors='replace')
      total_match = re.search(r'^Pages:\s+(\d+)', info, re.M)
      g.require(total_match is not None, 'Total de páginas não identificado')
      total = int(total_match[1])
      g.require(1 <= total <= 10000, 'Lote aceita PDFs com até 10000 páginas')
      selected = list(range(1, total + 1)) if pages in (None, 'todas') else d.selected_pages(pages, total, maximum=10000)
      job['total_paginas'] = total
      job['solicitadas'] = sorted(set(job.get('solicitadas', [])) | set(selected))
      names = candidates(root, source, job)
      by_page = page_candidates(root, names, config, job)
      for page in selected:
        cached = None
        if not redo:
          for name in by_page.get(page, []):
            cached = valid_manifest(root, name, config, page)
            if cached:
              break
        if cached:
          job['paginas'][str(page)] = cached
          item['reaproveitadas'].append(page)
          continue
        job['paginas'][str(page)] = {'estado': 'pendente', 'motivo': 'Ainda não processada ou derivados/configuração não conferem'}
        if not write or summary['tentativas'] >= limit:
          item['pendentes'].append(page)
          continue
        # Persist the intent before work. A crash between artifact and index commits
        # is recovered by rediscovering and hashing the page manifest next time.
        before = checkpoint(root, ledger, before)
        summary['tentativas'] += 1
        try:
          with contextlib.redirect_stdout(io.StringIO()):
            d.process_pdf(root, source['id'], str(page), manuscript=manuscript, write=True, redo=True)  # This page already failed the batch cache checks.
          refreshed = next(s for s in g.read_tree(root)['fontes'] if s['id'] == source['id'])
          name = refreshed['processamento_documental']['manifesto']
          entry = valid_manifest(root, name, config, page)
          g.require(entry is not None, 'Derivados produzidos não passaram na verificação')
          job['paginas'][str(page)] = entry
          item['processadas'].append(page)
          by_page.setdefault(page, []).insert(0, name)
        except (ValueError, OSError, KeyError, TypeError, subprocess.SubprocessError) as exc:
          job['paginas'][str(page)] = {'estado': 'falhou', 'erro': str(exc), 'data': d.now()}
          item['falhas'].append({'pagina_pdf': page, 'erro': str(exc)})
        before = checkpoint(root, ledger, before)
      job['estado'] = 'parcial' if any(p.get('estado') != 'processada_nao_revisada' for p in job['paginas'].values()) else 'processado_nao_revisado'
      job.pop('erro', None)
    except (ValueError, OSError, KeyError, TypeError, subprocess.SubprocessError) as exc:
      item['falhas'].append({'etapa': 'documento', 'erro': str(exc)})
      if job is not None:
        job['estado'], job['erro'] = 'falhou', str(exc)
      else:
        # Even unreadable/missing documents retain a source-level diagnostic.
        key = source['id'] + '-entrada-indisponivel'
        ledger['trabalhos'][key] = {'fonte': source['id'], 'estado': 'falhou', 'erro': str(exc), 'paginas': {}}
    if write and g.encode(ledger) != before:
      before = checkpoint(root, ledger, before)
  return summary
