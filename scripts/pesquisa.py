#!/usr/bin/env python3
"""Fila de investigação e revisão documental por afirmação, com histórico local."""
import argparse
import copy
from datetime import datetime
from pathlib import Path
import re
import sys
from urllib.parse import urlsplit

# Imported lazily by genealogia.validate to avoid a circular dependency at startup.
import genealogia as g

COLLECTIONS = ('tarefas', 'afirmacoes')


def resolve(data, target):
  g.require(isinstance(target, dict) and target.get('colecao') in ('pessoas', 'relacoes', 'eventos'), 'Alvo deve identificar pessoa, relação ou evento')
  record = next((r for r in data.get(target['colecao'], []) if r['id'] == target.get('id')), None)
  g.require(record is not None, 'Alvo inexistente')
  pointer = target.get('campo')
  g.require(isinstance(pointer, str) and (pointer == '' or pointer.startswith('/')), 'Campo deve ser JSON Pointer relativo ao registro')
  value = record
  for token in pointer.split('/')[1:] if pointer else []:
    g.require(not re.search(r'~(?![01])', token), 'Escape JSON Pointer inválido')
    token = token.replace('~1', '/').replace('~0', '~')
    try:
      value = value[int(token)] if isinstance(value, list) and token.isdigit() else value[token]
    except (KeyError, IndexError, TypeError):
      raise ValueError('Campo do alvo inexistente: ' + pointer) from None
  return value


def text(value, label):
  g.require(isinstance(value, str) and value.strip(), label + ': texto obrigatório')


def refs(values, available, label):
  g.require(isinstance(values, list) and len(values) == len(set(values)) and all(v in available for v in values), label + ': IDs inválidos')


def iso(value, label):
  text(value, label)
  try:
    datetime.fromisoformat(value.replace('Z', '+00:00'))
  except ValueError:
    raise ValueError(label + ': data ISO inválida') from None


def validate_destinations(destinations):
  g.require(isinstance(destinations, list), 'Destinos deve ser array')
  for destination in destinations:
    g.require(isinstance(destination, dict), 'Destino deve ser objeto')
    for field in ('plataforma', 'caminho', 'objetivo'):
      text(destination.get(field), 'Destino/' + field)
    g.require(destination.get('canal') in ('online', 'local', 'instituicao'), 'Canal do destino inválido')
    if 'url' in destination:
      url = destination['url']
      text(url, 'URL do destino')
      g.require(not re.search(r'[\s\\\x00-\x1f\x7f]', url), 'URL do destino inválida')
      parsed = urlsplit(url)
      local = url.startswith('/') and not url.startswith('//')
      remote = parsed.scheme == 'https' and bool(parsed.hostname) and not parsed.username and not parsed.password
      g.require(local or remote, 'URL do destino deve ser HTTPS ou caminho local absoluto')


