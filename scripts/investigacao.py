#!/usr/bin/env python3
"""Menções, observações e eventos de pesquisa; nunca promove identidades ou parentescos."""
import argparse
import calendar
import copy
from datetime import date, datetime
import json
from pathlib import Path
import re
import sys
import unicodedata

import genealogia as g

COLLECTIONS = g.INVESTIGATION_FILES
VERSION = 1


def normalized(value):
  return ' '.join(''.join(c for c in unicodedata.normalize('NFKD', value.casefold()) if not unicodedata.combining(c)).split())


def text(value, label):
  g.require(isinstance(value, str) and value.strip(), label + ': texto obrigatório')


def refs(values, available, label):
  g.require(isinstance(values, list) and all(isinstance(v, str) and v in available for v in values), label + ': referência inexistente')
  g.require(len(values) == len(set(values)), label + ': referência repetida')


def source_ids(value):
  found = set()
  if isinstance(value, dict):
    for ref in value.get('fontes', []):
      found.add(ref if isinstance(ref, str) else ref['id'])
    if isinstance(value.get('fonte'), str):
      found.add(value['fonte'])
    for key, child in value.items():
      if key != 'fontes':
        found.update(source_ids(child))
  elif isinstance(value, list):
    for child in value:
      found.update(source_ids(child))
  return found


def interval(value):
  """Only explicit ISO precision is normalized. Qualifiers are never guessed."""
  literal = value.get('valor') if isinstance(value, dict) else value
  result = {'literal': literal, 'inicio': None, 'fim': None, 'precisao': 'desconhecida'}
  if isinstance(value, dict) and value.get('precisao') == 'aproximada':
    result['precisao'] = 'aproximada'
    return result
  if not isinstance(literal, str):
    return result
  try:
    if re.fullmatch(r'\d{4}', literal):
      year = int(literal)
      result.update(inicio=date(year, 1, 1).isoformat(), fim=date(year, 12, 31).isoformat(), precisao='ano')
    elif re.fullmatch(r'\d{4}-\d{2}', literal):
      year, month = map(int, literal.split('-'))
      result.update(inicio=date(year, month, 1).isoformat(), fim=date(year, month, calendar.monthrange(year, month)[1]).isoformat(), precisao='mes')
    elif re.fullmatch(r'\d{4}-\d{2}-\d{2}', literal):
      day = date.fromisoformat(literal).isoformat()
      result.update(inicio=day, fim=day, precisao='dia')
  except ValueError:
    pass
  return result


def validate_interval(value):
  g.require(isinstance(value, dict), 'Data deve ser objeto com literal e intervalo')
  g.require(value.get('precisao') in ('dia', 'mes', 'ano', 'intervalo', 'aproximada', 'desconhecida'), 'Precisão de data inválida')
  g.require(value.get('literal') is None or isinstance(value['literal'], str), 'Data literal inválida')
  for key in ('inicio', 'fim'):
    bound = value.get(key)
    if bound is not None:
      g.require(isinstance(bound, str) and re.fullmatch(r'\d{4}-\d{2}-\d{2}', bound), 'Limite temporal deve ser uma data ISO completa')
      date.fromisoformat(bound)
  g.require(not value.get('inicio') or not value.get('fim') or value['inicio'] <= value['fim'], 'Intervalo temporal invertido')


def locator(value):
  g.require(isinstance(value, dict) and value, 'Localizador obrigatório')
  if value.get('pagina_pdf') is not None:
    g.require(type(value['pagina_pdf']) is int and value['pagina_pdf'] > 0, 'Página física começa em 1')
  if value.get('json_pointer') is not None:
    g.require(isinstance(value['json_pointer'], str) and value['json_pointer'].startswith('/'), 'Localizador JSON Pointer inválido')
  g.require(any(value.get(k) for k in ('pagina_pdf', 'json_pointer', 'descricao', 'imagem', 'termo', 'folha')), 'Localizador sem referência utilizável')


