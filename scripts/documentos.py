#!/usr/bin/env python3
"""Importação preservando bytes e processamento local de PDFs, com revisão humana pendente."""
import argparse
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
from urllib.parse import urlparse
import uuid

import genealogia as g
import python_env

MAX_BYTES = 100 * 1024 * 1024
OCR_IMAGES = ('.png', '.jpg', '.jpeg', '.tif', '.tiff')


def now():
  return datetime.now(timezone.utc).isoformat()


def file_type(path, content):
  suffix = path.suffix.lower()
  if suffix == '.pdf' and content.lstrip().startswith(b'%PDF-'):
    return 'documento_pdf'
  if suffix in ('.png', '.jpg', '.jpeg', '.tif', '.tiff', '.webp'):
    if content.startswith((b'\x89PNG\r\n\x1a\n', b'\xff\xd8\xff', b'II*\x00', b'MM\x00*')) or (content.startswith(b'RIFF') and content[8:12] == b'WEBP'):
      return 'imagem_documental'
  if suffix == '.ged' and re.search(br'(?m)^0 HEAD\s*$', content[:65536].replace(b'\r', b'')):
    return 'arquivo_gedcom'
  audio = ((suffix == '.wav' and content.startswith(b'RIFF') and content[8:12] == b'WAVE')
    or (suffix == '.flac' and content.startswith(b'fLaC'))
    or (suffix in ('.ogg', '.opus') and content.startswith(b'OggS'))
    or (suffix == '.mp3' and (content.startswith(b'ID3') or len(content) > 1 and content[0] == 255 and content[1] & 224 == 224))
    or (suffix == '.m4a' and content[4:8] == b'ftyp'))
  if audio:
    return 'audio_documental'
  return None


def commit_artifacts(root, data, files, expected, reason):
  g.validate(data, root, check_files=False)
  combined = {**g.outputs(data), **files}
  # Every physical artifact has its own optimistic precondition, including originals.
  for name in combined:
    if name not in expected:
      path = g.safe_path(root, name)
      g.require(not path.exists(), f'Destino já existe: {name}')
      expected[name] = None
  return g.commit(root, combined, reason, expected)