def validate(data, root, check_files=True):
  people = {p['id'] for p in data['pessoas']}
  sources = {s['id']: s for s in data['fontes']}
  conflicts = {d['id'] for d in data.get('conciliacao', {}).get('divergencias', [])}
  crops_path = root / 'data/recortes.json'
  crops = g.index(g.load(crops_path), 'recortes') if crops_path.exists() else {}
  for task in g.index(data.get('tarefas', []), 'tarefas').values():
    text(task.get('pergunta'), 'Pergunta')
    text(task.get('proximo_passo'), 'Próximo passo')
    refs(task.get('pessoas'), people, 'Pessoas da tarefa')
    refs(task.get('fontes'), sources, 'Fontes da tarefa')
    if 'documentos_alvo' in task:
      g.require(isinstance(task['documentos_alvo'], list), 'Documentos alvo deve ser array')
      for target in task['documentos_alvo']:
        g.require(target.get('tipo') in ('nascimento', 'casamento', 'obito'), 'Tipo de documento alvo inválido')
        refs(target.get('pessoas'), people, 'Titulares do documento alvo')
        g.require(target['pessoas'], 'Documento alvo exige titulares')
    g.require(task.get('estado') in ('aberta', 'em_andamento', 'bloqueada', 'concluida', 'cancelada'), 'Estado da tarefa inválido')
    g.require(task.get('prioridade') in ('alta', 'media', 'baixa'), 'Prioridade inválida')
    if task.get('divergencia'):
      g.require(task['divergencia'] in conflicts, 'Divergência da tarefa inexistente')
    for field in ('acervo', 'periodo'):
      text(task.get(field), field)
    if 'destinos' in task:
      validate_destinations(task['destinos'])
    if 'planejamento' in task:
      from planejamento import validate as validate_planning
      validate_planning(task['planejamento'], data)
    g.require(isinstance(task.get('buscas'), list), 'Buscas deve ser array')
    search_ids = set()
    for search in task['buscas']:
      text(search.get('id'), 'ID da busca')
      g.require(search['id'] not in search_ids, 'Busca duplicada')
      search_ids.add(search['id'])
      for field in ('acervo', 'periodo', 'consulta', 'cobertura', 'resultado', 'proximo_passo'):
        text(search.get(field), 'Busca/' + field)
      iso(search.get('data'), 'Data da busca')
      refs(search.get('fontes'), sources, 'Fontes da busca')
      if search.get('url'):
        g.require(search['url'].startswith('https://') and '@' not in search['url'].split('/')[2], 'URL da busca inválida')
    if task['estado'] in ('concluida', 'cancelada'):
      text(task.get('conclusao'), 'Conclusão da tarefa')
  for claim in g.index(data.get('afirmacoes', []), 'afirmacoes').values():
    value = resolve(data, claim.get('alvo'))
    g.require(claim.get('evidencia') in g.EVIDENCIAS, 'Evidência da afirmação inválida')
    g.require(claim.get('estado') in ('pendente', 'em_revisao', 'revisada', 'inconclusiva'), 'Estado da revisão inválido')
    g.require(isinstance(claim.get('citacoes'), list) and claim['citacoes'], 'Afirmação exige citações')
    g.require(isinstance(claim.get('valor_sha256'), str) and re.fullmatch('[a-f0-9]{64}', claim['valor_sha256']), 'Hash da afirmação inválido')
    reviewed = claim['estado'] == 'revisada'
    if reviewed:
      if isinstance(value, dict) and value.get('estado') in g.EVIDENCIAS:
        g.require(claim['evidencia'] == value['estado'], 'Grau de evidência diverge do alvo revisado')
      g.require(claim['valor_sha256'] == g.digest(g.encode(value)), 'Afirmação revisada desatualizada; reabra a revisão')
    cited = {ref if isinstance(ref, str) else ref['id'] for ref in value.get('fontes', [])} if isinstance(value, dict) else set()
    g.require(len({(c.get('fonte'), c.get('pagina_pdf'), c.get('localizador')) for c in claim['citacoes']}) == len(claim['citacoes']), 'Citação repetida na afirmação')
    for citation in claim['citacoes']:
      sid = citation.get('fonte')
      g.require(sid in sources, 'Fonte da citação inexistente')
      if reviewed:
        g.require(sid in cited, 'Fonte revisada deve estar citada na afirmação alvo')
      visual = citation.get('revisao_visual', {})
      g.require(visual.get('estado') in ('pendente', 'conferida', 'nao_aplicavel'), 'Revisão visual inválida')
      if citation.get('pagina_pdf') is not None:
        g.require(type(citation['pagina_pdf']) is int and citation['pagina_pdf'] >= 1, 'Página deve começar em 1')
      g.require(isinstance(citation.get('recortes', []), list), 'Recortes deve ser array')
      for crop_id in citation.get('recortes', []):
        g.require(crop_id in crops and crops[crop_id].get('fonte') == sid, 'Recorte não corresponde à fonte')
        crop = crops[crop_id]
        g.require(citation.get('pagina_pdf') == crop.get('pagina_pdf'), 'Página do recorte divergente')
        if claim['alvo']['colecao'] == 'relacoes':
          g.require(claim['alvo']['id'] in crop.get('relacoes', []), 'Recorte não sustenta a relação alvo')
        if visual.get('estado') == 'conferida':
          g.require(crop.get('estado') == 'revisado' and crop.get('sha256_original') == visual.get('sha256_original'), 'Recorte precisa estar revisado e corresponder ao original conferido')
        if visual.get('estado') == 'conferida' and check_files:
          path = g.safe_path(root, crop['caminho'])
          g.require(path.is_file() and g.digest(path.read_bytes()) == crop.get('sha256_recorte'), 'Recorte alterado ou ausente')
          if crop.get('imagem_origem'):
            base = g.safe_path(root, crop['imagem_origem'])
            g.require(base.is_file() and g.digest(base.read_bytes()) == crop.get('sha256_imagem_origem'), 'Imagem-base do recorte alterada ou ausente')
      if visual['estado'] == 'conferida':
        for field in ('responsavel', 'metodo'):
          text(visual.get(field), 'Revisão/' + field)
        iso(visual.get('data'), 'Data da revisão')
        text(citation.get('transcricao'), 'Transcrição literal')
        text(citation.get('localizador'), 'Localizador')
        g.require(citation.get('pagina_pdf') is not None or citation.get('imagem'), 'Conferência exige página ou imagem identificada')
        source = sources[sid]
        g.require(source.get('caminho'), 'Conferência exige original local catalogado')
        extension = Path(source['caminho']).suffix.lower()
        if not citation.get('imagem'):
          g.require(extension in ('.pdf', '.png', '.jpg', '.jpeg', '.tif', '.tiff', '.webp'), 'Conferência exige original visual ou imagem identificada')
        if extension == '.pdf':
          g.require(citation.get('pagina_pdf') is not None, 'PDF exige página física identificada')
        if check_files:
          original = g.safe_path(root, source['caminho'])
          g.require(original.is_file() and g.digest(original.read_bytes()) == visual.get('sha256_original'), 'Original mudou desde a revisão visual')
        if citation.get('imagem') and check_files:
          image = g.safe_path(root, citation['imagem'])
          g.require(image.is_file() and g.digest(image.read_bytes()) == visual.get('sha256_imagem'), 'Imagem mudou desde a revisão visual')
        if reviewed and source['caminho'].lower().endswith(('.pdf', '.png', '.jpg', '.jpeg', '.tif', '.tiff')):
          g.require(citation.get('recortes'), 'Revisão documental concluída exige recorte vinculado')
      if visual['estado'] == 'nao_aplicavel':
        text(visual.get('motivo'), 'Motivo para revisão não aplicável')
        if reviewed and claim['evidencia'] == 'documentado':
          g.require(False, 'Afirmação documentada revisada exige conferência visual')
      if reviewed:
        g.require(visual['estado'] in ('conferida', 'nao_aplicavel'), 'Há citação pendente na afirmação revisada')