def validate(data, root, check_files=True):
  people = g.index(data['pessoas'], 'pessoas')
  sources = g.index(data['fontes'], 'fontes')
  records = {c: g.index(data.get(c, []), c) for c in COLLECTIONS}
  mentions, observations, events, places, dependencies = (records[c] for c in COLLECTIONS)
  for collection, rows in records.items():
    for row in rows.values():
      g.require(row.get('versao') == VERSION, collection + ': versão não suportada')
      refs(row.get('fontes'), sources, collection + '/fontes')
      g.require(row['fontes'], collection + ': fontes obrigatórias')
  for mention in mentions.values():
    text(mention.get('nome_original'), 'Nome da menção')
    g.require(mention.get('fonte') in sources and mention['fonte'] in mention['fontes'], 'Fonte da menção inválida')
    locator(mention.get('localizador'))
    text(mention.get('trecho'), 'Trecho literal da menção')
    g.require(isinstance(mention.get('variantes', []), list) and all(isinstance(v, str) and v.strip() for v in mention.get('variantes', [])), 'Variantes da menção inválidas')
    if mention.get('data') is not None:
      validate_interval(mention['data'])
    if mention.get('lugar') is not None:
      g.require(mention['lugar'] in places, 'Lugar da menção inexistente')
    refs(mention.get('associados', []), mentions, 'Menções associadas')
    if mention.get('observacao'):
      g.require(mention['observacao'] in observations and observations[mention['observacao']]['fonte'] == mention['fonte'], 'Observação da menção inexistente ou de outra fonte')
    g.require(isinstance(mention.get('candidatos', []), list), 'Candidatos deve ser array')
    seen = set()
    for candidate in mention.get('candidatos', []):
      g.require(candidate.get('pessoa') in people and candidate['pessoa'] not in seen, 'Pessoa candidata inexistente ou repetida')
      seen.add(candidate['pessoa'])
      g.require(candidate.get('estado') in ('candidata', 'descartada', 'confirmada'), 'Estado da identidade candidata inválido')
      for key in ('favor', 'contra'):
        g.require(isinstance(candidate.get(key), list) and all(isinstance(v, str) and v.strip() for v in candidate[key]), 'Candidato/' + key + ': lista de argumentos obrigatória')
      if candidate['estado'] != 'candidata':
        text(candidate.get('justificativa'), 'Justificativa da identidade')
        refs(candidate.get('fontes'), sources, 'Fontes da identidade')
        g.require(candidate['fontes'], 'Decisão de identidade exige fontes')
      if candidate['estado'] == 'confirmada':
        g.require(candidate.get('validacao_usuario') in sources, 'Identidade confirmada exige fonte da validação do usuário')
    g.require(sum(c['estado'] == 'confirmada' for c in mention.get('candidatos', [])) <= 1, 'Menção confirmada para mais de uma pessoa')
  capture_hashes = {}
  for observation in observations.values():
    sid = observation.get('fonte')
    g.require(sid in sources and sid in observation['fontes'], 'Fonte da observação inválida')
    locator(observation.get('localizador'))
    text(observation.get('campo'), 'Campo observado')
    g.require('valor_original' in observation and 'valor_normalizado' in observation, 'Valores observado e normalizado obrigatórios')
    capture = observation.get('captura', {})
    g.require(capture.get('arquivo') == sources[sid].get('caminho'), 'Captura deve apontar para o original catalogado')
    g.require(isinstance(capture.get('sha256'), str) and re.fullmatch('[a-f0-9]{64}', capture['sha256']), 'Hash de captura inválido')
    if sources[sid].get('sha256'):
      g.require(capture['sha256'] == sources[sid]['sha256'], 'Hash da captura diverge do catálogo')
    if check_files:
      if capture['arquivo'] not in capture_hashes:
        capture_hashes[capture['arquivo']] = g.digest(g.safe_path(root, capture['arquivo']).read_bytes())
      g.require(capture_hashes[capture['arquivo']] == capture['sha256'], 'Captura alterada')
    if capture.get('consultado_em') is not None:
      datetime.fromisoformat(capture['consultado_em'].replace('Z', '+00:00'))
    text(capture.get('portal'), 'Portal ou origem da captura')
    g.require(isinstance(capture.get('cobertura'), dict), 'Cobertura da captura obrigatória')
    extraction = observation.get('extracao', {})
    for key in ('metodo', 'versao'):
      text(extraction.get(key), 'Extração/' + key)
    g.require(isinstance(extraction.get('limites'), list), 'Limites da extração obrigatórios')
    refs(observation.get('pessoas', []), people, 'Pessoas da observação')
    g.require(isinstance(observation.get('decisoes'), list), 'Decisões deve ser array')
    for decision in observation['decisoes']:
      g.require(decision.get('estado') in ('aceita', 'conflitante', 'pendente', 'descartada'), 'Decisão da observação inválida')
      text(decision.get('motivo'), 'Motivo da decisão')
      datetime.fromisoformat(decision['data'].replace('Z', '+00:00'))
      refs(decision.get('fontes'), sources, 'Fontes da decisão')
      g.require(decision['fontes'], 'Decisão exige fontes')
  for place in places.values():
    text(place.get('nome_original'), 'Nome do lugar')
    g.require(place.get('identidade') in ('nao_resolvida', 'resolvida'), 'Identidade do lugar inválida')
    g.require(isinstance(place.get('variantes', []), list) and all(isinstance(v, str) for v in place.get('variantes', [])), 'Variantes do lugar inválidas')
    g.require(isinstance(place.get('jurisdicoes', []), list), 'Jurisdições deve ser array')
    for jurisdiction in place.get('jurisdicoes', []):
      text(jurisdiction.get('nome'), 'Jurisdição')
      validate_interval(jurisdiction.get('periodo'))
      refs(jurisdiction.get('fontes'), sources, 'Fontes da jurisdição')
      g.require(jurisdiction['fontes'], 'Jurisdição exige fontes')
    if place['identidade'] == 'resolvida':
      text(place.get('justificativa'), 'Resolução do lugar')
    for equivalent in place.get('equivalencias', []):
      g.require(equivalent.get('lugar') in places and equivalent['lugar'] != place['id'], 'Equivalência geográfica inválida')
      text(equivalent.get('justificativa'), 'Equivalência geográfica')
      refs(equivalent.get('fontes'), sources, 'Fontes da equivalência')
      g.require(equivalent['fontes'], 'Equivalência exige fontes')
  for event in events.values():
    text(event.get('tipo'), 'Tipo do evento')
    validate_interval(event.get('data'))
    g.require(event.get('estado') in g.EVIDENCIAS, 'Evidência do evento inválida')
    if event.get('lugar') is not None:
      g.require(event['lugar'] in places, 'Lugar do evento inexistente')
    g.require(isinstance(event.get('participantes'), list) and event['participantes'], 'Evento exige participantes')
    for participant in event['participantes']:
      text(participant.get('papel'), 'Papel no evento')
      g.require(('pessoa' in participant) != ('mencao' in participant), 'Participante deve identificar pessoa ou menção, sem confundi-las')
      g.require(participant.get('pessoa') in people if 'pessoa' in participant else participant.get('mencao') in mentions, 'Participante inexistente')
    if event.get('origem_registro'):
      origin = event['origem_registro']
      from pesquisa import resolve
      current = resolve(data, origin)
      g.require(origin.get('valor_sha256') == g.digest(g.encode(current)), 'Evento projetado desatualizado; execute investigacao iniciar')
  edges = {sid: set() for sid in sources}
  for dependency in dependencies.values():
    sid = dependency.get('fonte')
    g.require(sid in sources, 'Fonte dependente inexistente')
    refs(dependency.get('derivada_de'), sources, 'Fontes de origem')
    g.require(dependency['derivada_de'] and sid not in dependency['derivada_de'], 'Dependência de fonte inválida')
    text(dependency.get('motivo'), 'Motivo da dependência')
    edges[sid].update(dependency['derivada_de'])
  visited, active = set(), set()
  def visit(sid):
    g.require(sid not in active, 'Ciclo de dependência entre fontes')
    if sid in visited:
      return
    active.add(sid)
    for parent in edges[sid]:
      visit(parent)
    active.remove(sid)
    visited.add(sid)
  for sid in edges:
    visit(sid)


