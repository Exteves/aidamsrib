"""Transcrição local, auditável e não revisada; nenhum nome vira pessoa automaticamente."""
from importlib.metadata import version
import math
import hashlib
from pathlib import Path
import uuid

import genealogia as g
import documentos as d

MODELS = ('tiny', 'base', 'small', 'medium', 'large-v3')


def transcribe(path, model, language):
  try:
    from faster_whisper import WhisperModel
    from faster_whisper.utils import download_model
  except ImportError as exc:
    raise ValueError('Dependências de áudio ausentes; execute npm run setup:audio') from exc
  model_path = Path(download_model(model, local_files_only=True))
  model_hashes = {}
  for file in sorted(model_path.iterdir()):
    if file.is_file():
      with file.open('rb') as stream:
        model_hashes[file.name] = hashlib.file_digest(stream, 'sha256').hexdigest()
  engine = WhisperModel(str(model_path), device='cpu', compute_type='int8', local_files_only=True)
  segments, info = engine.transcribe(str(path), language=language, beam_size=5, vad_filter=True, condition_on_previous_text=False)
  rows = []
  for segment in segments:
    start, end = float(segment.start), float(segment.end)
    g.require(math.isfinite(start) and math.isfinite(end) and 0 <= start <= end, 'Tempo de segmento inválido')
    rows.append({'inicio': start, 'fim': end, 'texto': segment.text.strip()})
  return rows, {'duracao_segundos': info.duration, 'idioma': info.language, 'motor': 'faster-whisper', 'modelo_arquivos_sha256': model_hashes,
    'versoes': {name: version(name) for name in ('faster-whisper', 'ctranslate2', 'av')}}


def process_audio(root, sid, model='base', language='pt', write=False, redo=False):
  expected = g.snapshots(root)
  data = g.read_tree(root)
  g.validate(data, root)
  source = next((s for s in data['fontes'] if s['id'] == sid), None)
  g.require(source and source.get('caminho'), 'Fonte não encontrada ou sem arquivo')
  original = g.safe_path(root, source['caminho'])
  g.require(original.stat().st_size <= d.MAX_BYTES, 'Áudio excede limite de 100 MiB')
  content = original.read_bytes()
  g.require(d.file_type(original, content) == 'audio_documental', 'Formato de áudio não reconhecido')
  g.require(model in MODELS and language in ('pt', 'en', 'es', 'it', 'de', 'fr'), 'Modelo ou idioma não suportado')
  config = {'original_sha256': g.digest(content), 'modelo': model, 'idioma': language, 'device': 'cpu',
    'compute_type': 'int8', 'beam_size': 5, 'vad_filter': True, 'condition_on_previous_text': False, 'versao_pipeline': 1}
  signature = g.digest(g.encode(config))
  prior = source.get('processamento_audio', {})
  if not redo and prior.get('assinatura') == signature and prior.get('estado') == 'processado_nao_revisado':
    try:
      manifest = g.load(g.safe_path(root, prior['manifesto']))
      if manifest['fonte'] == sid and manifest['original_sha256'] == config['original_sha256'] and manifest['arquivos'] and all(g.digest(g.safe_path(root, a['caminho']).read_bytes()) == a['sha256'] for a in manifest['arquivos']):
        print('Transcrição já existente; hashes conferidos. Use --refazer para nova execução.')
        return manifest
    except (OSError, ValueError, KeyError):
      pass
  if not write:
    print(g.encode({'fonte': sid, **config, 'acao': 'Transcrever localmente; modelo deve estar preparado; revisão auditiva pendente.'}).decode())
    return config
  prefix = f'sources/{sid}/audio/{signature[:12]}-{uuid.uuid4().hex[:8]}'
  manifest = {'fonte': sid, 'assinatura': signature, 'data': d.now(), **config,
    'estado': 'processado_nao_revisado', 'revisao_auditiva': 'pendente', 'arquivos': [],
    'limitacoes': ['Transcrição automática pode omitir ou inventar palavras, especialmente nomes próprios.',
      'Sem identificação de falantes. Silêncio detectado pelo VAD pode omitir fala; conferir o áudio completo.',
      'Não comprova identidade ou parentesco; não altera pessoas, relações ou afirmações.']}
  artifacts = {}
  try:
    rows, metadata = transcribe(original, model, language)
    manifest.update(metadata)
    manifest['segmentos'] = len(rows)
    manifest['cobertura'] = 'Arquivo completo submetido ao motor; silêncio filtrado por VAD, sem conferência auditiva.'
    payload = {'fonte': sid, 'original_sha256': config['original_sha256'], 'revisao_auditiva': 'pendente', 'segmentos': rows}
    artifacts[f'{prefix}/segments.json'] = g.encode(payload)
    text = '\n'.join(f"[{s['inicio']:.3f}–{s['fim']:.3f} s] {s['texto']}" for s in rows)
    artifacts[f'{prefix}/transcript.txt'] = (text + '\n').encode()
    manifest['transcricao'] = f'{prefix}/transcript.txt'
    manifest['segmentos_arquivo'] = f'{prefix}/segments.json'
  except Exception as exc:
    manifest['estado'] = 'falhou'
    manifest['erro'] = f'{type(exc).__name__}: {exc}'
  g.require(original.read_bytes() == content, 'Original mudou durante a transcrição; execução não catalogada')
  manifest['arquivos'] = [{'caminho': name, 'sha256': g.digest(value)} for name, value in artifacts.items()]
  path = f'{prefix}/manifest.json'
  artifacts[path] = g.encode(manifest)
  artifacts[source['caminho']] = content
  expected[source['caminho']] = content
  source['processamento_audio'] = {'assinatura': signature, 'estado': manifest['estado'], 'manifesto': path, 'revisao_auditiva': 'pendente'}
  print('Revisão:', d.commit_artifacts(root, data, artifacts, expected, 'Transcrição automática local ' + sid))
  print('Manifesto:', path)
  g.require(manifest['estado'] != 'falhou', 'Transcrição falhou; consulte o manifesto. Prepare dependências e modelo com npm run setup:audio.')
  return manifest