def documented(data):
  for collection in ('pessoas', 'relacoes', 'eventos'):
    def walk(record, value, pointer):
      if isinstance(value, dict):
        if value.get('estado') == 'documentado' and value.get('fontes'):
          yield {'colecao': collection, 'id': record['id'], 'campo': pointer}, value
        for key, child in value.items():
          if key not in ('fontes', 'identificadores_externos'):
            yield from walk(record, child, pointer + '/' + key.replace('~', '~0').replace('/', '~1'))
      elif isinstance(value, list):
        for i, child in enumerate(value):
          yield from walk(record, child, pointer + '/' + str(i))
    for record in data.get(collection, []):
      if collection == 'eventos' and record.get('origem_registro'):
        continue  # Materialized fields retain the review of their person record.
      yield from walk(record, record, '')


def seed(data):
  result = copy.deepcopy(data)
  result.setdefault('tarefas', [])
  result.setdefault('afirmacoes', [])
  for conflict in result.get('conciliacao', {}).get('divergencias', []):
    if conflict.get('situacao', {}).get('pesquisa') != 'aberta':
      continue
    tid = 't-' + conflict['id']
    if any(t.get('divergencia') == conflict['id'] or t['id'] == tid for t in result['tarefas']):
      continue
    result['tarefas'].append({'id': tid, 'divergencia': conflict['id'], 'pergunta': 'Esclarecer ' + conflict['campo'] + ' de ' + conflict['pessoa'],
      'pessoas': [conflict['pessoa']], 'fontes': list(dict.fromkeys(r if isinstance(r, str) else r['id'] for r in conflict.get('fontes', []))),
      'estado': 'aberta', 'prioridade': 'media', 'acervo': 'A definir conforme evento e jurisdição', 'periodo': 'A delimitar pelas evidências',
      'proximo_passo': conflict.get('proximo_passo') or 'Revisar evidências e delimitar a consulta.', 'buscas': []})
  keys = {(a['alvo']['colecao'], a['alvo']['id'], a['alvo']['campo']) for a in result['afirmacoes']}
  for target, value in documented(result):
    key = (target['colecao'], target['id'], target['campo'])
    if key in keys:
      continue
    citations = []
    for ref in value['fontes']:
      ref = {'id': ref} if isinstance(ref, str) else ref
      citations.append({'fonte': ref['id'], 'localizador': ref.get('localizador', ''), 'pagina_pdf': ref.get('pagina_pdf'),
        'transcricao': None, 'recortes': [], 'revisao_visual': {'estado': 'pendente'}})
    result['afirmacoes'].append({'id': 'a-' + g.digest(g.encode(target))[:16], 'alvo': target, 'valor_sha256': g.digest(g.encode(value)),
      'evidencia': 'documentado', 'estado': 'pendente', 'citacoes': citations})
    keys.add(key)
  return result