def linked_people(collection, row):
  """Candidate context is retrieval context, never confirmation of identity."""
  if collection == 'mencoes':
    return [c['pessoa'] for c in row.get('candidatos', []) if c['estado'] != 'descartada']
  if collection == 'eventos':
    return [p['pessoa'] for p in row['participantes'] if 'pessoa' in p]
  return row.get('pessoas', [])


def associations(events, selected=None, limit=30):
  """Co-participation uses stable IDs only; similar names are never grouped."""
  pairs = {}
  for event in events:
    participants = {}
    for participant in event['participantes']:
      kind = 'pessoa' if 'pessoa' in participant else 'mencao'
      participants.setdefault((kind, participant[kind]), []).append(participant['papel'])
    keys = sorted(participants)
    for i, first in enumerate(keys):
      for second in keys[i + 1:]:
        if selected and not any(k == 'pessoa' and pid in selected for k, pid in (first, second)):
          continue
        pair = pairs.setdefault((first, second), {'participantes': [{k: pid} for k, pid in (first, second)], 'ocorrencias': []})
        pair['ocorrencias'].append({'evento': event['id'], 'papeis': [participants[first], participants[second]], 'fontes': event['fontes']})
  rows = sorted(pairs.values(), key=lambda p: (-len(p['ocorrencias']), str(p['participantes'])))
  return {'associacoes': rows[:limit], 'omitidos': max(0, len(rows) - limit),
    'limite': 'Coparticipação não comprova parentesco. Contagens são eventos registrados, não fontes independentes. Menções homônimas continuam separadas.'}