def import_documents(root, write=False):
  expected = g.snapshots(root)
  data = g.read_tree(root)
  g.validate(data, root)
  incoming = root / 'inbox'
  g.require(not (root / 'source').is_dir() or incoming.exists(), 'Pasta antiga source/; migre com python3 scripts/migrate_directories.py --arvore <pasta>')
  g.require(incoming.is_dir() and not incoming.is_symlink(), 'Pasta inbox/ inexistente ou simbólica')
  # Check all physical source hashes, including old catalogs without sha256.
  known = {}
  for source in data['fontes']:
    if source.get('caminho'):
      original = g.safe_path(root, source['caminho'])
      if original.stat().st_size <= MAX_BYTES:
        known.setdefault(g.digest(original.read_bytes()), source)
  next_id = max([int(s['id'][1:]) for s in data['fontes'] if re.fullmatch(r'f\d+', s['id'])] or [0]) + 1
  ledger_path = root / 'data/documentos.json'
  ledger_before = ledger_path.read_bytes() if ledger_path.exists() else None
  ledger = json.loads(ledger_before) if ledger_before else {'versao': 1, 'entradas': []}
  artifacts, summary = {}, []
  seen = {(e['entrada'], e.get('sha256'), e['estado']) for e in ledger['entradas']}
  for path in sorted(incoming.rglob('*')):
    if path.name == '.gitkeep' or g.partial_upload(path.name):
      continue
    name = str(path.relative_to(root))
    if path.is_symlink() or any(p.is_symlink() for p in path.parents if p != root.parent):
      summary.append({'entrada': name, 'estado': 'pendente', 'motivo': 'link simbólico não importado'})
      continue
    if path.is_dir():
      continue
    g.safe_path(root, name)
    if path.stat().st_size > MAX_BYTES:
      summary.append({'entrada': name, 'estado': 'pendente', 'motivo': 'arquivo excede limite de 100 MiB'})
      continue
    content = path.read_bytes()
    sha = g.digest(content)
    existing = known.get(sha)
    kind = file_type(path, content)
    if existing:
      entry = {'entrada': name, 'nome_entrada': path.name, 'sha256': sha, 'estado': 'duplicata_preservada', 'fonte': existing['id'], 'caminho_final': existing['caminho']}
      # Duplicate input is kept; no automatic deletion just for matching a filename/hash.
    elif kind:
      sid = f'f{next_id:03d}'
      next_id += 1
      target = f'sources/{sid}/original{path.suffix.lower()}'
      g.require(not (root / target).exists(), f'Destino já existe: {target}')
      source = {'id': sid, 'tipo': kind, 'titulo': path.name, 'procedencia': 'Arquivo fornecido pelo usuário em inbox/; conteúdo genealógico ainda não identificado.',
        'caminho': target, 'caminho_entrada': name, 'nome_entrada': path.name, 'sha256': sha, 'tamanho_bytes': len(content), 'estado_analise': 'pendente_leitura'}
      data['fontes'].append(source)
      known[sha] = source
      artifacts[target] = content
      artifacts[name] = None
      expected[target], expected[name] = None, content
      entry = {'entrada': name, 'nome_entrada': path.name, 'sha256': sha, 'estado': 'catalogado', 'fonte': sid, 'caminho_final': target}
    else:
      entry = {'entrada': name, 'nome_entrada': path.name, 'sha256': sha, 'estado': 'pendente_identificacao', 'motivo': 'formato não suportado ou assinatura incompatível; mantido em inbox/'}
    summary.append(entry)
    key = (name, sha, entry['estado'])
    if key not in seen:
      ledger['entradas'].append({**entry, 'data': now()})
      seen.add(key)
  # Pending symlinks/oversized files are also recorded without reading their content.
  for entry in summary:
    if entry['estado'] == 'pendente' and (entry['entrada'], None, entry['estado']) not in seen:
      ledger['entradas'].append({**entry, 'data': now()})
      seen.add((entry['entrada'], None, entry['estado']))
  print(json.dumps(summary, ensure_ascii=False, indent=2))
  serialized = g.encode(ledger)
  if serialized != ledger_before:
    artifacts['data/documentos.json'] = serialized
    expected['data/documentos.json'] = ledger_before
  if not write:
    print('Simulação: nenhum arquivo movido ou catalogado.')
    return summary
  if not artifacts:
    print('Nenhuma entrada nova; nenhuma revisão criada.')
    return summary
  # Originals are copied into snapshots first; catalog and source removal share one journal.
  revision = commit_artifacts(root, data, artifacts, expected, 'Importação documental preservando originais e IDs por conteúdo')
  print('Revisão:', revision)
  return summary


def run_tool(command, timeout=120):
  env = {**os.environ, 'LC_ALL': 'C'}
  result = subprocess.run(command, capture_output=True, timeout=timeout, env=env)
  if result.returncode:
    raise ValueError(f'{command[0]} retornou {result.returncode}: {result.stderr.decode(errors="replace")[-3000:]}')
  return result.stdout


def selected_pages(value, total, maximum=20):
  if value is None:
    return list(range(1, min(total, 3) + 1))
  result = set()
  for part in value.split(','):
    g.require(re.fullmatch(r'\d+(?:-\d+)?', part) is not None, 'Páginas devem ter formato 1,3-5')
    ends = [int(n) for n in part.split('-')]
    start, end = ends[0], ends[-1]
    g.require(1 <= start <= end <= total and end - start < maximum, f'Página fora do documento ou intervalo maior que {maximum} páginas')
    result.update(range(start, end + 1))
  g.require(0 < len(result) <= maximum, f'Selecione entre 1 e {maximum} páginas por execução')
  return sorted(result)