def audit(data):
  claims = {(a['alvo']['colecao'], a['alvo']['id'], a['alvo']['campo']): a for a in data.get('afirmacoes', [])}
  pending = []
  for target, value in documented(data):
    claim = claims.get((target['colecao'], target['id'], target['campo']))
    if not claim:
      reason = 'sem_revisao_por_afirmacao'
    elif claim['valor_sha256'] != g.digest(g.encode(value)):
      reason = 'afirmacao_alterada'
    elif claim['estado'] != 'revisada':
      reason = 'conferencia_pendente'
    else:
      continue
    pending.append({'alvo': target, 'motivo': reason, 'afirmacao': claim['id'] if claim else None})
  tasks = data.get('tarefas', [])
  return {'versao': 1, 'tarefas': {state: sum(t['estado'] == state for t in tasks) for state in ('aberta', 'em_andamento', 'bloqueada', 'concluida', 'cancelada')},
    'fila': [{k: t.get(k) for k in ('id', 'pergunta', 'pessoas', 'divergencia', 'prioridade', 'estado', 'acervo', 'periodo', 'proximo_passo')} for t in tasks if t['estado'] not in ('concluida', 'cancelada')],
    'pendencias_documentais': pending, 'limite': 'Auditoria técnica; não realiza leitura visual nem confirma veracidade genealógica.'}


def coverage(data, person=None):
  people = g.index(data['pessoas'], 'pessoas')
  g.require(person is None or person in people, 'Pessoa inexistente na árvore')
  rows = {pid: {'pessoa': pid, 'nome': record['nome']['valor'], 'tarefas': [], 'buscas': []}
    for pid, record in people.items() if person is None or person == pid}
  for task in data.get('tarefas', []):
    for pid in dict.fromkeys(task['pessoas']):
      if pid not in rows:
        continue
      row = rows[pid]
      row['tarefas'].append({'id': task['id'], 'estado': task['estado'], 'pergunta': task['pergunta']})
      for search in task['buscas']:
        row['buscas'].append({**search, 'tarefa': task['id'], 'pessoas_da_tarefa': task['pessoas']})
  return {'pessoas': list(rows.values()), 'sem_buscas_registradas': [pid for pid, row in rows.items() if not row['buscas']],
    'limite': 'As buscas pertencem às tarefas. Confira quais nomes foram consultados em cada busca.'}


def main():
  parser = argparse.ArgumentParser(description=__doc__)
  parser.add_argument('--arvore', type=Path, required=True)
  sub = parser.add_subparsers(dest='command', required=True)
  init = sub.add_parser('iniciar'); init.add_argument('--gravar', action='store_true')
  planning = sub.add_parser('planejar'); planning.add_argument('--gravar', action='store_true')
  queue_parser = sub.add_parser('fila')
  queue_parser.add_argument('--raiz')
  queue_parser.add_argument('--pessoa')
  queue_parser.add_argument('--limite', type=int, default=20)
  sub.add_parser('cobertura', help='Histórico das tarefas por pessoa, incluindo quem ainda não tem tarefas').add_argument('--pessoa')
  sub.add_parser('relatorio')
  args = parser.parse_args()
  try:
    root = args.arvore.resolve()
    g.require(not (root / '.history/PENDENTE').exists(), 'Revisão interrompida; execute recuperar')
    expected = g.snapshots(root)
    data = g.read_tree(root)
    g.validate(data, root)
    if args.command == 'cobertura':
      print(g.encode(coverage(data, args.pessoa)).decode(), end='')
      return 0
    if args.command == 'fila':
      from planejamento import queue
      metadata = root / 'data/arvore.json'
      person_root = args.raiz or (g.load(metadata).get('raiz') if metadata.exists() else None)
      print(g.encode(queue(data, person_root, args.pessoa, args.limite)).decode(), end='')
      return 0
    if args.command in ('iniciar', 'planejar'):
      data = seed(data)
      from planejamento import seed as seed_planning
      data = seed_planning(data)
      g.validate(data, root)
      files = {f'data/{c}.json': g.encode(data[c]) for c in COLLECTIONS}
      changed = any(expected.get(k) != v for k, v in files.items())
      if args.gravar and changed:
        guard = {name: content for name, content in expected.items() if content is not None}
        guard.update(files)
        print('Revisão:', g.commit(root, guard, 'Inicializar tarefas e revisões documentais pendentes', expected))
      else:
        print('Nenhuma alteração.' if not changed else 'Simulação: use --gravar para criar tarefas e revisões pendentes.')
    print(g.encode(audit(data)).decode(), end='')
    return 0
  except (ValueError, OSError, KeyError, TypeError) as exc:
    print(f'Erro: {exc}', file=sys.stderr)
    return 1


if __name__ == '__main__': sys.exit(main())