def seed(data):
  """Materialize existing event fields, retaining their provenance and evidence state."""
  result = copy.deepcopy(data)
  for collection in COLLECTIONS:
    result.setdefault(collection, [])
  places = {p['id']: p for p in result['lugares']}
  events = {e['id']: e for e in result['eventos'] if not e.get('origem_registro')}
  for person in result['pessoas']:
    candidates = [('/nascimento', 'nascimento', person['nascimento'])] if person.get('nascimento') else []
    candidates += [('/eventos/' + str(i), e.get('tipo', 'evento'), e) for i, e in enumerate(person.get('eventos', []))]
    for pointer, kind, value in candidates:
      refs = sorted(source_ids(value))
      if not refs:
        continue
      origin = {'colecao': 'pessoas', 'id': person['id'], 'campo': pointer, 'valor_sha256': g.digest(g.encode(value))}
      eid = 'e-' + g.digest(g.encode([person['id'], pointer]))[:20]
      local = value.get('local')
      local = local.get('valor') if isinstance(local, dict) else local
      lid = None
      if isinstance(local, str) and local.strip():
        # The per-event key prevents merging homonymous places in different contexts.
        lid = 'l-' + g.digest(g.encode([eid, local]))[:20]
        if lid not in places:
          places[lid] = {'id': lid, 'versao': VERSION, 'nome_original': local, 'identidade': 'nao_resolvida', 'variantes': [], 'jurisdicoes': [], 'equivalencias': [], 'fontes': refs}
      state = value.get('estado', 'nao_avaliada')
      # Birth date and place may have different evidence: retain them separately.
      components = copy.deepcopy(value)
      when = interval(value.get('data'))
      if value.get('precisao_data') == 'aproximada':
        when.update(inicio=None, fim=None, precisao='aproximada')
      events[eid] = {'id': eid, 'versao': VERSION, 'tipo': kind, 'data': when, 'lugar': lid,
        'participantes': [{'pessoa': person['id'], 'papel': 'titular'}], 'estado': state,
        'fontes': refs, 'origem_registro': origin, 'componentes_originais': components,
        'limite': 'Projeção dos registros locais; não é nova prova nem nova revisão visual.'}
  result['eventos'] = list(events.values())
  result['lugares'] = list(places.values())
  return result