def process_pdf(root, sid, pages=None, manuscript=False, write=False, redo=False):
  expected = g.snapshots(root)
  data = g.read_tree(root)
  g.validate(data, root)
  source = next((s for s in data['fontes'] if s['id'] == sid), None)
  g.require(source is not None and source.get('caminho'), 'Fonte não encontrada ou sem arquivo local')
  original = g.safe_path(root, source['caminho'])
  content = original.read_bytes()
  kind = file_type(original, content)
  # Photos and scans arrive as images: ocrmypdf wraps them in a temporary PDF, the original stays untouched.
  image = kind == 'imagem_documental' and original.suffix.lower() in OCR_IMAGES
  g.require(len(content) <= MAX_BYTES and (kind == 'documento_pdf' or image), 'Fonte deve ser PDF ou imagem PNG, JPEG ou TIFF válida de até 100 MiB')
  for tool in ('pdfinfo', 'pdftotext', 'pdftoppm', *(('ocrmypdf', 'tesseract') if image else ())):
    g.require(shutil.which(tool), f'{tool} ausente; execute npm run setup')
  try:
    if image:
      total_pages = 1
    else:
      info = run_tool(['pdfinfo', str(original)]).decode(errors='replace')
      total = re.search(r'^Pages:\s+(\d+)', info, re.M)
      g.require(total, 'Não foi possível obter o total de páginas')
      total_pages = int(total.group(1))
  except (ValueError, OSError, subprocess.SubprocessError) as exc:
    if write:
      path = f'sources/{sid}/processing/falha-{uuid.uuid4().hex}/manifesto.json'
      failure = {'fonte': sid, 'data': now(), 'estado': 'falhou', 'etapa': 'pdfinfo', 'original_sha256': g.digest(content), 'erro': str(exc), 'revisao_visual': 'pendente', 'arquivos': []}
      source['processamento_documental'] = {'estado': 'falhou', 'manifesto': path, 'revisao_visual': 'pendente'}
      artifacts = {path: g.encode(failure), source['caminho']: content}
      expected[source['caminho']] = content
      print('Revisão:', commit_artifacts(root, data, artifacts, expected, 'Falha de leitura PDF ' + sid))
    raise

  selected = selected_pages(pages, total_pages)
  config = {'original_sha256': g.digest(content), 'paginas': selected, 'manuscrito': manuscript, 'dpi': 150, 'idioma': 'por', 'versao_pipeline': 1,
    **({'formato_original': 'imagem'} if image else {})}
  signature = g.digest(g.encode(config))
  prior = source.get('processamento_documental', {})
  if not redo and prior.get('assinatura') == signature and prior.get('estado') == 'processado_nao_revisado':
    manifest_path = g.safe_path(root, prior['manifesto'])
    prior_manifest = g.load(manifest_path)
    if all(g.safe_path(root, a['caminho']).is_file() and g.digest(g.safe_path(root, a['caminho']).read_bytes()) == a['sha256'] for a in prior_manifest['arquivos']):
      print('Processamento idêntico já existe; arquivos conferidos. Nenhuma alteração.')
      return prior_manifest
  if not write:
    print(json.dumps({'fonte': sid, 'total_paginas': total_pages, **config, 'acao': 'extrair texto, avaliar OCR e renderizar páginas; revisão visual pendente'}, ensure_ascii=False, indent=2))
    print('Simulação: nenhum derivado gerado no acervo.')
    return config
  run_id = signature[:12] + '-' + uuid.uuid4().hex[:8]
  prefix = f'sources/{sid}/processing/{run_id}'
  manifest = {'fonte': sid, 'data': now(), 'assinatura': signature, **config, 'total_paginas': total_pages, 'estado': 'processado_nao_revisado', 'revisao_visual': 'pendente', 'ferramentas': {}, 'paginas_processadas': [], 'arquivos': [], 'limitacoes': ['Texto extraído/OCR não é transcrição revisada nem prova automática de identidade ou parentesco.', 'Renderizações são da página original; não são recortes de relações revisados.']}
  artifacts = {}
  with tempfile.TemporaryDirectory(prefix='aidams-pdf-') as temp:
    work = Path(temp)
    try:
      for tool, flag in [('pdftotext', '-v'), ('pdftoppm', '-v'), ('pdfinfo', '-v')]:
        result = subprocess.run([tool, flag], capture_output=True, timeout=15)
        manifest['ferramentas'][tool] = (result.stdout or result.stderr).decode(errors='replace').splitlines()[0]
      readable = original
      if image:
        g.require(manuscript or 'por' in run_tool(['tesseract', '--list-langs']).decode().splitlines(), 'OCR português ausente; execute npm run setup')
        # Without OCR (manuscript), --tesseract-timeout 0 only wraps the image so it can be rendered like a page.
        readable = work / 'imagem.pdf'
        manifest['ferramentas']['ocrmypdf'] = run_tool(['ocrmypdf', '--version'], 15).decode().strip()
        run_tool(['ocrmypdf', '-l', 'por', '--image-dpi', '300', '--output-type', 'pdf', *(['--tesseract-timeout', '0'] if manuscript else []), str(original), str(readable)], timeout=600)
        manifest['limitacoes'].append('Original em imagem: a página foi envolvida em um PDF temporário apenas para OCR e renderização; o arquivo original não mudou.')
      texts = {}
      for page in selected:
        # An image has no text layer of its own; whatever ocrmypdf recognized belongs to the OCR result.
        text = '' if image else run_tool(['pdftotext', '-f', str(page), '-l', str(page), '-layout', str(original), '-']).decode(errors='replace')
        texts[page] = text
      sparse = [page for page, text in texts.items() if len(''.join(c for c in text if c.isalnum())) < 20]
      searchable = None
      if image and not manuscript:
        manifest['ferramentas']['tesseract'] = run_tool(['tesseract', '--version'], 15).decode().splitlines()[0]
        searchable = readable
        artifacts[f'{prefix}/pesquisavel.pdf'] = searchable.read_bytes()
      elif sparse and not manuscript:
        g.require(shutil.which('ocrmypdf') and shutil.which('tesseract'), 'OCR necessário, mas ferramentas ausentes; execute npm run setup')
        langs = run_tool(['tesseract', '--list-langs']).decode().splitlines()
        g.require('por' in langs, 'OCR português ausente; execute npm run setup')
        manifest['ferramentas']['ocrmypdf'] = run_tool(['ocrmypdf', '--version'], 15).decode().strip()
        manifest['ferramentas']['tesseract'] = run_tool(['tesseract', '--version'], 15).decode().splitlines()[0]
        searchable = work / 'pesquisavel.pdf'
        run_tool(['ocrmypdf', '-l', 'por', '--pages', ','.join(map(str, sparse)), '--skip-text', '--rotate-pages', '--deskew', '--output-type', 'pdf', str(original), str(searchable)], timeout=600)
        artifacts[f'{prefix}/pesquisavel.pdf'] = searchable.read_bytes()
      for page in selected:
        original_text = texts[page]
        text = run_tool(['pdftotext', '-f', str(page), '-l', str(page), '-layout', str(searchable), '-']).decode(errors='replace') if searchable and page in sparse else original_text
        basename = f'pagina-{page:04d}'
        artifacts[f'{prefix}/{basename}.original.txt'] = original_text.encode()
        artifacts[f'{prefix}/{basename}.txt'] = text.encode()
        run_tool(['pdftoppm', '-f', str(page), '-l', str(page), '-r', '150', '-singlefile', '-png', str(readable), str(work / basename)])
        artifacts[f'{prefix}/{basename}.png'] = (work / (basename + '.png')).read_bytes()
        manifest['paginas_processadas'].append({'pagina_pdf': page, 'metodo': 'ocr' if searchable and page in sparse else 'texto_existente' if page not in sparse else 'analise_visual_necessaria', 'caracteres_texto': len(text.strip()), 'estado': 'pendente_revisao_visual'})
      if manuscript:
        manifest['limitacoes'].append('Modo manuscrito: OCR não executado; leitura visual/HTR requer revisão e eventual autorização externa.')
    except (ValueError, OSError, subprocess.SubprocessError) as exc:
      manifest['estado'] = 'falhou'
      manifest['erro'] = str(exc)
  g.require(original.read_bytes() == content, 'Original mudou durante processamento; resultados não foram catalogados')
  manifest['arquivos'] = [{'caminho': name, 'sha256': g.digest(value)} for name, value in artifacts.items()]
  path = f'{prefix}/manifesto.json'
  artifacts[path] = g.encode(manifest)
  # Verify the input again under the commit lock; unchanged bytes aren't rewritten.
  artifacts[source['caminho']] = content
  expected[source['caminho']] = content
  source['processamento_documental'] = {'assinatura': signature, 'estado': manifest['estado'], 'manifesto': path, 'revisao_visual': 'pendente'}
  revision = commit_artifacts(root, data, artifacts, expected, 'Processamento documental ' + sid + ': ' + manifest['estado'])
  print('Revisão:', revision)
  print('Manifesto:', path)
  print('Estado:', manifest['estado'])
  g.require(manifest['estado'] != 'falhou', 'Processamento falhou; erro e derivados parciais registrados no manifesto')
  return manifest


def register_collection(root, file, write=False):
  content = file.read_bytes()
  capture = json.loads(content)
  g.require(capture.get('versao') == 1 and capture.get('portal') in ('familysearch', 'civil-registry'), 'Formato de coleta inválido')
  g.require(capture.get('estado') in ('completa_no_escopo', 'incompleta', 'sessao_expirada') and capture.get('consultado_em'), 'Coleta sem estado/data')
  g.require(isinstance(capture.get('paginas'), list) and isinstance(capture.get('detalhes'), list) and isinstance(capture.get('erros'), list), 'Coleta sem páginas/detalhes/erros')
  g.require(capture['estado'] != 'completa_no_escopo' or not capture['erros'], 'Coleta com erros não pode ser completa')
  host = 'www.familysearch.org' if capture['portal'] == 'familysearch' else 'www.registrocivil.org.br'
  def check(value):
    if isinstance(value, dict):
      for k, v in value.items():
        if k == 'url' and v is not None:
          u = urlparse(v)
          g.require(u.scheme == 'https' and u.hostname == host and not u.query and not u.fragment and not u.username, 'URL da coleta fora do portal ou com parâmetros não permitidos')
        else:
          check(v)
    elif isinstance(value, list):
      for item in value:
        check(item)
  check(capture)
  expected = g.snapshots(root)
  data = g.read_tree(root)
  g.validate(data, root)
  sha = g.digest(content)
  existing = next((s for s in data['fontes'] if s.get('sha256') == sha), None)
  if existing:
    print('Coleta já catalogada:', existing['id'])
    return existing
  sid = 'f%03d' % (max([int(s['id'][1:]) for s in data['fontes'] if re.fullmatch(r'f\d+', s['id'])] or [0]) + 1)
  target = f'sources/{sid}/coleta.json'
  g.require(not (root / target).exists(), 'Destino da coleta já existe')
  source = {'id': sid, 'tipo': 'consulta_online_' + capture['portal'].replace('-', '_'), 'titulo': 'Coleta ' + capture['portal'] + ' — ' + capture['consultado_em'], 'caminho': target, 'sha256': sha, 'procedencia': 'Coletor de navegação somente leitura; sessão autenticada fornecida pelo usuário.', 'estado_analise': 'capturado_nao_revisado', 'cobertura': capture.get('cobertura', {}), 'estado_coleta': capture['estado'], 'observacao': 'Captura não confirma identidades ou parentescos e não altera a conciliação automaticamente.'}
  data['fontes'].append(source)
  # Preserve the capture even when a changed interface cannot be interpreted.
  if any(p.get('estado') in (None, 'lida') and (p.get('texto') or p.get('text') or p.get('linhas') or p.get('rows')) for p in capture['paginas'] + capture['detalhes']):
    from investigacao import observations_from_capture
    try:
      data = observations_from_capture(data, root, sid, raw=content)
      source['extracao_observacoes'] = {'estado': 'extraido_nao_revisado', 'total': sum(o['fonte'] == sid for o in data.get('observacoes', []))}
    except (ValueError, KeyError, TypeError) as exc:
      source['extracao_observacoes'] = {'estado': 'pendente', 'motivo': str(exc)}
  else:
    source['extracao_observacoes'] = {'estado': 'sem_conteudo_utilizavel', 'total': 0}
  data['fontes'][-1] = source
  print(json.dumps(source, ensure_ascii=False, indent=2))
  if write:
    expected[target] = None
    print('Revisão:', commit_artifacts(root, data, {target: content}, expected, 'Catalogação de coleta somente leitura ' + sid))
  else:
    print('Simulação: coleta não catalogada.')
  return source