def observations_from_capture(data, root, sid, raw=None):
  """Normalize recognized fields without adding persons, relationships or decisions."""
  from comparar_capturas import records
  import semantica_capturas as semantic
  source = next((s for s in data['fontes'] if s['id'] == sid), None)
  g.require(source is not None and source.get('caminho'), 'Fonte de captura inexistente ou sem original')
  if raw is None:
    path = g.safe_path(root, source['caminho'])
    g.require(path.stat().st_size <= 20 * 1024 * 1024, 'Captura excede 20 MiB')
    raw = path.read_bytes()
  g.require(len(raw) <= 20 * 1024 * 1024, 'Captura excede 20 MiB')
  sha = g.digest(raw)
  g.require(not source.get('sha256') or source['sha256'] == sha, 'Original diverge do catálogo')
  capture = json.loads(raw)
  portal, extracted = records(capture)
  _, parsed = records(capture, semantic_mode=True)
  metadata = capture if isinstance(capture, dict) and capture.get('versao') == 1 else {}
  pages = metadata.get('paginas', []) + metadata.get('detalhes', []) if metadata else capture if isinstance(capture, list) else list(capture.values()) if isinstance(capture, dict) else []
  literals = {}
  for page in pages:
    if isinstance(page, dict) and isinstance(page.get('url'), str):
      url = page['url'].split('?')[0].split('#')[0].rstrip('/')
      if isinstance(page.get('texto', page.get('text')), str):
        literals[url] = page.get('texto', page.get('text'))
  def literal_field(body, field):
    base = field.split('.')[0]
    if base == 'estado_vital':
      base = 'obito'
    labels = semantic.LABELS.get(base)
    if not labels:
      return body
    pattern = r'(?:^|\n)\s*(?:' + '|'.join(re.escape(label) for label in labels) + r')(?:\s*•[^\n]*)?\s*\n([^\n]+)(?:\n([^\n]+))?(?:\n([^\n]+))?'
    match = re.search(pattern, body, re.I)
    if not match:
      return body
    values = [v.strip() for v in match.groups() if v is not None]
    status = values and normalized(values[0]) in ('living', 'vivo', 'viva', 'deceased', 'falecido', 'falecida')
    if status and base == 'obito' and field != 'estado_vital':
      values = values[1:]
    position = 1 if field.endswith('.local') else 0
    return values[position] if len(values) > position else body
  result = copy.deepcopy(data)
  result.setdefault('observacoes', [])
  result.setdefault('mencoes', [])
  existing = {o['id'] for o in result['observacoes']}
  existing_mentions = {m['id'] for m in result['mencoes']}
  limitations = ['Captura histórica; não representa nova consulta ou documento histórico conferido.']
  for key, original in extracted.items():
    original = literals.get(key, original)
    info = parsed.get(key)
    fields = info.get('campos', {}) if isinstance(info, dict) else {}
    fields = fields or {'texto_interface': original}
    for field, value in fields.items():
      oid = 'o-' + g.digest(g.encode([sid, sha, key, field, 'capture-v1']))[:24]
      if oid in existing:
        continue
      pid = re.search(semantic.PID, key) if portal == 'familysearch' else None
      identifier = pid[0] if pid else key
      # Keep the complete literal text as well as the normalized field.
      result['observacoes'].append({'id': oid, 'versao': VERSION, 'fonte': sid, 'fontes': [sid],
        'captura': {'arquivo': source['caminho'], 'sha256': sha, 'portal': portal,
          'consultado_em': metadata.get('consultado_em'), 'url': key.split('#registro=')[0],
          'identificador_externo': identifier, 'cobertura': {**metadata.get('cobertura', {}), **{k: metadata.get(k) for k in ('estado', 'escopo', 'erros')}}},
        'campo': field, 'valor_original': literal_field(original, field), 'valor_normalizado': value,
        'localizador': {'descricao': key + ' · ' + field},
        'extracao': {'metodo': info.get('metodo', 'texto-interface') if isinstance(info, dict) else 'texto-interface', 'versao': 'capture-v1', 'limites': limitations + (info.get('limites', []) if isinstance(info, dict) else [])},
        'pessoas': [], 'decisoes': []})
      existing.add(oid)
      if field == 'nome':
        literal_name = re.search(r'(?:^|\n)\s*(?:Name|Nome)(?:\s*•[^\n]*)?\s*\n\s*([^\n]+)', original, re.I)
        if not literal_name:
          continue
        mid = 'm-' + g.digest(g.encode([sid, sha, key, field]))[:24]
        if mid not in existing_mentions:
          result['mencoes'].append({'id': mid, 'versao': VERSION, 'nome_original': literal_name[1].strip(),
            'fonte': sid, 'fontes': [sid], 'localizador': {'descricao': key + ' · nome'},
            'trecho': literal_name[0].strip(), 'variantes': [], 'associados': [], 'candidatos': [],
            'atributos_observados': {k: v for k, v in fields.items() if k != 'nome'},
            'observacao': oid, 'limite': 'Grafia da interface preservada; identidade não avaliada e documento histórico não conferido.'})
          existing_mentions.add(mid)
  return result