def needs_private_python():
  return python_env.PYTHON.is_file() and Path(sys.prefix).resolve() != python_env.ENV.resolve()


def main(argv=None):
  parser = argparse.ArgumentParser(description=__doc__)
  parser.add_argument('--arvore', required=True, type=Path)
  sub = parser.add_subparsers(dest='command', required=True)
  capture = sub.add_parser('coleta')
  capture.add_argument('--arquivo', type=Path, required=True)
  capture.add_argument('--gravar', action='store_true')
  imp = sub.add_parser('importar')
  imp.add_argument('--gravar', action='store_true')
  pdf = sub.add_parser('pdf')
  pdf.add_argument('--fonte', required=True)
  pdf.add_argument('--paginas')
  pdf.add_argument('--manuscrito', action='store_true')
  pdf.add_argument('--refazer', action='store_true')
  pdf.add_argument('--gravar', action='store_true')
  audio = sub.add_parser('audio')
  audio.add_argument('--fonte', required=True)
  audio.add_argument('--modelo', choices=['tiny', 'base', 'small', 'medium', 'large-v3'], default='base')
  audio.add_argument('--idioma', choices=['pt', 'en', 'es', 'it', 'de', 'fr'], default='pt')
  audio.add_argument('--refazer', action='store_true')
  audio.add_argument('--gravar', action='store_true')
  batch = sub.add_parser('lote')
  batch.add_argument('--fontes', help='IDs separados por vírgula; sem este argumento seleciona todos os PDFs locais')
  batch.add_argument('--paginas', default='todas')
  batch.add_argument('--limite-paginas', type=int, default=20)
  batch.add_argument('--manuscrito', action='store_true')
  batch.add_argument('--refazer', action='store_true')
  batch.add_argument('--gravar', action='store_true')
  args = parser.parse_args(argv)
  if args.command == 'audio' and needs_private_python():
    # The transcription engine lives in .venv; `npm run documentos -- ... audio` starts with the system Python.
    os.execv(str(python_env.PYTHON), [str(python_env.PYTHON), str(Path(__file__).resolve()), *(sys.argv[1:] if argv is None else argv)])
  try:
    root = args.arvore.resolve()
    g.require(not (root / '.history/PENDENTE').exists(), 'Revisão interrompida; use genealogia recuperar antes')
    if args.command == 'lote':
      from lotes_documentais import process_batch
      result = process_batch(root, args.fontes.split(',') if args.fontes else None, args.paginas, args.manuscrito, args.gravar, args.limite_paginas, args.refazer)
      print(g.encode(result).decode(), end='')
      return 1 if any(s['falhas'] for s in result['fontes']) else 0
    if args.command == 'audio':
      from audio_documents import process_audio
      process_audio(root, args.fonte, args.modelo, args.idioma, args.gravar, args.refazer)
    elif args.command == 'coleta':
      register_collection(root, args.arquivo, args.gravar)
    elif args.command == 'importar':
      import_documents(root, args.gravar)
    else:
      process_pdf(root, args.fonte, args.paginas, args.manuscrito, args.gravar, args.refazer)
    return 0
  except KeyboardInterrupt:
    print('\nProcessamento interrompido. Páginas já catalogadas podem ser retomadas repetindo o lote.', file=sys.stderr)
    return 130
  except (ValueError, KeyError, OSError, TypeError, subprocess.SubprocessError) as exc:
    print(f'Erro: {exc}', file=sys.stderr)
    return 1


if __name__ == '__main__':
  sys.exit(main())