def evidence_groups(data, source_filter=None):
  """Group only explicitly linked copies or identical bytes. Unknown independence stays unknown."""
  ids = {s['id'] for s in data['fontes']}
  parent = {sid: sid for sid in ids}
  def find(sid):
    while parent[sid] != sid:
      sid = parent[sid]
    return sid
  def union(a, b):
    parent[find(a)] = find(b)
  hashes = {}
  for source in data['fontes']:
    sha = source.get('sha256')
    if sha and sha in hashes:
      union(source['id'], hashes[sha])
    elif sha:
      hashes[sha] = source['id']
  for dependency in data.get('dependencias', []):
    for sid in dependency['derivada_de']:
      union(dependency['fonte'], sid)
  groups = {}
  for sid in sorted(ids):
    groups.setdefault(find(sid), []).append(sid)
  return {'grupos': [v for v in groups.values() if source_filter is None or set(v) & set(source_filter)],
    'limite': 'Grupos distintos não comprovam independência. Somente dependências registradas e hashes idênticos foram agrupados. Um grupo representa conexões de dependência, não necessariamente um único documento.'}


def plan_changes(before, after, reason):
  changes = []
  for collection in COLLECTIONS:
    old = {r['id']: r for r in before.get(collection, [])}
    for row in after.get(collection, []):
      if old.get(row['id']) != row:
        changes.append({'colecao': collection, 'id': row['id'], 'antes': old.get(row['id']), 'depois': row})
  return {'motivo': reason, 'alteracoes': changes}


def main():
  parser = argparse.ArgumentParser(description=__doc__)
  parser.add_argument('--arvore', type=Path, required=True)
  sub = parser.add_subparsers(dest='command', required=True)
  for name in ('iniciar', 'extrair'):
    command = sub.add_parser(name)
    command.add_argument('--gravar', action='store_true')
    command.add_argument('--resumo', action='store_true')
    if name == 'extrair':
      selection = command.add_mutually_exclusive_group(required=True)
      selection.add_argument('--fonte')
      selection.add_argument('--todas', action='store_true', help='Capturas JSON catalogadas; formatos não reconhecidos ficam pendentes')
  sub.add_parser('validar')
  sub.add_parser('dependencias')
  record_parser = sub.add_parser('registro')
  record_parser.add_argument('--colecao', choices=(*g.FILES, *g.OPTIONAL_FILES, 'divergencias', 'correspondencias'), required=True)
  record_parser.add_argument('--id', required=True)
  args = parser.parse_args()
  try:
    root = args.arvore.resolve()
    g.require(not (root / '.history/LOCK').exists() and not (root / '.history/PENDENTE').exists(), 'Há revisão em andamento')
    expected = g.snapshots(root)
    data = g.read_tree(root)
    pending = []
    if args.command == 'iniciar':
      # Allow refresh of stale materialized events, then validate the whole tree.
      after = seed(data)
    else:
      g.validate(data, root)
      after = data
      if args.command == 'extrair':
        selection = [s for s in data['fontes'] if s['id'] == args.fonte] if args.fonte else [s for s in data['fontes'] if str(s.get('caminho', '')).endswith('.json')]
        g.require(selection or args.todas, 'Fonte inexistente')
        for source in selection:
          try:
            after = observations_from_capture(after, root, source['id'])
          except (ValueError, KeyError, TypeError) as exc:
            if not args.todas:
              raise
            pending.append({'fonte': source['id'], 'motivo': str(exc)})
    if args.command == 'registro':
      records = data['conciliacao'][args.colecao] if args.colecao in ('divergencias', 'correspondencias') else data.get(args.colecao, [])
      record = next((r for r in records if r['id'] == args.id), None)
      g.require(record is not None, 'Registro inexistente')
      print(g.encode(record).decode(), end='')
      return 0
    g.validate(after, root)
    plan = plan_changes(data, after, 'Preparar registros de investigação sem alterar identidades ou parentescos')
    changed = any(expected.get(f'data/{c}.json') != g.encode(after[c]) for c in COLLECTIONS if c in after)
    files = g.outputs(after)
    report_path = None
    if args.command == 'extrair':
      report = {'versao': VERSION, 'fontes_solicitadas': [s['id'] for s in selection], 'pendencias': pending,
        'observacoes': {s['id']: sum(o['fonte'] == s['id'] for o in after.get('observacoes', [])) for s in selection},
        'limite': 'Reprocessamento local de capturas históricas, sem novas consultas ou revisão visual.'}
      report_path = 'research/reports/observations-' + g.digest(g.encode(report))[:20] + '.json'
      path = g.safe_path(root, report_path)
      expected[report_path] = path.read_bytes() if path.exists() else None
      files[report_path] = g.encode(report)
      changed = changed or expected[report_path] != files[report_path]
    if args.command in ('iniciar', 'extrair') and args.gravar and changed:
      if report_path:
        g.safe_path(root, 'research').mkdir(mode=0o700, exist_ok=True)
        g.safe_path(root, 'research/reports').mkdir(mode=0o700, exist_ok=True)
      print('Revisão:', g.commit(root, files, plan['motivo'], expected))
    summary = {'alteracoes': len(plan['alteracoes']), 'colecoes': sorted({c['colecao'] for c in plan['alteracoes']})}
    print(g.encode({'versao': VERSION, 'acao': 'gravar' if getattr(args, 'gravar', False) else 'simulacao',
      'contagens': {c: len(after.get(c, [])) for c in COLLECTIONS}, 'plano': summary if getattr(args, 'resumo', False) else plan,
      'pendencias_extracao': pending,
      'relatorio_extracao': report_path,
      'dependencias': evidence_groups(after), 'limite': 'Nenhuma pessoa, relação ou portal foi alterado.'}).decode(), end='')
    return 0
  except (ValueError, OSError, KeyError, TypeError) as exc:
    print('Erro: ' + str(exc), file=sys.stderr)
    return 2


if __name__ == '__main__':
  raise SystemExit(main())
